"""Read-only post-materialization reconciliation for finance staging databases."""
from __future__ import annotations

import math
from typing import Any

from sqlalchemy import MetaData, Table, select, inspect
from sqlalchemy.engine import Engine

from scripts.finance_migration_dry_run import reconcile_provenance_manifest


DESTINATIONS = {
    "categories": "finance_categories_v2",
    "transactions": "finance_transactions_v2",
    "piggy_banks": "finance_accounts_v2",
    "mandatory_payments": "finance_mandatory_payments_v2",
    "period_close_snapshots": "finance_legacy_period_snapshots_v2",
}


def audit_materialized_finance(engine: Engine, report: dict[str, Any]) -> dict[str, Any]:
    """Compare every supported source projection with its mapped staging row.

    Read-only: archived legacy undo payloads are compared in a dedicated table;
    active undo snapshots block the dry-run because V2 restore is not implemented.
    """
    if engine.dialect.name != "sqlite":
        raise RuntimeError("finance staging audit is restricted to SQLite")
    if report.get("mode") != "read_only_dry_run" or report.get("migration_performed") is not False:
        raise ValueError("audit requires an unmodified read-only dry-run report")

    required = {
        "migration_rehearsal_guard", "legacy_record_maps_v2", "finance_periods_v2",
        "finance_income_schedules_v2", "finance_account_entries_v2", *DESTINATIONS.values(),
    }
    missing = required - set(inspect(engine).get_table_names())
    if missing:
        raise RuntimeError("staging schema is incomplete: " + ", ".join(sorted(missing)))

    metadata = MetaData()
    tables = {name: Table(name, metadata, autoload_with=engine) for name in required}
    issues: list[str] = []
    family_results: list[dict[str, Any]] = []

    with engine.connect() as connection:
        guards = connection.execute(select(tables["migration_rehearsal_guard"])).mappings().all()
        if len(guards) != 1 or guards[0].get("environment") != "staging":
            raise RuntimeError("database is not explicitly marked as a staging rehearsal target")

        mappings = [dict(row) for row in connection.execute(
            select(tables["legacy_record_maps_v2"])
        ).mappings().all()]
        expected_manifest = [
            item for family in report.get("families", [])
            for item in family.get("source_identity_manifest", [])
            if item.get("source_table") in DESTINATIONS
        ]
        provenance = reconcile_provenance_manifest(expected_manifest, mappings)
        if provenance["status"] != "complete":
            issues.append("provenance status is " + provenance["status"])
        mapping_by_key = {
            (row["source_system"], row["source_table"], row["source_id"]): row
            for row in mappings
        }

        for family in report.get("families", []):
            family_id = family["family_id"]
            projections = {
                "categories": family.get("projected_v2_categories", []),
                "transactions": family.get("projected_v2_transactions", []),
                "piggy_banks": family.get("piggy_banks", []),
                "mandatory_payments": family.get("projected_v2_mandatory_payments", []),
                "period_close_snapshots": family.get("projected_v2_legacy_period_snapshots", []),
            }
            counts = {kind: {"expected": len(rows), "actual": 0} for kind, rows in projections.items()}
            transaction_totals: dict[str, dict[str, float | int]] = {}
            period_keys: set[tuple[str, str]] = set()
            account_balances: list[dict[str, Any]] = []
            opening_entries_expected = 0
            opening_entries_actual = 0

            for kind, rows in projections.items():
                table = tables[DESTINATIONS[kind]]
                for projection in rows:
                    source_id = projection["source_id"]
                    key = ("legacy_family_center", kind, str(source_id))
                    mapping = mapping_by_key.get(key)
                    if mapping is None:
                        issues.append(f"family {family_id}: missing mapping for {kind}#{source_id}")
                        continue
                    if mapping["destination_table"] != table.name or mapping["family_id"] != family_id:
                        issues.append(f"family {family_id}: invalid mapping target for {kind}#{source_id}")
                        continue
                    actual = connection.execute(
                        select(table).where(table.c.id == mapping["destination_id"])
                    ).mappings().one_or_none()
                    if actual is None or actual["family_id"] != family_id:
                        issues.append(f"family {family_id}: missing or cross-family destination for {kind}#{source_id}")
                        continue
                    counts[kind]["actual"] += 1

                    if kind == "transactions":
                        amount = float(actual["amount"])
                        entry_type = str(actual["entry_type"])
                        bucket = transaction_totals.setdefault(entry_type, {"count": 0, "amount_sum": 0.0})
                        bucket["count"] += 1
                        bucket["amount_sum"] = round(float(bucket["amount_sum"]) + amount, 2)
                        if not math.isclose(amount, float(projection["amount"]), rel_tol=1e-9, abs_tol=1e-6):
                            issues.append(f"family {family_id}: transaction amount mismatch for source #{source_id}")
                        for field in ("entry_type", "category", "user_id", "comment", "is_personal", "is_salary_contribution", "author_name", "is_archived"):
                            if actual[field] != projection[field]:
                                issues.append(f"family {family_id}: transaction {field} mismatch for source #{source_id}")
                        period = tables["finance_periods_v2"]
                        period_row = connection.execute(
                            select(period.c.start_date, period.c.end_date, period.c.family_id)
                            .where(period.c.id == actual["period_id"])
                        ).mappings().one_or_none()
                        expected_period = (projection["period_start_date"], projection["period_end_date"])
                        if period_row is None or period_row["family_id"] != family_id:
                            issues.append(f"family {family_id}: transaction period missing for source #{source_id}")
                        else:
                            actual_period = (period_row["start_date"].isoformat(), period_row["end_date"].isoformat())
                            if actual_period != expected_period:
                                issues.append(f"family {family_id}: transaction period mismatch for source #{source_id}")
                            period_keys.add(actual_period)
                    elif kind == "piggy_banks":
                        expected_account = projection["projected_v2_account"]
                        expected_balance = float(expected_account["opening_balance"])
                        actual_balance = float(actual["balance"])
                        account_balances.append({"source_id": str(source_id), "expected": expected_balance, "actual": actual_balance})
                        if not math.isclose(actual_balance, expected_balance, rel_tol=1e-9, abs_tol=1e-6):
                            issues.append(f"family {family_id}: account balance mismatch for source #{source_id}")
                        for field, expected in {
                            "owner_id": expected_account["owner_id"], "name": expected_account["name"],
                            "target_amount": expected_account["target_amount"], "is_shared": expected_account["is_shared"],
                            "is_active": True,
                            "sub_tag": expected_account["sub_tag"],
                            "is_main": expected_account["is_main"],
                            "months_to_goal": expected_account["months_to_goal"],
                            "allocation_percent": float(expected_account["allocation_percent"]),
                            "is_manual_percent": expected_account["is_manual_percent"],
                            "allowed_users": expected_account["allowed_users"],
                        }.items():
                            if actual[field] != expected:
                                issues.append(f"family {family_id}: account {field} mismatch for source #{source_id}")

                        opening = expected_account.get("opening_entry")
                        if opening:
                            opening_entries_expected += 1
                            ledger = tables["finance_account_entries_v2"]
                            candidates = connection.execute(
                                select(ledger).where(
                                    ledger.c.family_id == family_id,
                                    ledger.c.account_id == actual["id"],
                                    ledger.c.user_id == expected_account["owner_id"],
                                    ledger.c.action == opening["action"],
                                    ledger.c.comment == "Начальный остаток при переносе из legacy",
                                )
                            ).mappings().all()
                            exact = [
                                entry for entry in candidates
                                if math.isclose(float(entry["amount"]), float(opening["amount"]), rel_tol=1e-9, abs_tol=1e-6)
                                and math.isclose(float(entry["balance_after"]), float(opening["balance_after"]), rel_tol=1e-9, abs_tol=1e-6)
                            ]
                            if len(exact) != 1:
                                issues.append(f"family {family_id}: opening ledger entry missing, changed or duplicated for source #{source_id}")
                            else:
                                opening_entries_actual += 1
                    elif kind == "categories":
                        for field in ("entry_type", "name", "is_active"):
                            if actual[field] != projection[field]:
                                issues.append(f"family {family_id}: category {field} mismatch for source #{source_id}")
                    elif kind == "period_close_snapshots":
                        from datetime import datetime
                        expected_created_at = datetime.fromisoformat(projection["created_at_datetime"])
                        for field, expected in {
                            "previous_period_label": projection["previous_period_label"],
                            "next_period_label": projection["next_period_label"],
                            "snapshot_json": projection["snapshot_json"],
                            "is_active": projection["is_active"],
                            "created_at": expected_created_at,
                        }.items():
                            if actual[field] != expected:
                                issues.append(f"family {family_id}: legacy period snapshot {field} mismatch for source #{source_id}")
                    elif kind == "mandatory_payments":
                        for field, expected in {
                            "title": projection["title"], "owner_id": projection["owner_id"],
                            "due_day": projection["due_day"], "category": projection["category"],
                            "is_shared": projection["is_shared"], "is_active": True,
                        }.items():
                            if actual[field] != expected:
                                issues.append(f"family {family_id}: mandatory payment {field} mismatch for source #{source_id}")
                        if not math.isclose(float(actual["expected_amount"]), float(projection["expected_amount"]), rel_tol=1e-9, abs_tol=1e-6):
                            issues.append(f"family {family_id}: mandatory payment amount mismatch for source #{source_id}")

            for kind, values in counts.items():
                if values["expected"] != values["actual"]:
                    issues.append(f"family {family_id}: {kind} count mismatch (expected {values['expected']}, actual {values['actual']})")

            expected_period_keys = {
                (item["period_start_date"], item["period_end_date"])
                for item in projections["transactions"]
            }
            if period_keys != expected_period_keys:
                issues.append(f"family {family_id}: materialized period set differs from transaction projection")

            expected_totals: dict[str, dict[str, float | int]] = {}
            for item in projections["transactions"]:
                bucket = expected_totals.setdefault(item["entry_type"], {"count": 0, "amount_sum": 0.0})
                bucket["count"] += 1
                bucket["amount_sum"] = round(float(bucket["amount_sum"]) + float(item["amount"]), 2)
            if set(transaction_totals) != set(expected_totals):
                issues.append(f"family {family_id}: transaction type groups differ")
            for entry_type, expected in expected_totals.items():
                actual = transaction_totals.get(entry_type, {"count": 0, "amount_sum": 0.0})
                if expected["count"] != actual["count"] or not math.isclose(
                    float(expected["amount_sum"]), float(actual["amount_sum"]), rel_tol=1e-9, abs_tol=1e-6
                ):
                    issues.append(f"family {family_id}: transaction totals mismatch for {entry_type}")

            schedule_table = tables["finance_income_schedules_v2"]
            expected_schedules = family.get("projected_v2_income_schedules", [])
            actual_schedules = connection.execute(
                select(schedule_table).where(schedule_table.c.family_id == family_id)
            ).mappings().all()
            for expected in expected_schedules:
                if not any(
                    row["user_id"] == expected["user_id"]
                    and row["day_of_month"] == expected["day_of_month"]
                    and row["title"] == expected["title"]
                    for row in actual_schedules
                ):
                    issues.append(f"family {family_id}: income schedule missing for user {expected['user_id']} day {expected['day_of_month']}")

            family_results.append({
                "family_id": family_id,
                "counts": counts,
                "transaction_totals": transaction_totals,
                "period_count": len(period_keys),
                "account_balances": account_balances,
                "opening_ledger_entries": {"expected": opening_entries_expected, "actual": opening_entries_actual},
                "income_schedules_expected": len(expected_schedules),
                "income_schedules_actual": len(actual_schedules),
                "legacy_period_snapshots_preserved": counts["period_close_snapshots"]["actual"],
            })

    return {
        "status": "complete" if not issues else "blocked",
        "issues": issues,
        "provenance": {"status": provenance["status"], "expected_count": provenance["expected_count"], "mapped_count": provenance["mapped_count"]},
        "families": family_results,
        "database_mutated": False,
    }
