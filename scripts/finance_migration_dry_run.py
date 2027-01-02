"""Read-only legacy finance inventory and reconciliation dry-run.

Usage:
  python scripts/finance_migration_dry_run.py /path/to/family.db [--json report.json]

The source SQLite database is opened with mode=ro. This tool never creates
destination rows and does not import the application database engine.
"""
from __future__ import annotations

import argparse
import json
import hashlib
import math
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from collections import Counter
from pathlib import Path
from typing import Any

from sqlalchemy import MetaData, Table, create_engine, select
from sqlalchemy.engine import Engine

FINANCE_TABLES = (
    "categories",
    "transactions",
    "piggy_banks",
    "mandatory_payments",
    "period_close_snapshots",
)
REQUIRED_TABLES = ("families", "users", *FINANCE_TABLES[:-1])
OPTIONAL_TABLES = ("period_close_snapshots",)


def _records(engine: Engine, table_name: str) -> list[dict[str, Any]]:
    metadata = MetaData()
    table = Table(table_name, metadata, autoload_with=engine)
    with engine.connect() as connection:
        return [dict(row._mapping) for row in connection.execute(select(table))]


def _number(value: Any) -> float | None:
    if value is None:
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _boolean(value: Any) -> bool | None:
    """Parse legacy boolean values without silently defaulting malformed data."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    if isinstance(value, str):
        normalized = value.strip().casefold()
        if normalized in {"1", "true"}:
            return True
        if normalized in {"0", "false"}:
            return False
    return None


def _has_kopeck_precision(value: Any) -> bool:
    """Return whether a finite legacy amount can be represented to cents."""
    try:
        amount = Decimal(str(value))
        return amount.is_finite() and amount == amount.quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError, ValueError):
        return False


def _valid_day(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 31


def _parse_legacy_datetime(value: Any) -> datetime | None:
    """Preserve the legacy timestamp; normalize explicit offsets to UTC-naive."""
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, datetime.min.time())
    elif isinstance(value, str) and value.strip():
        raw = value.strip()
        try:
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            try:
                parsed = datetime.combine(date.fromisoformat(raw), datetime.min.time())
            except ValueError:
                return None
    else:
        return None
    if parsed.tzinfo is not None:
        from datetime import timezone
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed


def _parse_legacy_date(value: Any) -> date | None:
    parsed = _parse_legacy_datetime(value)
    return parsed.date() if parsed is not None else None


def _period_bounds(day: date, close_day: int) -> tuple[date, date]:
    """Mirror V2's inclusive salary-aligned cycle boundaries."""
    close_this_month = date(day.year, day.month, min(close_day, monthrange(day.year, day.month)[1]))
    if day <= close_this_month:
        previous_month = day.month - 1 or 12
        previous_year = day.year - (1 if day.month == 1 else 0)
        previous_close = date(
            previous_year, previous_month,
            min(close_day, monthrange(previous_year, previous_month)[1]),
        )
        return previous_close + timedelta(days=1), close_this_month
    next_month = day.month % 12 + 1
    next_year = day.year + (1 if day.month == 12 else 0)
    next_close = date(next_year, next_month, min(close_day, monthrange(next_year, next_month)[1]))
    return close_this_month + timedelta(days=1), next_close


def _projected_close_day(family: dict[str, Any], family_users: list[dict[str, Any]]) -> tuple[int, str]:
    salary_days = [
        row.get("salary_day") for row in family_users
        if row.get("salary_day") is not None and _valid_day(row.get("salary_day"))
    ]
    if salary_days:
        return max(salary_days), "users.salary_day"
    return 9, "v2_default"



