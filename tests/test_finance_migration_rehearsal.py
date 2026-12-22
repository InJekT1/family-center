import unittest

from sqlalchemy import create_engine, text

from scripts.finance_migration_dry_run import build_report
from scripts.finance_migration_rehearsal import persist_rehearsal_provenance_mappings

def fixture():
    return {
        "families": [{"id": 1, "name": "Staging test family"}],
        "users": [{"id": 10, "family_id": 1}],
        "categories": [{"id": 2, "family_id": 1, "t_type": "expense", "name": "Food"}],
        "transactions": [{
            "id": 3, "family_id": 1, "user_id": 10, "type": "expense",
            "category": "Food", "amount": 12.5, "comment": "",
            "is_personal": False, "is_salary_contribution": False,
            "is_archived": False, "created_at": "2026-01-10 12:00:00",
        }],
        "piggy_banks": [{
            "id": 4, "family_id": 1, "owner_id": 10, "name": "Reserve",
            "current_amount": 40.0, "target_amount": 100.0, "is_shared": True,
            "sub_tag": None, "is_main": False, "months_to_goal": 1,
            "allocation_percent": 0, "is_manual_percent": False, "allowed_users": "",
        }],
        "mandatory_payments": [{
            "id": 5, "family_id": 1, "owner_id": 10, "title": "Rent",
            "default_amount": 1000.0, "due_day": 10, "remember_amount": False,
            "is_shared": True, "is_paid_this_month": False,
        }],
    }


def create_staging_engine():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE migration_rehearsal_guard "
            "(id INTEGER PRIMARY KEY, environment TEXT NOT NULL)"
        ))
        connection.execute(text(
            "INSERT INTO migration_rehearsal_guard (id, environment) VALUES (1, 'staging')"
        ))
        connection.execute(text("""
            CREATE TABLE legacy_record_maps_v2 (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_system VARCHAR(80) NOT NULL,
                source_table VARCHAR(80) NOT NULL,
                source_id VARCHAR(128) NOT NULL,
                family_id INTEGER NOT NULL,
                destination_table VARCHAR(100) NOT NULL,
                destination_id INTEGER NOT NULL,
                source_fingerprint VARCHAR(64) NOT NULL,
                mapped_at DATETIME NOT NULL,
                UNIQUE (source_system, source_table, source_id),
                UNIQUE (destination_table, destination_id)
            )
        """))
    return engine


def make_candidates(manifest):
    destination_by_source = {
        "categories": "finance_categories_v2",
        "transactions": "finance_transactions_v2",
        "piggy_banks": "finance_accounts_v2",
        "mandatory_payments": "finance_mandatory_payments_v2",
    }
    return [{
        "source_system": item["source_system"],
        "source_table": item["source_table"],
        "source_id": item["source_id"],
        "family_id": item["family_id"],
        "destination_table": destination_by_source[item["source_table"]],
        "destination_id": index + 100,
        "source_fingerprint": item["source_fingerprint"],
    } for index, item in enumerate(manifest)]


class FinanceMigrationRehearsalTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_staging_engine()
        self.manifest = build_report(fixture())["families"][0]["source_identity_manifest"]

    def tearDown(self):
        self.engine.dispose()

    def test_complete_batch_is_committed_to_explicit_staging_database(self):
        result = persist_rehearsal_provenance_mappings(
            self.engine, self.manifest, make_candidates(self.manifest)
        )
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["inserted_count"], len(self.manifest))
        self.assertTrue(result["staging_database_mutated"])
        self.assertFalse(result["production_database_mutated"])
        with self.engine.connect() as connection:
            count = connection.execute(text(
                "SELECT COUNT(*) FROM legacy_record_maps_v2"
            )).scalar_one()
        self.assertEqual(count, len(self.manifest))


    def test_second_run_is_idempotent_and_skips_exact_existing_mappings(self):
        candidates = make_candidates(self.manifest)
        first = persist_rehearsal_provenance_mappings(self.engine, self.manifest, candidates)
        second = persist_rehearsal_provenance_mappings(self.engine, self.manifest, candidates)
        self.assertEqual(first["inserted_count"], len(self.manifest))
        self.assertEqual(second["inserted_count"], 0)
        self.assertEqual(second["skipped_existing_count"], len(self.manifest))
        self.assertFalse(second["staging_database_mutated"])
        with self.engine.connect() as connection:
            count = connection.execute(text("SELECT COUNT(*) FROM legacy_record_maps_v2")).scalar_one()
        self.assertEqual(count, len(self.manifest))

    def test_changed_candidate_cannot_overwrite_existing_mapping(self):
        candidates = make_candidates(self.manifest)
        persist_rehearsal_provenance_mappings(self.engine, self.manifest, candidates)
        conflicting = [dict(row) for row in candidates]
        conflicting[0]["destination_id"] += 500
        with self.assertRaisesRegex(ValueError, "conflicts with an existing"):
            persist_rehearsal_provenance_mappings(self.engine, self.manifest, conflicting)
        with self.engine.connect() as connection:
            count = connection.execute(text("SELECT COUNT(*) FROM legacy_record_maps_v2")).scalar_one()
        self.assertEqual(count, len(self.manifest))

    def test_incomplete_candidate_batch_writes_nothing(self):
        candidates = make_candidates(self.manifest)[:-1]
        with self.assertRaisesRegex(ValueError, "preflight failed"):
            persist_rehearsal_provenance_mappings(self.engine, self.manifest, candidates)
        with self.engine.connect() as connection:
            count = connection.execute(text(
                "SELECT COUNT(*) FROM legacy_record_maps_v2"
            )).scalar_one()
        self.assertEqual(count, 0)

    def test_insert_failure_rolls_back_prior_rows_in_same_batch(self):
        candidates = make_candidates(self.manifest)
        failed_id = candidates[1]["destination_id"]
        with self.engine.begin() as connection:
            connection.execute(text(f"""
                CREATE TRIGGER fail_second_insert
                BEFORE INSERT ON legacy_record_maps_v2
                WHEN NEW.destination_id = {failed_id}
                BEGIN SELECT RAISE(ABORT, 'simulated staging insert failure'); END
            """))
        with self.assertRaises(Exception):
            persist_rehearsal_provenance_mappings(
                self.engine, self.manifest, candidates
            )
        with self.engine.connect() as connection:
            count = connection.execute(text(
                "SELECT COUNT(*) FROM legacy_record_maps_v2"
            )).scalar_one()
        self.assertEqual(count, 0)

    def test_database_without_staging_guard_is_rejected(self):
        engine = create_engine("sqlite://")
        try:
            with engine.begin() as connection:
                connection.execute(text("""
                    CREATE TABLE legacy_record_maps_v2 (
                        id INTEGER PRIMARY KEY, source_system TEXT, source_table TEXT,
                        source_id TEXT, family_id INTEGER, destination_table TEXT,
                        destination_id INTEGER, source_fingerprint TEXT, mapped_at DATETIME
                    )
                """))
            with self.assertRaisesRegex(RuntimeError, "staging guard/schema missing"):
                persist_rehearsal_provenance_mappings(
                    engine, self.manifest, make_candidates(self.manifest)
                )
        finally:
            engine.dispose()

    def test_database_marked_as_production_is_rejected(self):
        with self.engine.begin() as connection:
            connection.execute(text(
                "UPDATE migration_rehearsal_guard SET environment = 'production'"
            ))
        with self.assertRaisesRegex(RuntimeError, "not explicitly marked"):
            persist_rehearsal_provenance_mappings(
                self.engine, self.manifest, make_candidates(self.manifest)
            )


if __name__ == "__main__":
    unittest.main()
