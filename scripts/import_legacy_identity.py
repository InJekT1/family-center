"""Explicit, transactional identity-only import from a legacy SQLite copy.

Default mode is a read-only dry run. Applying requires --apply and
--backup-verified; warnings additionally require --accept-warnings.
The destination must already be Alembic-migrated and otherwise empty.
"""
from __future__ import annotations

import argparse
import json
import math
import sqlite3
from pathlib import Path
from typing import Any

from scripts.identity_migration_dry_run import build_report, open_read_only


FAMILY_FIELDS = (
    "id", "name", "invite_code", "current_period", "budget_close_day",
    "food_fund_budget", "food_fund_spent", "household_fund_budget", "household_fund_spent",
)
USER_FIELDS = (
    "id", "username", "display_name", "hashed_password", "family_id", "is_admin",
    "role", "birth_date", "gender", "theme", "show_budget", "show_shopping",
    "show_tasks", "show_auto", "show_english", "show_chat", "show_health",
    "show_recipes", "show_bdays", "show_storage", "last_seen", "push_enabled",
    "mute_until", "show_statuses", "salary_day",
)
FAMILY_DEFAULTS = {
    "current_period": "", "budget_close_day": 9, "food_fund_budget": 0.0,
    "food_fund_spent": 0.0, "household_fund_budget": 0.0, "household_fund_spent": 0.0,
}
USER_DEFAULTS = {
    "role": "close_circle", "birth_date": "", "gender": "M", "theme": "dark",
    "show_budget": True, "show_shopping": True, "show_tasks": True, "show_auto": True,
    "show_english": True, "show_chat": True, "show_health": True, "show_recipes": True,
    "show_bdays": True, "show_storage": True, "last_seen": None, "push_enabled": True,
    "mute_until": None, "show_statuses": True, "salary_day": None,
}


def _row_value(row: sqlite3.Row, key: str, default: Any) -> Any:
    return row[key] if key in row.keys() and row[key] is not None else default


def _boolean(value: Any, field: str, default: bool) -> bool:
    if value is None:
        return default
    if value in (True, 1, "1", "true", "True"):
        return True
    if value in (False, 0, "0", "false", "False"):
        return False
    raise ValueError(f"Cannot map malformed boolean field: {field}")


def _finite_float(value: Any, field: str, default: float) -> float:
    if value is None:
        return default
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Cannot map malformed numeric field: {field}") from exc
    if not math.isfinite(result):
        raise ValueError(f"Cannot map non-finite numeric field: {field}")
    return result


def _insert_rows(
    connection: sqlite3.Connection,
    table: str,
    fields: tuple[str, ...],
    rows: list[dict[str, Any]],
) -> None:
    quoted_table = '"' + table.replace('"', '""') + '"'
    quoted_fields = ", ".join('"' + field.replace('"', '""') + '"' for field in fields)
    placeholders = ", ".join("?" for _ in fields)
    query = f"INSERT INTO {quoted_table} ({quoted_fields}) VALUES ({placeholders})"
    connection.executemany(query, [tuple(row[field] for field in fields) for row in rows])


def _destination_inventory(connection: sqlite3.Connection) -> tuple[set[str], dict[str, int]]:
    names = {
        str(row[0]) for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )
    }
    counts = {
        name: int(connection.execute(
            'SELECT COUNT(*) FROM "' + name.replace('"', '""') + '"'
        ).fetchone()[0])
        for name in sorted(names)
    }
    return names, counts


def _map_family(row: sqlite3.Row) -> dict[str, Any]:
    mapped = {
        "id": int(row["id"]),
        "name": str(row["name"]).strip(),
        "invite_code": str(row["invite_code"]).strip().upper(),
    }
    for field, default in FAMILY_DEFAULTS.items():
        value = _row_value(row, field, default)
        if field in {"food_fund_budget", "food_fund_spent", "household_fund_budget", "household_fund_spent"}:
            value = _finite_float(value, field, float(default))
        elif field == "budget_close_day":
            value = int(value)
        else:
            value = str(value or "")
        mapped[field] = value
    return mapped


def _map_user(row: sqlite3.Row) -> dict[str, Any]:
    mapped = {
        "id": int(row["id"]),
        "username": str(row["username"]).strip().lower(),
        "display_name": str(row["display_name"]).strip(),
        "hashed_password": row["hashed_password"],
        "family_id": int(row["family_id"]) if row["family_id"] is not None else None,
        "is_admin": int(_boolean(row["is_admin"], "is_admin", False)),
    }
    for field, default in USER_DEFAULTS.items():
        value = _row_value(row, field, default)
        if field in {
            "show_budget", "show_shopping", "show_tasks", "show_auto", "show_english",
            "show_chat", "show_health", "show_recipes", "show_bdays", "show_storage",
            "push_enabled", "show_statuses",
        }:
            value = int(_boolean(value, field, bool(default)))
        elif field == "salary_day":
            value = int(value) if value is not None else None
        elif field in {"role", "birth_date", "gender", "theme"}:
            value = str(value or default)
        mapped[field] = value
    return mapped