def _source_fingerprint(row: dict[str, Any]) -> str:
    """Stable SHA-256 over a source row, independent of dictionary key order."""
    payload = json.dumps(
        row, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
        default=lambda value: value.isoformat() if isinstance(value, (date, datetime)) else str(value),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _source_identity(table_name: str, source_id: Any) -> str:
    return f"legacy_family_center:{table_name}:{source_id}"


def build_report(source: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """Build deterministic report from table records; no DB writes occur."""
    families = {row.get("id"): row for row in source.get("families", [])}
    users = {row.get("id"): row for row in source.get("users", [])}
    categories = source.get("categories", [])
    transactions = source.get("transactions", [])
    piggy_banks = source.get("piggy_banks", [])
    mandatory = source.get("mandatory_payments", [])

    by_family: dict[Any, dict[str, Any]] = {}
    for family_id, family in sorted(families.items(), key=lambda pair: str(pair[0])):
        by_family[family_id] = {
            "family_id": family_id,
            "source_counts": {table: 0 for table in FINANCE_TABLES},
            "source_identity_manifest": [],
            "projected_v2_categories": [],
            "projected_v2_income_schedules": [],
            "projected_v2_transactions": [],
            "transaction_totals": {},
            "piggy_bank_balance_total": 0.0,
            "piggy_banks": [],
            "projected_v2_mandatory_payments": [],
            "mandatory_payment_definitions": 0,
            "period_close_snapshots": [],
            "projected_v2_legacy_period_snapshots": [],
            "archived_transaction_count": 0,
            "active_transaction_count": 0,
            "salary_contribution_count": 0,
            "period_label_counts": {},
            "transaction_period_mapping": [],
            "projected_close_day": None,
            "projected_close_day_source": "",
            "legacy_close_day": family.get("budget_close_day"),
            "warnings": [],
            "blocking_reasons": [],
            "status": "ready",
        }

    def report_for(family_id: Any) -> dict[str, Any] | None:
        return by_family.get(family_id)

    for family_id, family in families.items():
        report = report_for(family_id)
        if report is None:
            continue
        members = [user for user in users.values() if user.get("family_id") == family_id]
        close_day, close_day_source = _projected_close_day(family, members)
        report["projected_close_day"] = close_day
        report["projected_close_day_source"] = close_day_source
        report["projected_v2_income_schedules"] = [
            {
                "user_id": member["id"],
                "day_of_month": member["salary_day"],
                "title": "Основное поступление",
            }
            for member in members
            if member.get("salary_day") is not None and _valid_day(member.get("salary_day"))
        ]
        legacy_close_day = family.get("budget_close_day")
        if legacy_close_day is not None and not _valid_day(legacy_close_day):
            report["blocking_reasons"].append("family: invalid legacy budget_close_day")
        invalid_salary_days = [
            user.get("id") for user in members
            if user.get("salary_day") is not None and not _valid_day(user.get("salary_day"))
        ]
        if invalid_salary_days:
            report["blocking_reasons"].append(
                "users with invalid salary_day: " + ", ".join(map(str, sorted(invalid_salary_days)))
            )
        if legacy_close_day is not None and _valid_day(legacy_close_day) and legacy_close_day != close_day:
            report["warnings"].append(
                f"legacy budget_close_day {legacy_close_day} differs from V2 projected close day {close_day}"
            )

    for table_name, rows in (
        ("categories", categories),
        ("transactions", transactions),
        ("piggy_banks", piggy_banks),
        ("mandatory_payments", mandatory),
        ("period_close_snapshots", source.get("period_close_snapshots", [])),
    ):
        for row in rows:
            family_id = row.get("family_id")
            report = report_for(family_id)
            if report is None:
                # Orphaned family refs are represented in a global exception list.
                continue
            report["source_counts"][table_name] += 1

    global_exceptions: list[dict[str, Any]] = []
    for table_name in FINANCE_TABLES:
        seen_ids: set[tuple[Any, Any]] = set()
        for row in source.get(table_name, []):
            family_id, source_id = row.get("family_id"), row.get("id")
            report = report_for(family_id)
            if report is None:
                continue
            identity = (family_id, source_id)
            if source_id is None:
                report["blocking_reasons"].append(
                    f"{table_name} row has no source primary key"
                )
                continue
            if identity in seen_ids:
                report["blocking_reasons"].append(
                    f"{table_name}: duplicate source identity {source_id}"
                )
            seen_ids.add(identity)
            report["source_identity_manifest"].append({
                "source_system": "legacy_family_center",
                "source_table": table_name,
                "source_id": str(source_id),
                "family_id": family_id,
                "source_key": _source_identity(table_name, source_id),
                "source_fingerprint": _source_fingerprint(row),
            })

    for category in categories:
        report = report_for(category.get("family_id"))
        if report is None:
            continue
        category_type = str(category.get("t_type") or "").strip().lower()
        category_name = str(category.get("name") or "").strip()
        if category_type not in {"income", "expense"} or not category_name:
            report["blocking_reasons"].append(
                f"category {category.get('id')}: invalid transaction type or empty name"
            )
        elif len(category_name) > 80:
            report["blocking_reasons"].append(
                f"category {category.get('id')}: name exceeds V2 limit of 80 characters"
            )
        report["projected_v2_categories"].append({
            "source_id": category.get("id"),
            "family_id": category.get("family_id"),
            "entry_type": category_type,
            "name": category_name,
            "is_active": True,
        })

    category_counts = Counter(
        (row.get("family_id"), row.get("t_type"), row.get("name"))
        for row in categories
    )
    category_keys = set(category_counts)
    duplicate_category_keys = {
        key for key, count in category_counts.items() if count > 1
    }
    for key in sorted(duplicate_category_keys, key=str):
        report = report_for(key[0])
        if report:
            report["blocking_reasons"].append("duplicate legacy category identity: " + repr(key[1:]))

    seen_transaction_ids: set[tuple[Any, Any]] = set()
    for row in transactions:
        family_id, row_id = row.get("family_id"), row.get("id")
        report = report_for(family_id)
        if report is None:
            global_exceptions.append({"table": "transactions", "id": row_id, "reason": "missing family"})
            continue
        owner = users.get(row.get("user_id"))
        if owner is None or owner.get("family_id") != family_id:
            report["blocking_reasons"].append(f"transaction {row_id}: user missing or belongs to another family")
        identity = (family_id, row_id)
        if identity in seen_transaction_ids:
            report["blocking_reasons"].append(f"duplicate transaction source identity {row_id}")
        seen_transaction_ids.add(identity)

        entry_type = str(row.get("type") or "").strip().lower()
        amount = _number(row.get("amount"))
        is_personal = _boolean(row.get("is_personal"))
        is_salary_contribution = _boolean(row.get("is_salary_contribution"))
        if is_personal is None:
            report["blocking_reasons"].append(f"transaction {row_id}: malformed or missing personal-privacy flag")
        if is_salary_contribution is None:
            report["blocking_reasons"].append(f"transaction {row_id}: malformed or missing salary-contribution flag")
        grouping = f"{entry_type or 'unknown'}:{'personal' if is_personal is True else 'shared'}"
        if "is_archived" in row:
            archived = _boolean(row.get("is_archived"))
            if archived is None:
                report["blocking_reasons"].append(
                    f"transaction {row_id}: malformed or missing archived-state flag"
                )
            elif archived:
                report["archived_transaction_count"] += 1
            else:
                report["active_transaction_count"] += 1
        else:
            report["warnings"].append(
                f"transaction {row_id}: archived-state field unavailable in source extract"
            )
        if is_salary_contribution is True:
            report["salary_contribution_count"] += 1
        period_label = str(row.get("period_label") or "").strip() or "<empty>"
        report["period_label_counts"][period_label] = report["period_label_counts"].get(period_label, 0) + 1
        if period_label == "<empty>":
            report["warnings"].append(f"transaction {row_id}: missing legacy period label; period assignment requires review")
        totals = report["transaction_totals"]
        bucket = totals.setdefault(grouping, {"count": 0, "amount_sum": 0.0})
        bucket["count"] += 1
        if amount is None:
            report["blocking_reasons"].append(f"transaction {row_id}: amount is missing or non-finite")
        else:
            bucket["amount_sum"] = round(bucket["amount_sum"] + amount, 2)
            if amount <= 0:
                report["blocking_reasons"].append(f"transaction {row_id}: amount must be greater than zero")
            if not _has_kopeck_precision(row.get("amount")):
                report["blocking_reasons"].append(
                    f"transaction {row_id}: amount has more than two decimal places"
                )
        if len(str(row.get("category") or "")) > 80:
            report["blocking_reasons"].append(
                f"transaction {row_id}: category exceeds V2 limit of 80 characters"
            )
        comment = row.get("comment")
        if comment is not None and (not isinstance(comment, str) or len(comment) > 500):
            report["blocking_reasons"].append(
                f"transaction {row_id}: comment is not representable within V2 limit of 500 characters"
            )
        raw_author_name = row.get("author_name")
        if raw_author_name is not None and not isinstance(raw_author_name, str):
            report["blocking_reasons"].append(
                f"transaction {row_id}: author_name is not text"
            )
        author_name = str(raw_author_name or "").strip()
        if len(author_name) > 120:
            report["blocking_reasons"].append(
                f"transaction {row_id}: author_name exceeds V2 limit of 120 characters"
            )
        if entry_type not in {"income", "expense"}:
            report["blocking_reasons"].append(f"transaction {row_id}: unknown type {entry_type!r}")
        elif (family_id, entry_type, row.get("category")) not in category_keys:
            report["blocking_reasons"].append(
                f"transaction {row_id}: category/type does not match a legacy category definition"
            )
        occurred_on = _parse_legacy_date(row.get("created_at"))
        if occurred_on is None:
            report["blocking_reasons"].append(
                f"transaction {row_id}: missing timestamp or invalid timestamp prevents deterministic historical period mapping"
            )
        else:
            period_start, period_end = _period_bounds(occurred_on, report["projected_close_day"])
            report["transaction_period_mapping"].append({
                "source_id": row_id,
                "source_period_label": period_label,
                "occurred_on": occurred_on.isoformat(),
                "projected_start_date": period_start.isoformat(),
                "projected_end_date": period_end.isoformat(),
            })
        if not str(row.get("category") or "").strip():
            report["blocking_reasons"].append(f"transaction {row_id}: category is empty")

        # A V2 period row is created separately; keep its deterministic bounds
        # in the projection rather than inventing a destination period_id here.
        if amount is not None and occurred_on is not None:
            period_start, period_end = _period_bounds(
                occurred_on, report["projected_close_day"]
            )
            report["projected_v2_transactions"].append({
                "source_id": row_id,
                "family_id": family_id,
                "user_id": row.get("user_id"),
                "entry_type": entry_type,
                "category": str(row.get("category") or "").strip(),
                "amount": amount,
                "comment": comment or "",
                "is_personal": is_personal,
                "is_salary_contribution": is_salary_contribution,
                "author_name": author_name,
                "is_archived": archived if "is_archived" in row else False,
                "occurred_at": occurred_on.isoformat(),
                "occurred_at_datetime": _parse_legacy_datetime(row.get("created_at")).isoformat(sep=" "),
                "period_start_date": period_start.isoformat(),
                "period_end_date": period_end.isoformat(),
            })

    for row in piggy_banks:
        report = report_for(row.get("family_id"))
        if report is None:
            global_exceptions.append({"table": "piggy_banks", "id": row.get("id"), "reason": "missing family"})
            continue
        owner = users.get(row.get("owner_id"))
        if owner is None or owner.get("family_id") != row.get("family_id"):
            report["blocking_reasons"].append(f"piggy bank {row.get('id')}: owner missing or belongs to another family")
        if _boolean(row.get("is_shared")) is None:
            report["blocking_reasons"].append(f"piggy bank {row.get('id')}: malformed or missing privacy flag")
        bank_id = row.get("id")
        amount = _number(row.get("current_amount"))
        target = _number(row.get("target_amount", 0))
        if amount is None:
            report["blocking_reasons"].append(f"piggy bank {bank_id}: invalid current balance")
        else:
            report["piggy_bank_balance_total"] = round(report["piggy_bank_balance_total"] + amount, 2)
            if amount < 0:
                report["blocking_reasons"].append(f"piggy bank {bank_id}: negative current balance")
            if not _has_kopeck_precision(row.get("current_amount")):
                report["blocking_reasons"].append(f"piggy bank {bank_id}: current balance has more than two decimal places")
        if target is None or target < 0:
            report["blocking_reasons"].append(f"piggy bank {bank_id}: invalid target amount")
        elif not _has_kopeck_precision(row.get("target_amount", 0)):
            report["blocking_reasons"].append(f"piggy bank {bank_id}: target amount has more than two decimal places")
        if not str(row.get("name") or "").strip():
            report["blocking_reasons"].append(f"piggy bank {bank_id}: empty account name")
        elif len(str(row.get("name")).strip()) > 100:
            report["blocking_reasons"].append(
                f"piggy bank {bank_id}: account name exceeds V2 limit of 100 characters"
            )
        months = row.get("months_to_goal", 1)
        if months is not None and (not isinstance(months, int) or isinstance(months, bool) or months < 1):
            report["blocking_reasons"].append(f"piggy bank {bank_id}: invalid months_to_goal")
        allocation = _number(row.get("allocation_percent", 0))
        if allocation is None or not 0 <= allocation <= 100:
            report["blocking_reasons"].append(f"piggy bank {bank_id}: allocation_percent must be between 0 and 100")
        sub_tag = row.get("sub_tag")
        if sub_tag is not None and not isinstance(sub_tag, str):
            report["blocking_reasons"].append(f"piggy bank {bank_id}: sub_tag must be text or null")

        raw_allowed_users = row.get("allowed_users", "")
        if raw_allowed_users is None:
            raw_allowed_users = ""
        if not isinstance(raw_allowed_users, str):
            report["blocking_reasons"].append(f"piggy bank {bank_id}: allowed_users must be text")
            raw_allowed_users = ""
        allowed_tokens = [token.strip() for token in raw_allowed_users.split(",") if token.strip()]
        if any(not token.isdigit() for token in allowed_tokens):
            report["blocking_reasons"].append(f"piggy bank {bank_id}: allowed_users contains a malformed user id")
        else:
            invalid_allowed_ids = [
                int(token) for token in allowed_tokens
                if users.get(int(token)) is None or users[int(token)].get("family_id") != family_id
            ]
            if invalid_allowed_ids:
                report["blocking_reasons"].append(
                    f"piggy bank {bank_id}: allowed_users references users outside this family: "
                    + ", ".join(map(str, sorted(set(invalid_allowed_ids))))
                )

        # Keep every legacy account's identity and balance visible in the report;
        # never reduce account reconciliation to a family-wide sum.
        report["piggy_banks"].append({
            "source_id": bank_id,
            "name": str(row.get("name") or ""),
            "owner_id": row.get("owner_id"),
            "current_amount": amount,
            "target_amount": target,
            "is_shared": _boolean(row.get("is_shared")),
            "projected_v2_account": {
                "name": str(row.get("name") or "").strip(),
                "owner_id": row.get("owner_id"),
                "is_shared": _boolean(row.get("is_shared")),
                "target_amount": target,
                "sub_tag": row.get("sub_tag"),
                "is_main": _boolean(row.get("is_main", False)) if row.get("is_main") is not None else False,
                "months_to_goal": row.get("months_to_goal", 1) if row.get("months_to_goal") is not None else 1,
                "allocation_percent": _number(row.get("allocation_percent", 0)),
                "is_manual_percent": _boolean(row.get("is_manual_percent", False)) if row.get("is_manual_percent") is not None else False,
                "allowed_users": raw_allowed_users if allowed_tokens else "",
                "opening_balance": amount,
                "opening_entry": (
                    {"action": "add", "amount": amount, "balance_after": amount}
                    if amount is not None and amount > 0 else None
                ),
                "destination_balance_verified": False,
            },
            "legacy_metadata": {
                "sub_tag": row.get("sub_tag"),
                "is_main": row.get("is_main"),
                "months_to_goal": row.get("months_to_goal"),
                "allocation_percent": row.get("allocation_percent"),
                "is_manual_percent": row.get("is_manual_percent"),
                "allowed_users": row.get("allowed_users"),
            },
        })

        for field in ("is_main", "is_manual_percent"):
            if field in row and _boolean(row.get(field)) is None:
                report["blocking_reasons"].append(
                    f"piggy bank {bank_id}: malformed {field} flag"
                )
        # Metadata is represented by dedicated V2 columns; legacy defaults are normalized below.

    for row in mandatory:
        report = report_for(row.get("family_id"))
        if report is None:
            global_exceptions.append({"table": "mandatory_payments", "id": row.get("id"), "reason": "missing family"})
            continue
        report["mandatory_payment_definitions"] += 1
        payment_id = row.get("id")
        if not str(row.get("title") or "").strip():
            report["blocking_reasons"].append(f"mandatory payment {payment_id}: empty title")
        elif len(str(row.get("title")).strip()) > 120:
            report["blocking_reasons"].append(
                f"mandatory payment {payment_id}: title exceeds V2 limit of 120 characters"
            )
        expected_amount = _number(row.get("default_amount", 0))
        if expected_amount is None or expected_amount < 0:
            report["blocking_reasons"].append(f"mandatory payment {payment_id}: invalid expected amount")
        elif not _has_kopeck_precision(row.get("default_amount", 0)):
            report["blocking_reasons"].append(f"mandatory payment {payment_id}: expected amount has more than two decimal places")
        if "due_day" in row:
            due_day = row.get("due_day")
            if not _valid_day(due_day):
                report["blocking_reasons"].append(f"mandatory payment {payment_id}: due day must be between 1 and 31")
        else:
            due_day = 1
            report["warnings"].append(
                f"mandatory payment {payment_id}: legacy schema has no due_day; V2 default day 1 requires confirmation"
            )
        owner_id = row.get("owner_id")
        if owner_id is not None:
            owner = users.get(owner_id)
            if owner is None or owner.get("family_id") != row.get("family_id"):
                report["blocking_reasons"].append(f"mandatory payment {row.get('id')}: owner missing or belongs to another family")
        if _boolean(row.get("is_shared")) is None:
            report["blocking_reasons"].append(f"mandatory payment {row.get('id')}: malformed or missing privacy flag")
        remember_flag = _boolean(row.get("remember_amount", False))
        if remember_flag is None:
            report["blocking_reasons"].append(
                f"mandatory payment {payment_id}: malformed remember-amount flag"
            )
        elif remember_flag:
            report["blocking_reasons"].append(
                f"mandatory payment {payment_id}: remember_amount behavior has no V2 equivalent"
            )
        report["projected_v2_mandatory_payments"].append({
            "source_id": payment_id,
            "title": str(row.get("title") or "").strip(),
            "owner_id": owner_id,
            "expected_amount": expected_amount,
            "due_day": due_day,
            "category": str(row.get("category") or "Обязательные платежи"),
            "is_shared": _boolean(row.get("is_shared")),
            "legacy_remember_amount": remember_flag,
            "legacy_paid_this_month": _boolean(row.get("is_paid_this_month")),
        })
        paid_flag = _boolean(row.get("is_paid_this_month"))
        if paid_flag is None:
            report["blocking_reasons"].append(f"mandatory payment {row.get('id')}: malformed or missing paid-state flag")
        elif paid_flag:
            report["warnings"].append(f"mandatory payment {row.get('id')}: legacy paid flag is a snapshot; period mapping required")

    for snapshot in source.get("period_close_snapshots", []):
        family_id, snapshot_id = snapshot.get("family_id"), snapshot.get("id")
        report = report_for(family_id)
        if report is None:
            global_exceptions.append({"table": "period_close_snapshots", "id": snapshot_id, "reason": "missing family"})
            continue
        snapshot_active = _boolean(snapshot.get("is_active"))
        if snapshot_active is None:
            report["blocking_reasons"].append(
                f"period snapshot {snapshot_id}: malformed or missing active-state flag"
            )
        created_at = _parse_legacy_datetime(snapshot.get("created_at"))
        if created_at is None:
            report["blocking_reasons"].append(
                f"period snapshot {snapshot_id}: missing or invalid timestamp prevents deterministic ordering"
            )
        payload = snapshot.get("snapshot_json")
        try:
            parsed = json.loads(payload or "{}")
            if not isinstance(parsed, dict):
                raise ValueError("snapshot payload must be a JSON object")
        except (TypeError, ValueError, json.JSONDecodeError) as exc:
            report["blocking_reasons"].append(f"period snapshot {snapshot_id}: invalid JSON payload ({exc})")
            parsed = {}
        previous_label = snapshot.get("previous_period") or ""
        next_label = snapshot.get("next_period") or ""
        if not isinstance(previous_label, str) or len(previous_label) > 80:
            report["blocking_reasons"].append(f"period snapshot {snapshot_id}: invalid previous-period label")
            previous_label = str(previous_label)[:80]
        if not isinstance(next_label, str) or len(next_label) > 80:
            report["blocking_reasons"].append(f"period snapshot {snapshot_id}: invalid next-period label")
            next_label = str(next_label)[:80]
        raw_payload = payload if isinstance(payload, str) else json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))
        if snapshot_active is True:
            report["blocking_reasons"].append(
                f"period snapshot {snapshot_id}: active legacy undo requires a V2 restore workflow; resolve before migration"
            )
        report["period_close_snapshots"].append({
            "id": snapshot_id,
            "previous_period": previous_label,
            "next_period": next_label,
            "is_active": snapshot_active,
            "created_at": created_at.isoformat() if created_at else "",
            "created_at_present": created_at is not None,
            "payload_top_level_keys": sorted(str(key) for key in parsed),
        })
        report["projected_v2_legacy_period_snapshots"].append({
            "source_id": snapshot_id,
            "previous_period_label": previous_label,
            "next_period_label": next_label,
            "snapshot_json": raw_payload,
            "is_active": bool(snapshot_active),
            "created_at_datetime": created_at.isoformat() if created_at else None,
        })
        report["warnings"].append(
            f"period snapshot {snapshot_id}: raw legacy undo payload is retained for audit; automatic V2 restore is not implemented"
        )

    for table_name in FINANCE_TABLES[:-1]:
        for row in source.get(table_name, []):
            if row.get("family_id") not in families:
                global_exceptions.append({"table": table_name, "id": row.get("id"), "reason": "missing family"})

    for report in by_family.values():
        active_snapshots = [item for item in report["period_close_snapshots"] if item["is_active"]]
        if len(active_snapshots) > 1:
            report["blocking_reasons"].append("multiple active period-close snapshots require manual selection")
        report["period_close_snapshots"].sort(key=lambda item: (item["created_at"], str(item["id"])))
        report["piggy_banks"].sort(
            key=lambda item: (0, int(item["source_id"]))
            if str(item["source_id"]).lstrip("-").isdigit()
            else (1, str(item["source_id"]))
        )
        report["source_identity_manifest"].sort(
            key=lambda item: (item["source_table"], item["source_id"])
        )
        report["projected_v2_categories"].sort(key=lambda item: str(item["source_id"]))
        report["projected_v2_transactions"].sort(
            key=lambda item: (item["occurred_at"], str(item["source_id"]))
        )
        report["projected_v2_mandatory_payments"].sort(
            key=lambda item: str(item["source_id"])
        )
        report["transaction_period_mapping"].sort(
            key=lambda item: (item["occurred_on"], str(item["source_id"]))
        )
        report["warnings"] = sorted(set(report["warnings"]))
        report["blocking_reasons"] = sorted(set(report["blocking_reasons"]))
        report["status"] = (
            "blocked" if report["blocking_reasons"]
            else "ready_with_warnings" if report["warnings"]
            else "ready"
        )

    return {
        "report_version": 1,
        "mode": "read_only_dry_run",
        "source_tables": {name: len(source.get(name, [])) for name in (*REQUIRED_TABLES, *OPTIONAL_TABLES)},
        "families": list(by_family.values()),
        "global_exceptions": sorted(global_exceptions, key=lambda item: (item["table"], str(item["id"]))),
        "migration_performed": False,
        "database_mutated": False,
    }



