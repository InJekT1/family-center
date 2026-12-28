"""Read-only identity and family migration readiness audit.

Usage:
  python scripts/identity_migration_dry_run.py /path/to/family.db [--json report.json]

The source SQLite database is opened in read-only mode. No account data, names,
usernames, password hashes, or invite codes are written to the report.
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any
from urllib.parse import quote

REQUIRED_COLUMNS = {
    "families": {"id", "name", "invite_code"},
    "users": {"id", "username", "display_name", "hashed_password", "family_id", "is_admin"},
}
OPTIONAL_COLUMNS = {
    "families": {"current_period", "budget_close_day", "food_fund_budget",
                 "food_fund_spent", "household_fund_budget", "household_fund_spent"},
    "users": {"role", "birth_date", "gender", "theme", "show_budget", "show_shopping",
              "show_tasks", "show_auto", "show_english", "show_chat", "show_health",
              "show_recipes", "show_bdays", "show_storage", "last_seen", "push_enabled",
              "mute_until", "show_statuses", "salary_day"},
}
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{2,31}$")
SUPPORTED_HASH_PREFIXES = ("$2a$", "$2b$", "$2y$", "pbkdf2_sha256$")


def _identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


def _columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {str(row[1]) for row in connection.execute(
        f"PRAGMA table_info({_identifier(table)})"
    ).fetchall()}


def _rows(connection: sqlite3.Connection, table: str, columns: set[str]) -> list[dict[str, Any]]:
    selected = sorted(columns)
    if not selected:
        return []
    query = "SELECT " + ", ".join(_identifier(name) for name in selected)
    query += " FROM " + _identifier(table)
    return [dict(zip(selected, row)) for row in connection.execute(query).fetchall()]


def _truth(value: Any) -> bool | None:
    if value in (True, 1, "1", "true", "True"):
        return True
    if value in (False, 0, "0", "false", "False"):
        return False
    return None


def _hash_scheme(value: Any) -> str:
    """Return a safe scheme label; never include unknown hash contents in reports."""
    if not isinstance(value, str) or not value:
        return "unsupported"
    if value.startswith(("\\u00242a\\u0024", "\\u00242b\\u0024", "\\u00242y\\u0024")):
        return "bcrypt"
    if value.startswith("pbkdf2_sha256$"):
        return "pbkdf2_sha256"
    return "unsupported"


def build_report(connection: sqlite3.Connection) -> dict[str, Any]:
    """Build a privacy-conscious report without changing the source database."""
    available = {str(row[0]) for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    )}
    missing_tables = sorted(set(REQUIRED_COLUMNS) - available)
    table_counts = {
        table: int(connection.execute(
            f"SELECT COUNT(*) FROM {_identifier(table)}"
        ).fetchone()[0])
        for table in sorted(set(REQUIRED_COLUMNS) & available)
    }
    if missing_tables:
        return {
            "report_version": 1,
            "mode": "read_only_identity_migration_dry_run",
            "status": "blocked",
            "source_counts": table_counts,
            "missing_tables": missing_tables,
            "missing_required_columns": {},
            "missing_optional_columns": {},
            "family_summaries": [],
            "global_blockers": ["required source tables are missing"],
            "global_warnings": [],
            "migration_performed": False,
            "database_mutated": False,
            "sensitive_values_exported": False,
        }

    present_columns = {table: _columns(connection, table) for table in REQUIRED_COLUMNS}
    missing_required = {
        table: sorted(REQUIRED_COLUMNS[table] - present_columns[table])
        for table in REQUIRED_COLUMNS
        if REQUIRED_COLUMNS[table] - present_columns[table]
    }
    missing_optional = {
        table: sorted(OPTIONAL_COLUMNS[table] - present_columns[table])
        for table in OPTIONAL_COLUMNS
        if OPTIONAL_COLUMNS[table] - present_columns[table]
    }
    if missing_required:
        return {
            "report_version": 1,
            "mode": "read_only_identity_migration_dry_run",
            "status": "blocked",
            "source_counts": table_counts,
            "missing_tables": [],
            "missing_required_columns": missing_required,
            "missing_optional_columns": missing_optional,
            "family_summaries": [],
            "global_blockers": ["required identity columns are missing"],
            "global_warnings": [],
            "migration_performed": False,
            "database_mutated": False,
            "sensitive_values_exported": False,
        }

    families = _rows(connection, "families", REQUIRED_COLUMNS["families"] | OPTIONAL_COLUMNS["families"] & present_columns["families"])
    users = _rows(connection, "users", REQUIRED_COLUMNS["users"] | OPTIONAL_COLUMNS["users"] & present_columns["users"])
    family_by_id = {row.get("id"): row for row in families}
    member_counts: Counter = Counter()
    admin_counts: Counter = Counter()
    blockers_by_family: dict[Any, list[str]] = defaultdict(list)
    warnings_by_family: dict[Any, list[str]] = defaultdict(list)
    global_blockers: list[str] = []
    global_warnings: list[str] = []
    exceptions: list[dict[str, Any]] = []

    for family in families:
        family_id = family.get("id")
        invite = str(family.get("invite_code") or "").strip().upper()
        name = str(family.get("name") or "").strip()
        if not name:
            blockers_by_family[family_id].append("family name is empty")
        elif len(name) > 160:
            blockers_by_family[family_id].append("family name exceeds V2 limit")
        if not invite:
            blockers_by_family[family_id].append("family invite code is empty")
        elif len(invite) > 80:
            blockers_by_family[family_id].append("family invite code exceeds V2 limit")
        current_period = str(family.get("current_period") or "")
        if len(current_period) > 32:
            blockers_by_family[family_id].append("family current_period exceeds V2 limit")
        if family.get("budget_close_day") is not None:
            try:
                close_day = int(family["budget_close_day"])
            except (TypeError, ValueError):
                close_day = 0
            if not 1 <= close_day <= 31:
                blockers_by_family[family_id].append("family budget_close_day is outside 1..31")

    normalized_invites: dict[str, list[Any]] = defaultdict(list)
    for family in families:
        normalized = str(family.get("invite_code") or "").strip().upper()
        if normalized:
            normalized_invites[normalized].append(family.get("id"))
    for ids in normalized_invites.values():
        if len(ids) > 1:
            for family_id in ids:
                blockers_by_family[family_id].append("invite code collides after normalization")

    normalized_usernames: dict[str, list[Any]] = defaultdict(list)
    unsupported_hashes: Counter = Counter()
    familyless_users = 0
    for user in users:
        user_id = user.get("id")
        raw_username = str(user.get("username") or "").strip()
        normalized = raw_username.lower()
        if not raw_username:
            exceptions.append({"user_id": user_id, "reason": "username is empty"})
        elif not USERNAME_PATTERN.fullmatch(raw_username):
            exceptions.append({"user_id": user_id, "reason": "username violates V2 format/length"})
        else:
            normalized_usernames[normalized].append(user_id)
        display_name = str(user.get("display_name") or "").strip()
        if not display_name:
            exceptions.append({"user_id": user_id, "reason": "display name is empty"})
        elif len(display_name) > 60:
            exceptions.append({"user_id": user_id, "reason": "display name exceeds V2 limit"})
        password_hash = user.get("hashed_password")
        scheme = _hash_scheme(password_hash)
        if scheme == "unsupported":
            unsupported_hashes[scheme] += 1
            exceptions.append({"user_id": user_id, "reason": "password hash scheme is not supported by V2"})
        if isinstance(password_hash, str) and len(password_hash) > 255:
            exceptions.append({"user_id": user_id, "reason": "password hash exceeds V2 column limit"})
        is_admin = _truth(user.get("is_admin"))
        if is_admin is None:
            exceptions.append({"user_id": user_id, "reason": "is_admin flag is malformed"})
        family_id = user.get("family_id")
        if family_id is None:
            familyless_users += 1
        elif family_id not in family_by_id:
            exceptions.append({"user_id": user_id, "reason": "user references a missing family"})
        else:
            member_counts[family_id] += 1
            if is_admin:
                admin_counts[family_id] += 1
        role = str(user.get("role") or "")
        if len(role) > 32:
            exceptions.append({"user_id": user_id, "reason": "role exceeds V2 limit"})
        theme = str(user.get("theme") or "")
        if len(theme) > 12:
            exceptions.append({"user_id": user_id, "reason": "theme exceeds V2 limit"})
        gender = str(user.get("gender") or "")
        if gender and gender not in {"M", "F"}:
            exceptions.append({"user_id": user_id, "reason": "gender is outside supported values"})
        birth_date = str(user.get("birth_date") or "").strip()
        if birth_date:
            from datetime import date
            try:
                date.fromisoformat(birth_date)
            except ValueError:
                exceptions.append({"user_id": user_id, "reason": "birth_date is not a valid ISO date"})
        for flag in ("show_budget", "show_shopping", "show_tasks", "show_auto",
                     "show_english", "show_chat", "show_health", "show_recipes",
                     "show_bdays", "show_storage", "push_enabled", "show_statuses"):
            if flag in user and _truth(user.get(flag)) is None:
                exceptions.append({"user_id": user_id, "reason": f"{flag} flag is malformed"})
        salary_day = user.get("salary_day")
        if salary_day is not None:
            try:
                day = int(salary_day)
            except (TypeError, ValueError):
                day = 0
            if not 1 <= day <= 31:
                exceptions.append({"user_id": user_id, "reason": "salary_day is outside 1..31"})

    duplicate_username_groups = 0
    for ids in normalized_usernames.values():
        if len(ids) > 1:
            duplicate_username_groups += 1
            exceptions.append({
                "user_ids": sorted(ids, key=str),
                "reason": "duplicate username after case normalization",
            })

    family_summaries = []
    for family in sorted(families, key=lambda row: str(row.get("id"))):
        family_id = family.get("id")
        family_blockers = sorted(set(blockers_by_family[family_id]))
        family_warnings = sorted(set(warnings_by_family[family_id]))
        if member_counts[family_id] == 0:
            family_warnings.append("family has no members")
        if admin_counts[family_id] == 0:
            family_blockers.append("family has no administrator")
        elif admin_counts[family_id] > 1:
            family_warnings.append("family has multiple administrators")
        family_summaries.append({
            "family_id": family_id,
            "member_count": member_counts[family_id],
            "administrator_count": admin_counts[family_id],
            "status": "blocked" if family_blockers else (
                "ready_with_warnings" if family_warnings else "ready"
            ),
            "blockers": sorted(set(family_blockers)),
            "warnings": sorted(set(family_warnings)),
        })

    if exceptions:
        global_blockers.append(f"{len(exceptions)} user identity exception(s) require review")
    if duplicate_username_groups:
        global_blockers.append(f"{duplicate_username_groups} duplicate normalized username group(s)")
    if missing_optional:
        global_warnings.append("optional profile columns are absent; V2 defaults must be reviewed")
    if unsupported_hashes:
        global_blockers.append("one or more password hashes cannot be verified by V2")
    blocked_families = sum(item["status"] == "blocked" for item in family_summaries)
    if blocked_families:
        global_blockers.append(f"{blocked_families} family record(s) are blocked")

    return {
        "report_version": 1,
        "mode": "read_only_identity_migration_dry_run",
        "status": "blocked" if global_blockers else (
            "ready_with_warnings" if global_warnings or any(x["status"] != "ready" for x in family_summaries)
            else "ready"
        ),
        "source_counts": table_counts,
        "user_count": len(users),
        "family_count": len(families),
        "familyless_user_count": familyless_users,
        "duplicate_normalized_username_groups": duplicate_username_groups,
        "unsupported_password_hash_schemes": dict(sorted(unsupported_hashes.items())),
        "missing_tables": [],
        "missing_required_columns": {},
        "missing_optional_columns": missing_optional,
        "family_summaries": family_summaries,
        "user_exceptions": sorted(exceptions, key=lambda item: (
            str(item.get("user_id", "")), str(item.get("reason", ""))
        )),
        "global_blockers": sorted(set(global_blockers)),
        "global_warnings": sorted(set(global_warnings)),
        "migration_performed": False,
        "database_mutated": False,
        "sensitive_values_exported": False,
        "limitations": [
            "This is an identity/family readiness audit, not a data importer.",
            "Only legacy bcrypt and PBKDF2-SHA256 password hashes are recognized as compatible with V2.",
            "A clean report does not verify all domain records, permissions, or production rollback.",
        ],
    }


def open_read_only(database_path: Path) -> sqlite3.Connection:
    resolved = database_path.expanduser().resolve()
    if not resolved.is_file():
        raise FileNotFoundError(f"database file does not exist: {resolved}")
    uri = "file:" + quote(resolved.as_posix(), safe="/:") + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    connection.execute("PRAGMA query_only = ON")
    return connection


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("--json", dest="json_path", type=Path)
    args = parser.parse_args()
    connection = open_read_only(args.database)
    try:
        report = build_report(connection)
    finally:
        connection.close()
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.json_path:
        args.json_path.parent.mkdir(parents=True, exist_ok=True)
        args.json_path.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)
    return 2 if report["status"] == "blocked" else 0


if __name__ == "__main__":
    raise SystemExit(main())
