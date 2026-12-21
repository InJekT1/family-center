"""Read-only inventory and parity dry-run for legacy calendar reminders.

Usage: python scripts/calendar_migration_dry_run.py /path/to/family.db [--json report.json]
Source SQLite is opened in mode=ro. No destination writes are performed.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import MetaData, Table, create_engine, inspect, select
from sqlalchemy.engine import Engine

REQUIRED_TABLES = ("families", "users", "calendar_reminders")
V2_INTERVALS = {"once", "daily", "weekly", "monthly", "3months", "6months", "yearly", "custom"}


def _records(engine: Engine, table_name: str) -> list[dict[str, Any]]:
    table = Table(table_name, MetaData(), autoload_with=engine)
    with engine.connect() as connection:
        return [dict(row._mapping) for row in connection.execute(select(table))]


def _date(value: Any) -> datetime | None:
    if value is None or not str(value).strip():
        return None
    raw = str(value).strip()
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        # Legacy values may be stored as date/time strings without ISO T.
        for pattern in ("%Y-%m-%d %H:%M", "%Y-%m-%d", "%d.%m.%Y %H:%M", "%d.%m.%Y"):
            try:
                return datetime.strptime(raw, pattern)
            except ValueError:
                continue
    return None


def _allowed_ids(value: Any) -> tuple[list[int], bool]:
    raw = str(value or "").strip()
    if not raw:
        return [], False
    tokens = [item.strip() for item in raw.split(",") if item.strip()]
    parsed: list[int] = []
    malformed = False
    for token in tokens:
        try:
            number = int(token)
            if number <= 0:
                malformed = True
            else:
                parsed.append(number)
        except ValueError:
            malformed = True
    return sorted(set(parsed)), malformed or len(parsed) != len(tokens)


def build_report(source: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    families = {row.get("id"): row for row in source.get("families", [])}
    users = {row.get("id"): row for row in source.get("users", [])}
    rows = source.get("calendar_reminders", [])
    reports = {
        fid: {"family_id": fid, "reminder_count": 0, "repeat_counts": {},
              "shared_count": 0, "private_count": 0, "restricted_count": 0,
              "warnings": [], "blocking_reasons": [], "status": "ready"}
        for fid in sorted(families, key=str)
    }
    exceptions: list[dict[str, Any]] = []
    seen: set[tuple[Any, Any]] = set()
    for row in rows:
        fid, rid = row.get("family_id"), row.get("id")
        report = reports.get(fid)
        if report is None:
            exceptions.append({"table": "calendar_reminders", "id": rid, "reason": "missing family"})
            continue
        report["reminder_count"] += 1
        identity = (fid, rid)
        if identity in seen:
            report["blocking_reasons"].append(f"duplicate source reminder identity {rid}")
        seen.add(identity)

        owner = users.get(row.get("owner_id"))
        if owner is None or owner.get("family_id") != fid:
            report["blocking_reasons"].append(f"reminder {rid}: owner missing or belongs to another family")

        interval = str(row.get("repeat_interval") or "once").strip().lower()
        report["repeat_counts"][interval] = report["repeat_counts"].get(interval, 0) + 1
        if interval not in V2_INTERVALS:
            report["blocking_reasons"].append(f"reminder {rid}: unsupported recurrence {interval!r}")

        starts = _date(row.get("remind_at"))
        if starts is None:
            report["blocking_reasons"].append(f"reminder {rid}: missing or unparseable remind_at")
        custom = _date(row.get("custom_next_date"))
        if interval == "custom":
            if custom is None:
                report["blocking_reasons"].append(f"reminder {rid}: custom recurrence lacks a valid next date")
            elif starts is not None:
                try:
                    if custom <= starts:
                        report["blocking_reasons"].append(f"reminder {rid}: custom next date is not after remind_at")
                except TypeError:
                    report["blocking_reasons"].append(f"reminder {rid}: custom date timezone mismatch")
        elif row.get("custom_next_date"):
            report["warnings"].append(f"reminder {rid}: custom_next_date exists for non-custom recurrence; target mapping must discard or reconcile")

        shared = row.get("is_shared")
        if shared not in (True, False, 0, 1, "0", "1"):
            report["blocking_reasons"].append(f"reminder {rid}: malformed visibility flag")
        elif shared in (True, 1, "1"):
            report["shared_count"] += 1
        else:
            report["private_count"] += 1

        allowed, malformed = _allowed_ids(row.get("allowed_users"))
        if malformed:
            report["blocking_reasons"].append(f"reminder {rid}: malformed allowed_users list")
        elif allowed:
            report["restricted_count"] += 1
            outsiders = [uid for uid in allowed if users.get(uid) is None or users[uid].get("family_id") != fid]
            if outsiders:
                report["blocking_reasons"].append(f"reminder {rid}: allowed_users contains non-family member IDs")
            if shared in (False, 0, "0"):
                report["warnings"].append(f"reminder {rid}: private flag plus allow-list; exact precedence needs semantic review")
        if not str(row.get("title") or "").strip():
            report["warnings"].append(f"reminder {rid}: empty title")

    for report in reports.values():
        report["repeat_counts"] = dict(sorted(report["repeat_counts"].items()))
        report["warnings"] = sorted(set(report["warnings"]))
        report["blocking_reasons"] = sorted(set(report["blocking_reasons"]))
        report["status"] = ("blocked" if report["blocking_reasons"] else
                            "ready_with_warnings" if report["warnings"] else "ready")
    return {
        "report_version": 1, "mode": "read_only_dry_run",
        "source_tables": {name: len(source.get(name, [])) for name in REQUIRED_TABLES},
        "families": list(reports.values()),
        "global_exceptions": sorted(exceptions, key=lambda item: (item["table"], str(item["id"]))),
        "migration_performed": False, "database_mutated": False,
        "privacy_note": "Reminder titles and notes are intentionally omitted from the report.",
    }


def extract(engine: Engine) -> dict[str, Any]:
    available = set(inspect(engine).get_table_names())
    missing = [name for name in REQUIRED_TABLES if name not in available]
    if missing:
        raise RuntimeError("Legacy DB is missing required tables: " + ", ".join(missing))
    return build_report({name: _records(engine, name) for name in REQUIRED_TABLES})


def human_summary(report: dict[str, Any]) -> str:
    lines = ["Family Center — calendar migration dry-run",
             "Mode: READ ONLY (no migration, no database writes)",
             "Source row counts: " + ", ".join(f"{name}={count}" for name, count in report["source_tables"].items()), ""]
    for family in report["families"]:
        lines.append(f"Family {family['family_id']}: {family['status']} | reminders={family['reminder_count']} | "
                     f"shared={family['shared_count']} | private={family['private_count']} | "
                     f"allow-list={family['restricted_count']} | repeats={family['repeat_counts']}")
        lines.extend("  BLOCK: " + reason for reason in family["blocking_reasons"])
        lines.extend("  WARN: " + reason for reason in family["warnings"])
    if report["global_exceptions"]:
        lines.extend(["", f"Global exceptions: {len(report['global_exceptions'])}"])
        lines.extend(f"  {item['table']}#{item['id']}: {item['reason']}" for item in report["global_exceptions"])
    return "\n".join(lines)


def build_read_only_engine(database_path: Path) -> Engine:
    resolved = database_path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"database file does not exist: {resolved}")
    url = f"sqlite:///file:{resolved.as_posix()}?mode=ro&uri=true"
    return create_engine(url, connect_args={"uri": True}, pool_pre_ping=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", help="Path to legacy DB (opened read-only)")
    parser.add_argument("--json", dest="json_path", help="Optional output JSON path")
    args = parser.parse_args()
    try:
        engine = build_read_only_engine(Path(args.database))
    except FileNotFoundError as exc:
        parser.error(str(exc))
    try:
        report = extract(engine)
    finally:
        engine.dispose()
    print(human_summary(report))
    if args.json_path:
        Path(args.json_path).expanduser().write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 2 if any(family["status"] == "blocked" for family in report["families"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