def reconcile_provenance_manifest(
    expected_manifest: list[dict[str, Any]],
    existing_mappings: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compare a source manifest with destination provenance rows, read-only."""
    def source_key(row: dict[str, Any]) -> tuple[str, str, str] | None:
        values = (row.get("source_system"), row.get("source_table"), row.get("source_id"))
        if any(value is None or not str(value).strip() for value in values):
            return None
        return tuple(str(value) for value in values)

    expected_by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
    mapping_by_key: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    duplicate_expected: set[tuple[str, str, str]] = set()
    duplicate_mappings: set[tuple[str, str, str]] = set()
    destination_sources: dict[tuple[str, str], list[tuple[str, str, str]]] = {}
    malformed_expected: list[int] = []
    malformed_mappings: list[int] = []
    invalid_destination_tables: list[dict[str, str]] = []
    invalid_destination_ids: list[int] = []
    destination_by_source = {
        "categories": "finance_categories_v2",
        "transactions": "finance_transactions_v2",
        "piggy_banks": "finance_accounts_v2",
        "mandatory_payments": "finance_mandatory_payments_v2",
        "period_close_snapshots": "finance_legacy_period_snapshots_v2",
    }

    def valid_fingerprint(value: Any) -> bool:
        if not isinstance(value, str) or len(value) != 64:
            return False
        try:
            int(value, 16)
            return True
        except ValueError:
            return False

    for index, row in enumerate(expected_manifest):
        key = source_key(row)
        fingerprint = row.get("source_fingerprint")
        family_id = row.get("family_id")
        if (
            key is None or key[0] != "legacy_family_center"
            or key[1] not in {"categories", "transactions", "piggy_banks", "mandatory_payments", "period_close_snapshots"}
            or not valid_fingerprint(fingerprint)
            or not isinstance(family_id, int) or isinstance(family_id, bool) or family_id <= 0
        ):
            malformed_expected.append(index)
            continue
        if key in expected_by_key:
            duplicate_expected.add(key)
        else:
            expected_by_key[key] = row

    for index, row in enumerate(existing_mappings):
        key = source_key(row)
        destination_table = row.get("destination_table")
        destination_id = row.get("destination_id")
        fingerprint = row.get("source_fingerprint")
        if (
            key is None or key[0] != "legacy_family_center"
            or key[1] not in {"categories", "transactions", "piggy_banks", "mandatory_payments", "period_close_snapshots"}
            or not destination_table
            or not valid_fingerprint(fingerprint)
            or not isinstance(row.get("family_id"), int)
            or isinstance(row.get("family_id"), bool) or row["family_id"] <= 0
        ):
            malformed_mappings.append(index)
            continue
        if not isinstance(destination_id, int) or isinstance(destination_id, bool) or destination_id <= 0:
            invalid_destination_ids.append(index)
            continue
        expected_destination = destination_by_source.get(key[1])
        if expected_destination is None or destination_table != expected_destination:
            invalid_destination_tables.append({
                "source_table": key[1],
                "source_id": key[2],
                "destination_table": str(destination_table),
            })
            continue
        mapping_by_key.setdefault(key, []).append(row)
        destination_key = (str(destination_table), str(destination_id))
        destination_sources.setdefault(destination_key, []).append(key)
        if len(mapping_by_key[key]) > 1:
            duplicate_mappings.add(key)

    duplicate_destinations = sorted(
        (table, destination_id)
        for (table, destination_id), keys in destination_sources.items()
        if len(keys) > 1
    )
    missing: list[dict[str, str]] = []
    changed: list[dict[str, str]] = []
    family_mismatches: list[dict[str, str]] = []
    matched: list[dict[str, str]] = []

    for key, expected in sorted(expected_by_key.items()):
        mappings = mapping_by_key.get(key, [])
        label = {"source_system": key[0], "source_table": key[1], "source_id": key[2]}
        if not mappings:
            missing.append(label)
            continue
        if len(mappings) != 1:
            continue
        mapping = mappings[0]
        if mapping["source_fingerprint"] != expected["source_fingerprint"]:
            changed.append(label)
            continue
        if str(mapping.get("family_id")) != str(expected.get("family_id")):
            family_mismatches.append(label)
            continue
        matched.append({
            **label,
            "destination_table": str(mapping["destination_table"]),
            "destination_id": str(mapping["destination_id"]),
        })

    unexpected = [
        {"source_system": key[0], "source_table": key[1], "source_id": key[2]}
        for key in sorted(set(mapping_by_key) - set(expected_by_key))
    ]
    blockers = bool(
        malformed_expected or malformed_mappings or duplicate_expected
        or duplicate_mappings or duplicate_destinations or changed
        or family_mismatches or unexpected or invalid_destination_tables
        or invalid_destination_ids
    )
    status = "blocked" if blockers else "incomplete" if missing else "complete"
    return {
        "status": status,
        "expected_count": len(expected_manifest),
        "mapped_count": len(matched),
        "missing_mappings": missing,
        "fingerprint_mismatches": changed,
        "family_mismatches": family_mismatches,
        "unexpected_mappings": unexpected,
        "duplicate_expected_source_keys": [
            {"source_system": key[0], "source_table": key[1], "source_id": key[2]}
            for key in sorted(duplicate_expected)
        ],
        "duplicate_mapped_source_keys": [
            {"source_system": key[0], "source_table": key[1], "source_id": key[2]}
            for key in sorted(duplicate_mappings)
        ],
        "duplicate_destination_keys": [
            {"destination_table": table, "destination_id": destination_id}
            for table, destination_id in duplicate_destinations
        ],
        "malformed_expected_rows": malformed_expected,
        "malformed_mapping_rows": malformed_mappings,
        "invalid_destination_tables": invalid_destination_tables,
        "invalid_destination_ids": invalid_destination_ids,
        "matched_mappings": matched,
        "database_mutated": False,
    }


def extract(engine: Engine) -> dict[str, Any]:
    # SQLAlchemy Inspector API is used explicitly to avoid assuming all tables exist.
    from sqlalchemy import inspect
    available = set(inspect(engine).get_table_names())
    missing = [name for name in REQUIRED_TABLES if name not in available]
    if missing:
        raise RuntimeError("Legacy DB is missing required tables: " + ", ".join(missing))
    source = {name: _records(engine, name) for name in REQUIRED_TABLES}
    source.update({name: _records(engine, name) for name in OPTIONAL_TABLES if name in available})
    return build_report(source)


def human_summary(report: dict[str, Any]) -> str:
    lines = [
        "Family Center — finance migration dry-run",
        "Mode: READ ONLY (no migration, no database writes)",
        "Source row counts: " + ", ".join(f"{name}={count}" for name, count in report["source_tables"].items()),
        "",
    ]
    for family in report["families"]:
        lines.append(
            f"Family {family['family_id']}: {family['status']} | "
            f"tx={family['source_counts']['transactions']} | "
            f"transaction groups={len(family['transaction_totals'])} | "
            f"piggy-bank balance sum={family['piggy_bank_balance_total']:.2f} | "
            f"individual piggy banks={len(family['piggy_banks'])} | "
            f"mandatory definitions={family['mandatory_payment_definitions']} | "
            f"archived tx={family['archived_transaction_count']} | "
            f"active tx={family['active_transaction_count']} | "
            f"salary contributions={family['salary_contribution_count']} | "
            f"period snapshots={len(family['period_close_snapshots'])}"
        )
        lines.extend("  BLOCK: " + reason for reason in family["blocking_reasons"])
        lines.extend("  WARN: " + reason for reason in family["warnings"])
    if report["global_exceptions"]:
        lines.append("")
        lines.append(f"Global exceptions: {len(report['global_exceptions'])}")
        lines.extend(f"  {item['table']}#{item['id']}: {item['reason']}" for item in report["global_exceptions"])
    return "\n".join(lines)


def build_read_only_engine(database_path: Path) -> Engine:
    """Open an existing SQLite file with URI mode=ro; writes are rejected by SQLite."""
    resolved = database_path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"database file does not exist: {resolved}")
    url = f"sqlite:///file:{resolved.as_posix()}?mode=ro&uri=true"
    return create_engine(url, connect_args={"uri": True}, pool_pre_ping=True)


def has_blockers(report: dict[str, Any]) -> bool:
    return bool(report["global_exceptions"]) or any(
        family["status"] == "blocked" for family in report["families"]
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", help="Path to legacy SQLite DB (opened read-only)")
    parser.add_argument("--json", dest="json_path", help="Optional output JSON path")
    args = parser.parse_args()
    db_path = Path(args.database).expanduser().resolve()
    try:
        engine = build_read_only_engine(db_path)
    except FileNotFoundError as exc:
        parser.error(str(exc))
    try:
        report = extract(engine)
    finally:
        engine.dispose()
    print(human_summary(report))
    serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.json_path:
        Path(args.json_path).expanduser().write_text(serialized + "\n", encoding="utf-8")
    return 2 if has_blockers(report) else 0


if __name__ == "__main__":
    raise SystemExit(main())
