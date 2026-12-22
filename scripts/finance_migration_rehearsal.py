"""Staging-only transactional rehearsal for legacy finance provenance rows.

This is deliberately not a production migration command. It accepts only a
SQLite database carrying an explicit migration_rehearsal_guard row whose
environment is exactly "staging".
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import MetaData, Table, inspect, select
from sqlalchemy.engine import Engine

from scripts.finance_migration_dry_run import reconcile_provenance_manifest

REQUIRED_MAPPING_COLUMNS = {
    "source_system", "source_table", "source_id", "family_id",
    "destination_table", "destination_id", "source_fingerprint", "mapped_at",
}


def persist_rehearsal_provenance_mappings(
    engine: Engine,
    expected_manifest: list[dict[str, Any]],
    candidate_mappings: list[dict[str, Any]],
) -> dict[str, Any]:
    """Insert candidate provenance rows atomically into a guarded staging DB.

    Existing and candidate rows must form a complete, conflict-free mapping
    before any insert occurs. A post-insert reconciliation is performed inside
    the same transaction. Any failure rolls the entire batch back.
    """
    if engine.dialect.name != "sqlite":
        raise RuntimeError("rehearsal writes are restricted to SQLite staging databases")

    inspector = inspect(engine)
    required_tables = {"migration_rehearsal_guard", "legacy_record_maps_v2"}
    missing_tables = required_tables - set(inspector.get_table_names())
    if missing_tables:
        raise RuntimeError(
            "staging guard/schema missing: " + ", ".join(sorted(missing_tables))
        )
    mapping_columns = {
        column["name"] for column in inspector.get_columns("legacy_record_maps_v2")
    }
    missing_columns = REQUIRED_MAPPING_COLUMNS - mapping_columns
    if missing_columns:
        raise RuntimeError(
            "provenance schema missing columns: " + ", ".join(sorted(missing_columns))
        )

    destination_tables = {
        "categories": "finance_categories_v2",
        "transactions": "finance_transactions_v2",
        "piggy_banks": "finance_accounts_v2",
        "mandatory_payments": "finance_mandatory_payments_v2",
    }
    available_tables = set(inspector.get_table_names())
    metadata = MetaData()
    guard = Table("migration_rehearsal_guard", metadata, autoload_with=engine)
    mapping_table = Table("legacy_record_maps_v2", metadata, autoload_with=engine)
    reflected_destinations = {}
    for table_name in set(destination_tables.values()):
        if table_name not in available_tables:
            continue
        columns = {column["name"] for column in inspector.get_columns(table_name)}
        if not {"id", "family_id"}.issubset(columns):
            raise RuntimeError(
                f"destination table {table_name} lacks id/family_id verification columns"
            )
        reflected_destinations[table_name] = Table(
            table_name, metadata, autoload_with=engine
        )

    with engine.begin() as connection:
        guard_rows = connection.execute(select(guard)).mappings().all()
        if len(guard_rows) != 1 or guard_rows[0].get("environment") != "staging":
            raise RuntimeError("database is not explicitly marked as a staging rehearsal target")

        existing = [
            dict(row)
            for row in connection.execute(select(mapping_table)).mappings().all()
        ]
        existing_check = reconcile_provenance_manifest(expected_manifest, existing)
        if existing_check["status"] == "blocked":
            raise ValueError("existing staging provenance is blocked")

        existing_by_key = {
            (row["source_system"], row["source_table"], row["source_id"]): row
            for row in existing
        }
        candidate_rows = []
        skipped_existing = 0
        verified_destination_field_count = 0
        seen_candidates = set()
        for item in candidate_mappings:
            row = dict(item)
            key = (row.get("source_system"), row.get("source_table"), row.get("source_id"))
            expected_destination = destination_tables.get(row.get("source_table"))
            if expected_destination is None or row.get("destination_table") != expected_destination:
                raise ValueError("candidate destination table does not match source table kind")
            if key in seen_candidates:
                raise ValueError("candidate batch contains duplicate source keys")
            seen_candidates.add(key)
            current = existing_by_key.get(key)
            if current is not None:
                comparable = (
                    "family_id", "destination_table", "destination_id",
                    "source_fingerprint",
                )
                if any(current.get(field) != row.get(field) for field in comparable):
                    raise ValueError("candidate conflicts with an existing provenance mapping")
            destination = reflected_destinations.get(expected_destination)
            if destination is None:
                raise ValueError(f"destination table {expected_destination} is missing from staging DB")
            expected_values = row.pop("expected_destination_values", None)
            if expected_values is not None and not isinstance(expected_values, dict):
                raise ValueError("expected destination values must be an object")
            if expected_values is not None and not expected_values:
                raise ValueError("expected destination values must include at least one field")
            destination_row = connection.execute(
                select(destination).where(destination.c.id == row.get("destination_id"))
            ).mappings().one_or_none()
            if destination_row is None:
                raise ValueError("candidate destination record does not exist in staging DB")
            if destination_row["family_id"] != row.get("family_id"):
                raise ValueError("candidate destination record belongs to a different family")
            if expected_values is not None:
                if any(not isinstance(field, str) for field in expected_values):
                    raise ValueError("projection field names must be strings")
                unknown_fields = set(expected_values) - set(destination.c.keys())
                if unknown_fields:
                    raise ValueError("projection contains fields absent from destination schema: " + ", ".join(sorted(unknown_fields)))
                if {"id", "family_id"}.intersection(expected_values):
                    raise ValueError("projection cannot override destination identity fields")
                mismatches = [field for field, expected in expected_values.items() if destination_row.get(field) != expected]
                if mismatches:
                    raise ValueError("destination projection mismatch: " + ", ".join(sorted(mismatches)))
                verified_destination_field_count += len(expected_values)
            if current is not None:
                skipped_existing += 1
                continue
            row.setdefault("mapped_at", datetime.utcnow())
            candidate_rows.append(row)

        preflight = reconcile_provenance_manifest(
            expected_manifest, existing + candidate_rows
        )
        if preflight["status"] != "complete":
            raise ValueError(
                "staging provenance preflight failed: " + preflight["status"]
            )

        for row in candidate_rows:
            connection.execute(mapping_table.insert().values(**row))

        after_insert = [
            dict(row)
            for row in connection.execute(select(mapping_table)).mappings().all()
        ]
        verification = reconcile_provenance_manifest(expected_manifest, after_insert)
        if verification["status"] != "complete":
            raise RuntimeError(
                "staging provenance verification failed: " + verification["status"]
            )

    return {
        "status": "complete",
        "expected_count": len(expected_manifest),
        "inserted_count": len(candidate_rows),
        "skipped_existing_count": skipped_existing,
        "mapped_count": verification["mapped_count"],
        "verified_destination_field_count": verified_destination_field_count,
        "staging_database_mutated": bool(candidate_rows),
        "production_database_mutated": False,
        "transaction_committed": True,
    }
