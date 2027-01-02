"""Transactional, SQLite-only finance materialization for guarded staging databases.

The legacy source is never opened here. Feed this function the read-only dry-run
report and a separately prepared V2 staging database.
"""
from __future__ import annotations

from datetime import datetime
import math
from typing import Any

from sqlalchemy import MetaData, Table, inspect, select
from sqlalchemy.engine import Engine

from scripts.finance_migration_dry_run import reconcile_provenance_manifest


DESTINATION_TABLES = {
    "categories": "finance_categories_v2",
    "transactions": "finance_transactions_v2",
    "piggy_banks": "finance_accounts_v2",
    "mandatory_payments": "finance_mandatory_payments_v2",
    "period_close_snapshots": "finance_legacy_period_snapshots_v2",
}
REQUIRED_TABLES = {
    "migration_rehearsal_guard", "legacy_record_maps_v2",
    "finance_categories_v2", "finance_periods_v2", "finance_transactions_v2",
    "finance_accounts_v2", "finance_account_entries_v2",
    "finance_mandatory_payments_v2", "finance_income_schedules_v2", "families", "users",
    "finance_legacy_period_snapshots_v2",
}


def materialize_finance_report(engine: Engine, report: dict[str, Any]) -> dict[str, Any]:
    """Materialize representable projections atomically into an explicitly guarded SQLite DB.

    Inactive legacy undo snapshots are retained verbatim in a dedicated archive table.
    Active snapshots block materialization until a V2 restore workflow exists.
    """
    if engine.dialect.name != "sqlite":
        raise RuntimeError("finance materialization is restricted to SQLite staging databases")
    if report.get("mode") != "read_only_dry_run" or report.get("migration_performed") is not False:
        raise ValueError("input must be an unmodified read-only finance dry-run report")
    if report.get("global_exceptions"):
        raise ValueError("dry-run contains global source exceptions")
    families = report.get("families")
    if not isinstance(families, list) or not families:
        raise ValueError("dry-run report contains no families")
    blocked = [item.get("family_id") for item in families if item.get("status") == "blocked"]
    if blocked:
        raise ValueError("blocked source families cannot be materialized: " + ", ".join(map(str, blocked)))

    inspector = inspect(engine)
    available = set(inspector.get_table_names())
    missing = REQUIRED_TABLES - available
    if missing:
        raise RuntimeError("staging V2 schema is incomplete: " + ", ".join(sorted(missing)))
    metadata = MetaData()
    tables = {
        name: Table(name, metadata, autoload_with=engine)
        for name in REQUIRED_TABLES
    }
    guard_rows = None
    with engine.begin() as connection:
        guard_rows = connection.execute(select(tables["migration_rehearsal_guard"])).mappings().all()
        if len(guard_rows) != 1 or guard_rows[0].get("environment") != "staging":
            raise RuntimeError("database is not explicitly marked as a staging rehearsal target")

        mapping_table = tables["legacy_record_maps_v2"]
        existing = [dict(row) for row in connection.execute(select(mapping_table)).mappings().all()]
        manifest = [
            row for family in families
            for row in family.get("source_identity_manifest", [])
            if row.get("source_table") in DESTINATION_TABLES
        ]
        if len(manifest) != sum(
            family.get("source_counts", {}).get(table, 0)
            for family in families for table in DESTINATION_TABLES
        ):
            raise ValueError("source identity manifest is incomplete for materializable finance rows")
        existing_check = reconcile_provenance_manifest(manifest, existing)
        if existing_check["status"] == "blocked":
            raise ValueError("existing staging provenance is blocked")

        existing_by_key = {
            (row["source_system"], row["source_table"], row["source_id"]): row
            for row in existing
        }
        manifest_by_key = {
            (row["source_system"], row["source_table"], row["source_id"]): row
            for row in manifest
        }
        counts = {name: 0 for name in DESTINATION_TABLES}
        income_schedule_count = 0
        period_count = 0
        opening_entry_count = 0
        skipped_count = 0
        new_mappings = []

        def family_user_exists(table_name: str, user_id: int | None, family_id: int, nullable: bool = False) -> bool:
            if user_id is None and nullable:
                return True
            if user_id is None:
                return False
            row = connection.execute(
                select(tables[table_name].c.id).where(
                    tables[table_name].c.id == user_id,
                    tables[table_name].c.family_id == family_id,
                )
            ).first()
            return row is not None

        def create_or_reuse_period(family_id: int, start: str, end: str) -> int:
            nonlocal period_count
            period_table = tables["finance_periods_v2"]
            from datetime import date
            start_date, end_date = date.fromisoformat(start), date.fromisoformat(end)
            current = connection.execute(
                select(period_table.c.id).where(
                    period_table.c.family_id == family_id,
                    period_table.c.start_date == start_date,
                    period_table.c.end_date == end_date,
                )
            ).scalar_one_or_none()
            if current is not None:
                return current
            period_id = connection.execute(
                period_table.insert().values(
                    family_id=family_id, start_date=start_date,
                    end_date=end_date, status="open",
                ).returning(period_table.c.id)
            ).scalar_one()
            period_count += 1
            return period_id

        def add_mapping(source: dict[str, Any], destination_table: str, destination_id: int) -> None:
            row = {
                "source_system": source["source_system"],
                "source_table": source["source_table"],
                "source_id": source["source_id"],
                "family_id": source["family_id"],
                "destination_table": destination_table,
                "destination_id": destination_id,
                "source_fingerprint": source["source_fingerprint"],
                "mapped_at": datetime.utcnow(),
            }
            new_mappings.append(row)

        def verify_existing_projection(
            key: tuple[str, str, str], expected_table: str,
            expected_values: dict[str, Any],
        ) -> None:
            """A matching source fingerprint is not enough: verify destination content too."""
            mapping = existing_by_key.get(key)
            if mapping is None:
                return
            if mapping["destination_table"] != expected_table:
                raise RuntimeError(f"existing provenance for {key[1]}#{key[2]} targets the wrong table")
            destination = tables[expected_table]
            actual = connection.execute(
                select(destination).where(destination.c.id == mapping["destination_id"])
            ).mappings().one_or_none()
            if actual is None:
                raise RuntimeError(f"provenance destination is missing for {key[1]}#{key[2]}")
            if actual["family_id"] != mapping["family_id"]:
                raise RuntimeError(f"provenance destination family mismatch for {key[1]}#{key[2]}")
            for field, expected in expected_values.items():
                observed = actual[field]
                if isinstance(expected, float):
                    equal = observed is not None and math.isclose(
                        float(observed), expected, rel_tol=1e-9, abs_tol=1e-6
                    )
                elif isinstance(expected, datetime) and observed is not None:
                    equal = observed == expected
                else:
                    equal = observed == expected
                if not equal:
                    raise RuntimeError(
                        f"staging destination content mismatch for {key[1]}#{key[2]} field {field}"
                    )

        for family in families:
            family_id = family["family_id"]
            if connection.execute(
                select(tables["families"].c.id).where(tables["families"].c.id == family_id)
            ).first() is None:
                raise ValueError(f"staging family {family_id} does not exist")

            # Carry legacy salary dates forward; otherwise V2 would silently
            # fall back to day 9 and future periods could diverge from migrated ones.
            schedule_table = tables["finance_income_schedules_v2"]
            for schedule in family.get("projected_v2_income_schedules", []):
                if not family_user_exists("users", schedule["user_id"], family_id):
                    raise ValueError(f"income schedule user {schedule['user_id']} is not in family {family_id}")
                existing_schedule = connection.execute(
                    select(schedule_table).where(
                        schedule_table.c.family_id == family_id,
                        schedule_table.c.user_id == schedule["user_id"],
                        schedule_table.c.day_of_month == schedule["day_of_month"],
                    )
                ).mappings().one_or_none()
                if existing_schedule is not None:
                    if existing_schedule["title"] != schedule["title"]:
                        raise ValueError("existing staging income schedule conflicts with legacy projection")
                    continue
                connection.execute(schedule_table.insert().values(
                    family_id=family_id, user_id=schedule["user_id"],
                    day_of_month=schedule["day_of_month"], title=schedule["title"],
                ))
                income_schedule_count += 1

            for projection in family.get("projected_v2_categories", []):
                key = ("legacy_family_center", "categories", str(projection["source_id"]))
                prior = existing_by_key.get(key)
                if prior:
                    verify_existing_projection(key, "finance_categories_v2", {
                        "family_id": family_id, "entry_type": projection["entry_type"],
                        "name": projection["name"], "is_active": projection["is_active"],
                    })
                    skipped_count += 1
                    continue
                table = tables["finance_categories_v2"]
                destination_id = connection.execute(table.insert().values(
                    family_id=family_id, entry_type=projection["entry_type"],
                    name=projection["name"], is_active=projection["is_active"],
                ).returning(table.c.id)).scalar_one()
                add_mapping(manifest_by_key[key], table.name, destination_id)
                counts["categories"] += 1

            for projection in family.get("projected_v2_transactions", []):
                key = ("legacy_family_center", "transactions", str(projection["source_id"]))
                if existing_by_key.get(key):
                    expected_occurred_at = datetime.fromisoformat(
                        projection.get("occurred_at_datetime") or projection["occurred_at"]
                    )
                    verify_existing_projection(key, "finance_transactions_v2", {
                        "family_id": family_id, "user_id": projection["user_id"],
                        "entry_type": projection["entry_type"], "category": projection["category"],
                        "amount": float(projection["amount"]), "comment": projection["comment"],
                        "is_personal": projection["is_personal"],
                        "is_shared": not projection["is_personal"],
                        "is_salary_contribution": projection["is_salary_contribution"],
                        "author_name": projection["author_name"],
                        "is_archived": projection["is_archived"],
                        "occurred_at": expected_occurred_at,
                    })
                    existing_tx = connection.execute(
                        select(tables["finance_transactions_v2"].c.period_id).where(
                            tables["finance_transactions_v2"].c.id == existing_by_key[key]["destination_id"]
                        )
                    ).scalar_one()
                    period = tables["finance_periods_v2"]
                    period_row = connection.execute(
                        select(period.c.start_date, period.c.end_date, period.c.family_id)
                        .where(period.c.id == existing_tx)
                    ).mappings().one_or_none()
                    if period_row is None or (
                        period_row["family_id"] != family_id
                        or period_row["start_date"].isoformat() != projection["period_start_date"]
                        or period_row["end_date"].isoformat() != projection["period_end_date"]
                    ):
                        raise RuntimeError(
                            f"staging destination period mismatch for transactions#{projection['source_id']}"
                        )
                    skipped_count += 1
                    continue
                if not family_user_exists("users", projection["user_id"], family_id):
                    raise ValueError(f"transaction {projection['source_id']} has no staging user in its family")
                period_id = create_or_reuse_period(
                    family_id, projection["period_start_date"], projection["period_end_date"]
                )
                table = tables["finance_transactions_v2"]
                occurred_at = datetime.fromisoformat(
                    projection.get("occurred_at_datetime") or projection["occurred_at"]
                )
                destination_id = connection.execute(table.insert().values(
                    family_id=family_id, period_id=period_id, user_id=projection["user_id"],
                    entry_type=projection["entry_type"], category=projection["category"],
                    amount=projection["amount"], comment=projection["comment"],
                    is_personal=projection["is_personal"],
                    is_shared=not projection["is_personal"],
                    is_salary_contribution=projection["is_salary_contribution"],
                    author_name=projection["author_name"],
                    is_archived=projection["is_archived"],
                    occurred_at=occurred_at,
                ).returning(table.c.id)).scalar_one()
                add_mapping(manifest_by_key[key], table.name, destination_id)
                counts["transactions"] += 1

            for bank in family.get("piggy_banks", []):
                projection = bank["projected_v2_account"]
                key = ("legacy_family_center", "piggy_banks", str(bank["source_id"]))
                if existing_by_key.get(key):
                    verify_existing_projection(key, "finance_accounts_v2", {
                        "family_id": family_id, "owner_id": projection["owner_id"],
                        "name": projection["name"], "balance": float(projection["opening_balance"]),
                        "target_amount": float(projection["target_amount"]),
                        "is_shared": projection["is_shared"], "is_active": True,
                        "sub_tag": projection["sub_tag"], "is_main": projection["is_main"],
                        "months_to_goal": projection["months_to_goal"],
                        "allocation_percent": float(projection["allocation_percent"]),
                        "is_manual_percent": projection["is_manual_percent"],
                        "allowed_users": projection["allowed_users"],
                    })
                    opening = projection["opening_entry"]
                    if opening:
                        ledger_table = tables["finance_account_entries_v2"]
                        matching_openings = connection.execute(
                            select(ledger_table).where(
                                ledger_table.c.family_id == family_id,
                                ledger_table.c.account_id == existing_by_key[key]["destination_id"],
                                ledger_table.c.user_id == projection["owner_id"],
                                ledger_table.c.action == opening["action"],
                                ledger_table.c.comment == "Начальный остаток при переносе из legacy",
                            )
                        ).mappings().all()
                        exact_openings = [
                            entry for entry in matching_openings
                            if math.isclose(
                                float(entry["amount"]), float(opening["amount"]),
                                rel_tol=1e-9, abs_tol=1e-6,
                            ) and math.isclose(
                                float(entry["balance_after"]), float(opening["balance_after"]),
                                rel_tol=1e-9, abs_tol=1e-6,
                            )
                        ]
                        if len(exact_openings) != 1:
                            raise RuntimeError(
                                f"staging opening ledger entry missing or duplicated for piggy_banks#{bank['source_id']}"
                            )
                    skipped_count += 1
                    continue
                owner_id = projection["owner_id"]
                if not family_user_exists("users", owner_id, family_id):
                    raise ValueError(f"piggy bank {bank['source_id']} has no staging owner in its family")
                for token in [part.strip() for part in projection["allowed_users"].split(",") if part.strip()]:
                    if not token.isdigit() or not family_user_exists("users", int(token), family_id):
                        raise ValueError(f"piggy bank {bank['source_id']} allow-list user is missing from staging family")
                table = tables["finance_accounts_v2"]
                destination_id = connection.execute(table.insert().values(
                    family_id=family_id, owner_id=owner_id, name=projection["name"],
                    balance=projection["opening_balance"], target_amount=projection["target_amount"],
                    is_shared=projection["is_shared"], is_active=True,
                    sub_tag=projection["sub_tag"], is_main=projection["is_main"],
                    months_to_goal=projection["months_to_goal"],
                    allocation_percent=projection["allocation_percent"],
                    is_manual_percent=projection["is_manual_percent"],
                    allowed_users=projection["allowed_users"],
                ).returning(table.c.id)).scalar_one()
                opening = projection["opening_entry"]
                if opening:
                    connection.execute(tables["finance_account_entries_v2"].insert().values(
                        family_id=family_id, account_id=destination_id, user_id=owner_id,
                        action=opening["action"], amount=opening["amount"],
                        balance_after=opening["balance_after"],
                        comment="Начальный остаток при переносе из legacy",
                        created_at=datetime.utcnow(),
                    ))
                    opening_entry_count += 1
                add_mapping(manifest_by_key[key], table.name, destination_id)
                counts["piggy_banks"] += 1

            for projection in family.get("projected_v2_mandatory_payments", []):
                key = ("legacy_family_center", "mandatory_payments", str(projection["source_id"]))
                if existing_by_key.get(key):
                    verify_existing_projection(key, "finance_mandatory_payments_v2", {
                        "family_id": family_id, "owner_id": projection["owner_id"],
                        "title": projection["title"], "expected_amount": float(projection["expected_amount"]),
                        "due_day": projection["due_day"], "category": projection["category"],
                        "is_shared": projection["is_shared"], "is_active": True,
                    })
                    skipped_count += 1
                    continue
                owner_id = projection["owner_id"]
                if not family_user_exists("users", owner_id, family_id, nullable=True):
                    raise ValueError(f"mandatory payment {projection['source_id']} owner belongs to another family")
                table = tables["finance_mandatory_payments_v2"]
                destination_id = connection.execute(table.insert().values(
                    family_id=family_id, owner_id=owner_id, title=projection["title"],
                    expected_amount=projection["expected_amount"], due_day=projection["due_day"],
                    category=projection["category"], is_shared=projection["is_shared"],
                    is_active=True,
                ).returning(table.c.id)).scalar_one()
                add_mapping(manifest_by_key[key], table.name, destination_id)
                counts["mandatory_payments"] += 1

            for projection in family.get("projected_v2_legacy_period_snapshots", []):
                key = ("legacy_family_center", "period_close_snapshots", str(projection["source_id"]))
                expected_created_at = datetime.fromisoformat(projection["created_at_datetime"])
                expected_values = {
                    "family_id": family_id,
                    "previous_period_label": projection["previous_period_label"],
                    "next_period_label": projection["next_period_label"],
                    "snapshot_json": projection["snapshot_json"],
                    "is_active": projection["is_active"],
                    "created_at": expected_created_at,
                }
                if existing_by_key.get(key):
                    verify_existing_projection(key, "finance_legacy_period_snapshots_v2", expected_values)
                    skipped_count += 1
                    continue
                table = tables["finance_legacy_period_snapshots_v2"]
                destination_id = connection.execute(table.insert().values(
                    **expected_values,
                ).returning(table.c.id)).scalar_one()
                add_mapping(manifest_by_key[key], table.name, destination_id)
                counts["period_close_snapshots"] += 1

        # Persist provenance in the same transaction as destination rows.
        # Without this insert the report could look complete while every retry
        # would have to rediscover untracked destination records.
        if new_mappings:
            connection.execute(mapping_table.insert(), new_mappings)

        # Reconcile the entire manifest inside the same transaction. A mismatch
        # rolls back periods, finance rows, opening ledger entries and provenance.
        final_rows = existing + new_mappings
        verification = reconcile_provenance_manifest(manifest, final_rows)
        if verification["status"] != "complete":
            raise RuntimeError("materialized staging provenance is not complete: " + verification["status"])
        for mapping in final_rows:
            destination = tables.get(mapping["destination_table"])
            if destination is None:
                raise RuntimeError("provenance points to an unknown destination table")
            actual = connection.execute(
                select(destination.c.family_id).where(destination.c.id == mapping["destination_id"])
            ).scalar_one_or_none()
            if actual != mapping["family_id"]:
                raise RuntimeError("provenance destination is missing or belongs to another family")

        snapshot_count = sum(
            1 for family in families for item in family.get("source_identity_manifest", [])
            if item.get("source_table") == "period_close_snapshots"
        )

    return {
        "status": "complete",
        "inserted_counts": counts,
        "new_period_count": period_count,
        "income_schedules_created": income_schedule_count,
        "opening_ledger_entries": opening_entry_count,
        "inserted_provenance_count": len(new_mappings),
        "skipped_existing_count": skipped_count,
        "mapped_count": verification["mapped_count"],
        "legacy_period_snapshots_preserved_in_source": snapshot_count,
        "staging_database_mutated": bool(new_mappings or period_count or opening_entry_count),
        "production_database_mutated": False,
        "transaction_committed": True,
    }