def run_import(
    source_path: Path,
    destination_path: Path,
    *,
    apply: bool = False,
    backup_verified: bool = False,
    accept_warnings: bool = False,
) -> dict[str, Any]:
    """Preflight or import family/user rows; never modify the source database."""
    source = source_path.expanduser().resolve()
    destination = destination_path.expanduser().resolve()
    if source == destination:
        raise ValueError("Source and destination must be separate database files")
    if not destination.is_file():
        raise FileNotFoundError("Destination V2 database must exist and be migrated first")
    if apply and not backup_verified:
        raise ValueError("Applying requires explicit confirmation that the source backup was verified")

    source_connection = open_read_only(source)
    source_connection.row_factory = sqlite3.Row
    destination_connection = sqlite3.connect(destination)
    destination_connection.row_factory = sqlite3.Row
    try:
        if not apply:
            destination_connection.execute("PRAGMA query_only = ON")
        source_report = build_report(source_connection)
        names, destination_counts = _destination_inventory(destination_connection)
        missing_tables = sorted({"families", "users", "alembic_version"} - names)
        if missing_tables:
            raise ValueError("Destination is missing migrated V2 identity tables")
        versions = {
            str(row[0]) for row in destination_connection.execute(
                "SELECT version_num FROM alembic_version"
            ).fetchall()
        }
        if versions != {"0043_workspace_owner_scope"}:
            raise ValueError("Destination must be upgraded to Alembic head 0043_workspace_owner_scope")
        for table, required in (
            ("families", set(FAMILY_FIELDS)),
            ("users", set(USER_FIELDS)),
        ):
            actual = {
                str(row[1]) for row in destination_connection.execute(
                    'PRAGMA table_info("' + table + '")'
                ).fetchall()
            }
            if not required.issubset(actual):
                raise ValueError(f"Destination {table} table is missing required V2 columns")

        nonempty_destination = {
            table: count for table, count in destination_counts.items()
            if table != "alembic_version" and count > 0
        }
        blockers = list(source_report.get("global_blockers", []))
        if source_report.get("status") == "blocked":
            blockers.append("legacy identity preflight is blocked")
        if nonempty_destination:
            blockers.append("destination V2 database is not empty")
        status = "blocked" if blockers else source_report.get("status", "blocked")
        result = {
            "report_version": 1,
            "mode": "identity_only_import_dry_run" if not apply else "identity_only_import",
            "status": status,
            "source_user_count": source_report.get("user_count", 0),
            "source_family_count": source_report.get("family_count", 0),
            "source_familyless_user_count": source_report.get("familyless_user_count", 0),
            "source_preflight_status": source_report.get("status"),
            "source_warnings": source_report.get("global_warnings", []),
            "destination_table_counts": destination_counts,
            "destination_empty": not bool(nonempty_destination),
            "global_blockers": sorted(set(blockers)),
            "import_performed": False,
            "source_database_mutated": False,
            "password_hashes_copied": False,
            "sensitive_values_exported": False,
        }
        if not apply or blockers:
            return result
        if source_report.get("global_warnings") and not accept_warnings:
            raise ValueError("Source has warnings; review them and pass --accept-warnings to proceed")

        destination_connection.execute("PRAGMA foreign_keys = ON")
        try:
            destination_connection.execute("BEGIN IMMEDIATE")
            family_rows = [
                _map_family(row) for row in source_connection.execute(
                    "SELECT * FROM families ORDER BY id"
                ).fetchall()
            ]
            user_rows = [
                _map_user(row) for row in source_connection.execute(
                    "SELECT * FROM users ORDER BY id"
                ).fetchall()
            ]
            _insert_rows(destination_connection, "families", FAMILY_FIELDS, family_rows)
            _insert_rows(destination_connection, "users", USER_FIELDS, user_rows)
            destination_connection.commit()
        except Exception:
            destination_connection.rollback()
            raise

        _final_names, final_counts = _destination_inventory(destination_connection)
        result.update({
            "status": "imported",
            "destination_table_counts": final_counts,
            "imported_user_count": len(user_rows),
            "imported_family_count": len(family_rows),
            "import_performed": True,
            "password_hashes_copied": True,
        })
        return result
    finally:
        source_connection.close()
        destination_connection.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Legacy SQLite database (opened read-only)")
    parser.add_argument("destination", type=Path, help="Already-migrated, empty V2 SQLite database")
    parser.add_argument("--apply", action="store_true", help="Perform the identity-only import")
    parser.add_argument("--backup-verified", action="store_true",
                        help="Confirm a restorable backup of the legacy source was verified")
    parser.add_argument("--accept-warnings", action="store_true",
                        help="Explicitly accept optional-column/default warnings from preflight")
    args = parser.parse_args()
    try:
        report = run_import(
            args.source, args.destination, apply=args.apply,
            backup_verified=args.backup_verified, accept_warnings=args.accept_warnings,
        )
    except (FileNotFoundError, ValueError, sqlite3.Error) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 2 if report["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
