"""One-command, isolated finance migration rehearsal on a SQLite snapshot.

The original database is opened read-only and copied with SQLite's backup API.
All migration writes target a newly created V2 staging database inside a new
work directory. No production URL is accepted.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, insert, text

from app.v2.modules.family.models import Family
from app.v2.modules.identity.models import User
from scripts.finance_migration_audit import audit_materialized_finance
from scripts.finance_migration_dry_run import (
    _records,
    build_read_only_engine,
    extract,
    has_blockers,
    human_summary,
)
from scripts.finance_migration_materializer import materialize_finance_report


def create_sqlite_snapshot(source_path: Path, snapshot_path: Path) -> None:
    """Create a consistent SQLite snapshot without opening the source writable."""
    source = source_path.expanduser().resolve()
    snapshot = snapshot_path.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"source database does not exist: {source}")
    if source == snapshot or snapshot.exists():
        raise FileExistsError(f"snapshot destination already exists: {snapshot}")
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    source_uri = source.as_uri() + "?mode=ro"
    source_connection = sqlite3.connect(source_uri, uri=True, timeout=30)
    destination_connection = sqlite3.connect(snapshot, timeout=30)
    try:
        source_connection.backup(destination_connection)
        result = destination_connection.execute("PRAGMA integrity_check").fetchone()
        if not result or result[0] != "ok":
            raise RuntimeError(f"SQLite snapshot integrity check failed: {result}")
        destination_connection.commit()
    except Exception:
        destination_connection.close()
        snapshot.unlink(missing_ok=True)
        raise
    finally:
        source_connection.close()
        try:
            destination_connection.close()
        except sqlite3.Error:
            pass
    try:
        snapshot.chmod(0o600)
    except OSError:
        pass


def _write_private_json(path: Path, payload: dict[str, Any]) -> None:
    encoded = json.dumps(
        payload, ensure_ascii=False, indent=2, sort_keys=True,
        default=lambda value: value.isoformat() if hasattr(value, "isoformat") else str(value),
    ) + "\n"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(encoded)


def _prepare_v2_staging_database(
    database_path: Path,
    report: dict[str, Any],
    source_families: list[dict[str, Any]],
    source_users: list[dict[str, Any]],
    project_root: Path,
) -> None:
    """Create the V2 schema and sanitized identity rows for finance FKs."""
    if database_path.exists():
        raise FileExistsError(f"staging database already exists: {database_path}")
    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    try:
        Family.__table__.create(engine)
        User.__table__.create(engine)
    finally:
        engine.dispose()

    previous_url = os.environ.get("FC_DATABASE_URL")
    os.environ["FC_DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
    try:
        config = Config(str(project_root / "alembic.ini"))
        config.set_main_option("script_location", str(project_root / "migrations"))
        config.set_main_option("prepend_sys_path", str(project_root))
        command.upgrade(config, "head")
    finally:
        if previous_url is None:
            os.environ.pop("FC_DATABASE_URL", None)
        else:
            os.environ["FC_DATABASE_URL"] = previous_url

    engine = create_engine(f"sqlite:///{database_path.as_posix()}")
    try:
        family_reports = {item["family_id"]: item for item in report["families"]}
        family_ids = set(family_reports)
        with engine.begin() as connection:
            connection.execute(text(
                "CREATE TABLE migration_rehearsal_guard "
                "(id INTEGER PRIMARY KEY, environment VARCHAR(20) NOT NULL)"
            ))
            connection.execute(text(
                "INSERT INTO migration_rehearsal_guard (id, environment) "
                "VALUES (1, 'staging')"
            ))
            for family in source_families:
                family_id = family["id"]
                projection = family_reports[family_id]
                connection.execute(insert(Family.__table__).values(
                    id=family_id,
                    name=f"Staging family {family_id}",
                    invite_code=f"migration-staging-{family_id}",
                    current_period="",
                    budget_close_day=projection["projected_close_day"],
                    food_fund_budget=0.0,
                    food_fund_spent=0.0,
                    household_fund_budget=0.0,
                    household_fund_spent=0.0,
                ))
            for user in source_users:
                user_id = user["id"]
                family_id = user.get("family_id")
                if family_id not in family_ids:
                    family_id = None
                connection.execute(insert(User.__table__).values(
                    id=user_id,
                    username=f"migration-staging-user-{user_id}",
                    display_name=f"Staging user {user_id}",
                    hashed_password="!staging-only-disabled!",
                    family_id=family_id,
                    is_admin=False,
                    role="close_circle",
                    birth_date="",
                    gender="M",
                    theme="dark",
                    show_budget=True,
                    show_shopping=True,
                    show_tasks=True,
                    show_auto=True,
                    show_english=True,
                    show_chat=True,
                    show_health=True,
                    show_recipes=True,
                    show_bdays=True,
                    show_storage=True,
                    push_enabled=False,
                    show_statuses=True,
                    salary_day=user.get("salary_day"),
                ))
    finally:
        engine.dispose()
    try:
        database_path.chmod(0o600)
    except OSError:
        pass


def run_rehearsal(
    source_database: Path,
    work_directory: Path,
    *,
    confirm_staging_write: bool,
    project_root: Path | None = None,
) -> dict[str, Any]:
    """Run snapshot → dry-run → fresh V2 schema → materialize → read-only audit."""
    if not confirm_staging_write:
        raise PermissionError("pass --confirm-staging-write to authorize writes to the new staging directory")
    source = source_database.expanduser().resolve()
    work = work_directory.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"source database does not exist: {source}")
    if work.exists():
        raise FileExistsError(f"work directory must be new and empty: {work}")
    if work == source or source.is_relative_to(work):
        raise ValueError("work directory cannot contain or replace the source database")
    root = (project_root or Path(__file__).resolve().parents[1]).resolve()
    work.mkdir(parents=True, mode=0o700)
    try:
        work.chmod(0o700)
    except OSError:
        pass

    snapshot_path = work / "legacy-snapshot.sqlite3"
    report_path = work / "finance-dry-run.json"
    staging_path = work / "v2-staging.sqlite3"
    summary_path = work / "rehearsal-summary.json"

    create_sqlite_snapshot(source, snapshot_path)
    source_engine = build_read_only_engine(snapshot_path)
    try:
        report = extract(source_engine)
        families = _records(source_engine, "families")
        users = _records(source_engine, "users")
    finally:
        source_engine.dispose()
    _write_private_json(report_path, report)

    if has_blockers(report) or not report.get("families"):
        summary = {
            "status": "blocked",
            "blocking_reason": "dry-run has blocking source issues or no families",
            "source_database_mutated": False,
            "production_database_mutated": False,
            "staging_database_created": False,
            "dry_run_report": report_path.name,
        }
        _write_private_json(summary_path, summary)
        return summary

    _prepare_v2_staging_database(staging_path, report, families, users, root)
    staging_engine = create_engine(f"sqlite:///{staging_path.as_posix()}")
    try:
        materialization = materialize_finance_report(staging_engine, report)
        audit = audit_materialized_finance(staging_engine, report)
    finally:
        staging_engine.dispose()

    summary = {
        "status": "complete" if audit["status"] == "complete" else "blocked",
        "source_database_mutated": False,
        "production_database_mutated": False,
        "snapshot_integrity_checked": True,
        "staging_database_created": True,
        "staging_database_mutated": materialization["staging_database_mutated"],
        "materialization": materialization,
        "audit": audit,
        "artifacts": {
            "snapshot": snapshot_path.name,
            "dry_run_report": report_path.name,
            "staging_database": staging_path.name,
        },
    }
    _write_private_json(summary_path, summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-db", required=True, help="Existing legacy SQLite database")
    parser.add_argument("--work-dir", required=True, help="New private directory for snapshot and staging artifacts")
    parser.add_argument(
        "--confirm-staging-write", action="store_true",
        help="Required: allow writes only to the new isolated staging directory",
    )
    args = parser.parse_args()
    try:
        result = run_rehearsal(
            Path(args.source_db), Path(args.work_dir),
            confirm_staging_write=args.confirm_staging_write,
        )
    except Exception as exc:
        parser.exit(2, f"Rehearsal stopped safely: {type(exc).__name__}: {exc}\n")
    print(f"Finance migration rehearsal: {result['status'].upper()}")
    print(f"Source database mutated: {result['source_database_mutated']}")
    print(f"Production database mutated: {result['production_database_mutated']}")
    print(f"Summary: {(Path(args.work_dir).expanduser().resolve() / 'rehearsal-summary.json')}")
    return 0 if result["status"] == "complete" else 2


if __name__ == "__main__":
    raise SystemExit(main())
