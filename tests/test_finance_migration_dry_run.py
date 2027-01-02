import unittest
import tempfile
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from scripts.finance_migration_dry_run import (
    build_read_only_engine, build_report, extract, has_blockers, human_summary,
    reconcile_provenance_manifest,
)


def fixture():
    return {
        "families": [{"id": 1, "name": "Sample family"}],
        "users": [{"id": 10, "family_id": 1}],
        "categories": [{"id": 2, "family_id": 1, "t_type": "expense", "name": "Food"}],
        "transactions": [{
            "id": 3, "family_id": 1, "user_id": 10, "type": "expense",
            "category": "Food", "amount": 12.5, "is_personal": False,
            "is_salary_contribution": False, "is_archived": False,
            "created_at": "2026-01-10 12:00:00", "period_label": "2026-01",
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

DESTINATION_BY_SOURCE = {
    "categories": "finance_categories_v2",
    "transactions": "finance_transactions_v2",
    "piggy_banks": "finance_accounts_v2",
    "mandatory_payments": "finance_mandatory_payments_v2",
}

class FinanceMigrationDryRunTests(unittest.TestCase):
    def test_clean_fixture_is_ready_and_never_mutates(self):
        report = build_report(fixture())
        family = report["families"][0]
        self.assertEqual(family["status"], "ready")
        self.assertEqual(family["source_counts"]["transactions"], 1)
        self.assertEqual(family["transaction_totals"]["expense:shared"]["amount_sum"], 12.5)
        self.assertEqual(family["piggy_bank_balance_total"], 40.0)
        self.assertFalse(report["migration_performed"])
        self.assertFalse(report["database_mutated"])

    def test_category_projection_preserves_identity_type_and_name(self):
        family = build_report(fixture())["families"][0]
        self.assertEqual(family["projected_v2_categories"], [{
            "source_id": 2, "family_id": 1, "entry_type": "expense",
            "name": "Food", "is_active": True,
        }])

    def test_transaction_projection_contains_period_bounds_and_all_v2_fields(self):
        family = build_report(fixture())["families"][0]
        projected = family["projected_v2_transactions"]
        self.assertEqual(len(projected), 1)
        row = projected[0]
        self.assertEqual(row["source_id"], 3)
        self.assertEqual(row["user_id"], 10)
        self.assertEqual(row["entry_type"], "expense")
        self.assertEqual(row["category"], "Food")
        self.assertEqual(row["amount"], 12.5)
        self.assertEqual(row["period_start_date"], "2026-01-10")
        self.assertEqual(row["period_end_date"], "2026-02-09")
        self.assertEqual(row["occurred_at_datetime"], "2026-01-10 12:00:00")
        self.assertEqual(row["comment"], "")

    def test_transaction_projection_order_is_deterministic(self):
        data = fixture()
        second = dict(data["transactions"][0], id=8, amount=20,
                      created_at="2026-01-11 12:00:00")
        data["transactions"].append(second)
        family = build_report(data)["families"][0]
        self.assertEqual(
            [row["source_id"] for row in family["projected_v2_transactions"]],
            [3, 8],
        )

    def test_piggy_bank_balances_are_reported_individually_with_source_identity(self):
        data = fixture()
        data["piggy_banks"].append({
            "id": 14, "family_id": 1, "owner_id": 10, "name": "Reserve",
            "current_amount": 125.25, "target_amount": 500, "is_shared": False,
            "sub_tag": None, "is_main": False, "months_to_goal": 1,
            "allocation_percent": 0, "is_manual_percent": False, "allowed_users": "",
        })
        report = build_report(data)
        family = report["families"][0]
        self.assertEqual(len(family["piggy_banks"]), 2)
        self.assertEqual(
            [(bank["source_id"], bank["current_amount"]) for bank in family["piggy_banks"]],
            [(4, 40.0), (14, 125.25)],
        )
        self.assertEqual(family["piggy_bank_balance_total"], 165.25)

    def test_allow_list_is_projected_after_validating_same_family_members(self):
        data = fixture()
        data["users"].append({"id": 11, "family_id": 1, "salary_day": None})
        data["piggy_banks"][0]["allowed_users"] = "11, 10"
        family = build_report(data)["families"][0]
        self.assertEqual(family["status"], "ready")
        self.assertEqual(family["piggy_banks"][0]["projected_v2_account"]["allowed_users"], "11, 10")

    def test_allow_list_rejects_unknown_cross_family_and_malformed_user_ids(self):
        data = fixture()
        data["piggy_banks"][0]["allowed_users"] = "999"
        reasons = build_report(data)["families"][0]["blocking_reasons"]
        self.assertTrue(any("outside this family" in reason for reason in reasons))
        data = fixture()
        data["piggy_banks"][0]["allowed_users"] = "10,abc"
        reasons = build_report(data)["families"][0]["blocking_reasons"]
        self.assertTrue(any("malformed user id" in reason for reason in reasons))

    def test_allocation_percent_outside_supported_range_blocks_migration(self):
        data = fixture()
        data["piggy_banks"][0]["allocation_percent"] = 101
        reasons = build_report(data)["families"][0]["blocking_reasons"]
        self.assertTrue(any("allocation_percent must be between 0 and 100" in reason for reason in reasons))

    def test_malformed_archived_and_remember_amount_flags_block(self):
        data = fixture()
        data["transactions"][0]["is_archived"] = "sometimes"
        data["mandatory_payments"][0]["remember_amount"] = "sometimes"
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("archived-state flag" in reason for reason in reasons))
        self.assertTrue(any("remember-amount flag" in reason for reason in reasons))

    def test_missing_legacy_due_day_is_explicitly_projected_with_warning(self):
        data = fixture()
        data["mandatory_payments"][0].pop("due_day")
        report = build_report(data)
        family = report["families"][0]
        projected = family["projected_v2_mandatory_payments"][0]
        self.assertEqual(projected["due_day"], 1)
        self.assertTrue(any("no due_day" in warning for warning in family["warnings"]))
        self.assertEqual(family["status"], "ready_with_warnings")

    def test_remember_amount_true_blocks_unmapped_mandatory_payment_behavior(self):
        data = fixture()
        data["mandatory_payments"][0]["remember_amount"] = True
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("remember_amount behavior has no V2 equivalent" in reason
                            for reason in reasons))

    def test_projected_account_and_mandatory_rows_have_stable_source_order(self):
        data = fixture()
        data["piggy_banks"].append({
            "id": 2, "family_id": 1, "owner_id": 10, "name": "Second",
            "current_amount": 5, "target_amount": 0, "is_shared": True,
            "sub_tag": None, "is_main": False, "months_to_goal": 1,
            "allocation_percent": 0, "is_manual_percent": False, "allowed_users": "",
        })
        first = build_report(data)["families"][0]
        data["piggy_banks"].reverse()
        second = build_report(data)["families"][0]
        self.assertEqual(
            [item["source_id"] for item in first["piggy_banks"]],
            [item["source_id"] for item in second["piggy_banks"]],
        )




    def test_provenance_reconciliation_reports_complete_exact_mapping(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        mappings = [{
            "source_system": item["source_system"],
            "source_table": item["source_table"],
            "source_id": item["source_id"],
            "family_id": item["family_id"],
            "destination_table": DESTINATION_BY_SOURCE[item["source_table"]],
            "destination_id": index + 100,
            "source_fingerprint": item["source_fingerprint"],
        } for index, item in enumerate(manifest)]
        result = reconcile_provenance_manifest(manifest, mappings)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["mapped_count"], len(manifest))
        self.assertFalse(result["database_mutated"])

    def test_provenance_reconciliation_reports_missing_rows_without_blocking(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        result = reconcile_provenance_manifest(manifest, [])
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(len(result["missing_mappings"]), len(manifest))

    def test_provenance_reconciliation_blocks_changed_source_fingerprint(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        item = manifest[0]
        mapping = {
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": item["family_id"],
            "destination_table": DESTINATION_BY_SOURCE[item["source_table"]], "destination_id": 100,
            "source_fingerprint": "0" * 64,
        }
        result = reconcile_provenance_manifest([item], [mapping])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(result["fingerprint_mismatches"]), 1)

    def test_provenance_reconciliation_blocks_duplicate_destinations(self):
        data = fixture()
        data["categories"].append({"id": 8, "family_id": 1, "t_type": "expense", "name": "Transport"})
        manifest = [
            row for row in build_report(data)["families"][0]["source_identity_manifest"]
            if row["source_table"] == "categories"
        ]
        mappings = [{
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": item["family_id"],
            "destination_table": DESTINATION_BY_SOURCE[item["source_table"]], "destination_id": 100,
            "source_fingerprint": item["source_fingerprint"],
        } for item in manifest]
        result = reconcile_provenance_manifest(manifest, mappings)
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(result["duplicate_destination_keys"]), 1)

    def test_provenance_reconciliation_blocks_unexpected_and_wrong_family_rows(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        item = manifest[0]
        mapping = {
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": 999,
            "destination_table": DESTINATION_BY_SOURCE[item["source_table"]], "destination_id": 100,
            "source_fingerprint": item["source_fingerprint"],
        }
        unexpected = dict(mapping, source_table="transactions", source_id="999", destination_table="finance_transactions_v2")
        result = reconcile_provenance_manifest([item], [mapping, unexpected])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(result["family_mismatches"]), 1)
        self.assertEqual(len(result["unexpected_mappings"]), 1)

    def test_provenance_reconciliation_blocks_duplicate_source_mappings(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"][:1]
        item = manifest[0]
        mapping = {
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": item["family_id"],
            "destination_table": DESTINATION_BY_SOURCE[item["source_table"]], "destination_id": 100,
            "source_fingerprint": item["source_fingerprint"],
        }
        result = reconcile_provenance_manifest(manifest, [mapping, dict(mapping, destination_id=101)])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(result["duplicate_mapped_source_keys"]), 1)


    def test_provenance_reconciliation_rejects_wrong_destination_table_for_source_type(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        item = next(row for row in manifest if row["source_table"] == "transactions")
        mapping = {
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": item["family_id"],
            "destination_table": "finance_accounts_v2", "destination_id": 100,
            "source_fingerprint": item["source_fingerprint"],
        }
        result = reconcile_provenance_manifest([item], [mapping])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(len(result["invalid_destination_tables"]), 1)

    def test_provenance_reconciliation_rejects_non_positive_or_non_integer_destination_ids(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        item = manifest[0]
        base = {
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": item["family_id"],
            "destination_table": "finance_categories_v2",
            "source_fingerprint": item["source_fingerprint"],
        }
        for destination_id in (0, -1, True, "100"):
            result = reconcile_provenance_manifest([item], [dict(base, destination_id=destination_id)])
            self.assertEqual(result["status"], "blocked")
            self.assertEqual(len(result["invalid_destination_ids"]), 1)

    def test_provenance_reconciliation_requires_hex_sha256_and_valid_family_ids(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        item = manifest[0]
        invalid_manifest = [dict(item, source_fingerprint="z" * 64)]
        result = reconcile_provenance_manifest(invalid_manifest, [])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["malformed_expected_rows"], [0])
        mapping = {
            "source_system": item["source_system"], "source_table": item["source_table"],
            "source_id": item["source_id"], "family_id": 0,
            "destination_table": "finance_categories_v2", "destination_id": 100,
            "source_fingerprint": item["source_fingerprint"],
        }
        result = reconcile_provenance_manifest([item], [mapping])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["malformed_mapping_rows"], [0])


    def test_transaction_precision_and_target_field_limits_block_migration(self):
        data = fixture()
        data["transactions"][0]["amount"] = 1.005
        data["transactions"][0]["comment"] = "x" * 501
        data["categories"][0]["name"] = "x" * 81
        data["piggy_banks"][0]["name"] = "x" * 101
        data["mandatory_payments"][0]["title"] = "x" * 121
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("amount has more than two decimal places" in reason for reason in reasons))
        self.assertTrue(any("comment is not representable" in reason for reason in reasons))
        self.assertTrue(any("category 2: name exceeds V2 limit" in reason for reason in reasons))
        self.assertTrue(any("account name exceeds V2 limit" in reason for reason in reasons))
        self.assertTrue(any("title exceeds V2 limit" in reason for reason in reasons))

    def test_transaction_archive_state_and_historical_author_are_projected(self):
        data = fixture()
        data["transactions"][0]["is_archived"] = True
        data["transactions"][0]["author_name"] = "Legacy Author"
        report = build_report(data)
        family = report["families"][0]
        projected = family["projected_v2_transactions"][0]
        self.assertEqual(projected["is_archived"], True)
        self.assertEqual(projected["author_name"], "Legacy Author")
        self.assertEqual(family["archived_transaction_count"], 1)
        self.assertEqual(family["status"], "ready")

    def test_overlong_historical_author_name_blocks_finance_mapping(self):
        data = fixture()
        data["transactions"][0]["author_name"] = "x" * 121
        reasons = build_report(data)["families"][0]["blocking_reasons"]
        self.assertTrue(any("author_name exceeds V2 limit of 120" in reason for reason in reasons))

    def test_provenance_reconciliation_rejects_unknown_source_system_and_table(self):
        manifest = build_report(fixture())["families"][0]["source_identity_manifest"]
        item = manifest[0]
        result = reconcile_provenance_manifest([dict(item, source_system="other")], [])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["malformed_expected_rows"], [0])
        result = reconcile_provenance_manifest([dict(item, source_table="unknown_table")], [])
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["malformed_expected_rows"], [0])

    def test_optional_period_snapshots_are_counted_once_and_have_provenance(self):
        data = fixture()
        data["period_close_snapshots"] = [{
            "id": 8, "family_id": 1, "previous_period": "2026-01",
            "next_period": "2026-02", "is_active": False,
            "created_at": "2026-02-10 12:00:00", "snapshot_json": "{}",
        }]
        report = build_report(data)
        family = report["families"][0]
        self.assertEqual(family["source_counts"]["period_close_snapshots"], 1)
        self.assertEqual(len(family["period_close_snapshots"]), 1)
        manifest_item = next(
            item for item in family["source_identity_manifest"]
            if item["source_table"] == "period_close_snapshots"
        )
        self.assertEqual(manifest_item["source_id"], "8")
        self.assertEqual(len(manifest_item["source_fingerprint"]), 64)
        self.assertEqual(len(family["projected_v2_legacy_period_snapshots"]), 1)
        self.assertFalse(family["projected_v2_legacy_period_snapshots"][0]["is_active"])

    def test_source_identity_manifest_is_complete_stable_and_fingerprinted(self):
        data = fixture()
        report = build_report(data)
        manifest = report["families"][0]["source_identity_manifest"]
        self.assertEqual(len(manifest), 4)
        keys = {item["source_key"] for item in manifest}
        self.assertIn("legacy_family_center:transactions:3", keys)
        self.assertTrue(all(len(item["source_fingerprint"]) == 64 for item in manifest))
        self.assertEqual(manifest, build_report(data)["families"][0]["source_identity_manifest"])

    def test_source_fingerprint_changes_when_legacy_row_changes(self):
        data = fixture()
        first = build_report(data)["families"][0]["source_identity_manifest"]
        data["transactions"][0]["comment"] = "changed"
        second = build_report(data)["families"][0]["source_identity_manifest"]
        before = next(item for item in first if item["source_table"] == "transactions")
        after = next(item for item in second if item["source_table"] == "transactions")
        self.assertEqual(before["source_key"], after["source_key"])
        self.assertNotEqual(before["source_fingerprint"], after["source_fingerprint"])

    def test_duplicate_primary_identity_blocks_any_finance_source_table(self):
        data = fixture()
        data["mandatory_payments"].append(dict(data["mandatory_payments"][0]))
        report = build_report(data)
        self.assertTrue(any("mandatory_payments: duplicate source identity 5" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_missing_source_primary_key_blocks_provenance_manifest(self):
        data = fixture()
        data["piggy_banks"][0].pop("id")
        report = build_report(data)
        self.assertTrue(any("piggy_banks row has no source primary key" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_projects_each_legacy_account_to_v2_opening_balance_entry(self):
        data = fixture()
        data["piggy_banks"][0]["current_amount"] = 125.25
        report = build_report(data)
        projected = report["families"][0]["piggy_banks"][0]["projected_v2_account"]
        self.assertEqual(projected["opening_balance"], 125.25)
        self.assertEqual(projected["opening_entry"], {
            "action": "add", "amount": 125.25, "balance_after": 125.25,
        })
        self.assertFalse(projected["destination_balance_verified"])
        self.assertIsNone(projected["sub_tag"])
        self.assertFalse(projected["is_main"])
        self.assertEqual(projected["months_to_goal"], 1)
        self.assertEqual(projected["allocation_percent"], 0)
        self.assertFalse(projected["is_manual_percent"])
        self.assertEqual(projected["allowed_users"], "")

    def test_non_default_legacy_account_metadata_is_projected_without_blocking(self):
        data = fixture()
        data["piggy_banks"][0].update({
            "sub_tag": "Emergency reserve", "is_main": True,
            "months_to_goal": 4, "allocation_percent": 12.5,
            "is_manual_percent": True,
        })
        family = build_report(data)["families"][0]
        projected = family["piggy_banks"][0]["projected_v2_account"]
        self.assertEqual(projected["sub_tag"], "Emergency reserve")
        self.assertTrue(projected["is_main"])
        self.assertEqual(projected["months_to_goal"], 4)
        self.assertEqual(projected["allocation_percent"], 12.5)
        self.assertTrue(projected["is_manual_percent"])
        self.assertEqual(family["status"], "ready")

    def test_zero_balance_does_not_create_zero_value_opening_entry(self):
        data = fixture()
        data["piggy_banks"][0]["current_amount"] = 0
        report = build_report(data)
        projected = report["families"][0]["piggy_banks"][0]["projected_v2_account"]
        self.assertIsNone(projected["opening_entry"])
        self.assertEqual(projected["opening_balance"], 0)

    def test_transactions_are_projected_to_salary_aligned_period_boundaries(self):
        data = fixture()
        data["families"][0]["budget_close_day"] = 25
        data["users"][0]["salary_day"] = 25
        data["transactions"][0]["created_at"] = "2026-02-25 12:00:00"
        report = build_report(data)
        family = report["families"][0]
        self.assertEqual(family["projected_close_day"], 25)
        self.assertEqual(family["projected_close_day_source"], "users.salary_day")
        self.assertEqual(family["transaction_period_mapping"][0]["projected_start_date"], "2026-01-26")
        self.assertEqual(family["transaction_period_mapping"][0]["projected_end_date"], "2026-02-25")

    def test_transaction_period_projection_clamps_short_months(self):
        data = fixture()
        data["users"][0]["salary_day"] = 31
        data["transactions"][0]["created_at"] = "2026-02-28 09:00:00"
        report = build_report(data)
        mapping = report["families"][0]["transaction_period_mapping"][0]
        self.assertEqual(mapping["projected_end_date"], "2026-02-28")
        self.assertEqual(mapping["projected_start_date"], "2026-02-01")

    def test_invalid_transaction_timestamp_blocks_projection(self):
        data = fixture()
        data["transactions"][0]["created_at"] = "not-a-date"
        report = build_report(data)
        self.assertTrue(any("invalid timestamp" in reason
                            for reason in report["families"][0]["blocking_reasons"]))
        self.assertEqual(report["families"][0]["transaction_period_mapping"], [])

    def test_invalid_legacy_account_money_precision_and_negative_balance_block(self):
        data = fixture()
        data["piggy_banks"][0]["current_amount"] = -1.001
        data["piggy_banks"][0]["target_amount"] = 2.555
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("negative current balance" in reason for reason in reasons))
        self.assertTrue(any("more than two decimal places" in reason for reason in reasons))

    def test_mandatory_payment_amount_title_and_due_day_are_validated(self):
        data = fixture()
        data["mandatory_payments"][0].update({
            "title": " ", "default_amount": 1.005, "due_day": 32,
        })
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("empty title" in reason for reason in reasons))
        self.assertTrue(any("more than two decimal places" in reason for reason in reasons))
        self.assertTrue(any("due day" in reason for reason in reasons))

    def test_snapshot_active_flag_and_timestamp_are_strictly_validated(self):
        data = fixture()
        data["period_close_snapshots"] = [{
            "id": 12, "family_id": 1, "snapshot_json": "{}",
            "is_active": "maybe", "created_at": None,
        }]
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("active-state flag" in reason for reason in reasons))
        self.assertTrue(any("timestamp" in reason for reason in reasons))

    def test_inactive_period_snapshot_is_preserved_for_audit(self):
        data = fixture()
        raw_snapshot = '{"family": {"food_fund_spent": 20}}'
        data["period_close_snapshots"] = [{
            "id": 7, "family_id": 1, "previous_period": "01.11–30.11",
            "next_period": "01.12–31.12", "snapshot_json": raw_snapshot,
            "is_active": False, "created_at": "2026-12-01 10:00:00",
        }]
        family = build_report(data)["families"][0]
        self.assertEqual(family["source_counts"]["period_close_snapshots"], 1)
        self.assertEqual(family["period_close_snapshots"][0]["payload_top_level_keys"], ["family"])
        self.assertEqual(family["projected_v2_legacy_period_snapshots"][0]["snapshot_json"], raw_snapshot)
        self.assertEqual(family["status"], "ready_with_warnings")

    def test_active_period_snapshot_blocks_until_v2_restore_is_supported(self):
        data = fixture()
        data["period_close_snapshots"] = [{
            "id": 7, "family_id": 1, "previous_period": "01.11–30.11",
            "next_period": "01.12–31.12", "snapshot_json": "{}",
            "is_active": True, "created_at": "2026-12-01 10:00:00",
        }]
        reasons = build_report(data)["families"][0]["blocking_reasons"]
        self.assertTrue(any("active legacy undo requires a V2 restore workflow" in reason for reason in reasons))

    def test_invalid_snapshot_json_blocks_family(self):
        data = fixture()
        data["period_close_snapshots"] = [{
            "id": 8, "family_id": 1, "snapshot_json": "{not-json", "is_active": True,
        }]
        report = build_report(data)
        self.assertEqual(report["families"][0]["status"], "blocked")
        self.assertTrue(any("invalid JSON payload" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_multiple_active_period_snapshots_block_automatic_choice(self):
        data = fixture()
        data["period_close_snapshots"] = [
            {"id": 8, "family_id": 1, "snapshot_json": "{}", "is_active": True},
            {"id": 9, "family_id": 1, "snapshot_json": "{}", "is_active": True},
        ]
        report = build_report(data)
        self.assertTrue(any("multiple active" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_archived_and_salary_contribution_flags_are_counted(self):
        data = fixture()
        data["transactions"][0]["is_archived"] = 1
        data["transactions"][0]["is_salary_contribution"] = 1
        data["transactions"][0]["period_label"] = "2026-01"
        report = build_report(data)
        family = report["families"][0]
        self.assertEqual(family["archived_transaction_count"], 1)
        self.assertEqual(family["active_transaction_count"], 0)
        self.assertEqual(family["projected_v2_transactions"][0]["is_archived"], True)
        self.assertFalse(any("archived" in reason for reason in family["blocking_reasons"]))
        self.assertEqual(family["salary_contribution_count"], 1)
        self.assertEqual(family["period_label_counts"]["2026-01"], 1)

    def test_sqlite_extractor_opens_source_read_only(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "legacy.db"
            writable = create_engine(f"sqlite:///{database_path}")
            with writable.begin() as connection:
                connection.execute(text("CREATE TABLE families (id INTEGER PRIMARY KEY)"))
                connection.execute(text("CREATE TABLE users (id INTEGER PRIMARY KEY, family_id INTEGER)"))
                connection.execute(text("CREATE TABLE categories (id INTEGER PRIMARY KEY, family_id INTEGER, t_type TEXT, name TEXT)"))
                connection.execute(text("CREATE TABLE transactions (id INTEGER PRIMARY KEY, family_id INTEGER, user_id INTEGER, type TEXT, category TEXT, amount FLOAT, is_personal BOOLEAN, is_salary_contribution BOOLEAN, period_label TEXT, is_archived BOOLEAN, created_at TEXT)"))
                connection.execute(text("CREATE TABLE piggy_banks (id INTEGER PRIMARY KEY, family_id INTEGER, owner_id INTEGER, current_amount FLOAT, is_shared BOOLEAN)"))
                connection.execute(text("CREATE TABLE mandatory_payments (id INTEGER PRIMARY KEY, family_id INTEGER, owner_id INTEGER, is_shared BOOLEAN, is_paid_this_month BOOLEAN)"))
                connection.execute(text("INSERT INTO families (id) VALUES (1)"))
                connection.execute(text("INSERT INTO users (id, family_id) VALUES (10, 1)"))
            writable.dispose()

            readonly = build_read_only_engine(database_path)
            try:
                report = extract(readonly)
                self.assertEqual(report["families"][0]["family_id"], 1)
                with self.assertRaises(OperationalError):
                    with readonly.begin() as connection:
                        connection.execute(text("INSERT INTO families (id) VALUES (2)"))
            finally:
                readonly.dispose()

    def test_category_type_mismatch_blocks_transaction(self):
        data = fixture()
        data["categories"][0]["t_type"] = "income"
        report = build_report(data)
        self.assertTrue(any("category/type does not match" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_wrong_family_owner_blocks_transaction(self):
        data = fixture()
        data["users"][0]["family_id"] = 99
        report = build_report(data)
        family = report["families"][0]
        self.assertEqual(family["status"], "blocked")
        self.assertTrue(any("user missing or belongs" in reason for reason in family["blocking_reasons"]))

    def test_unknown_type_and_non_finite_amount_are_blocking(self):
        data = fixture()
        data["transactions"][0]["type"] = "transfer"
        data["transactions"][0]["amount"] = float("nan")
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("unknown type" in reason for reason in reasons))
        self.assertTrue(any("amount is missing or non-finite" in reason for reason in reasons))

    def test_malformed_privacy_and_paid_snapshot_are_reported(self):
        data = fixture()
        data["piggy_banks"][0]["is_shared"] = "maybe"
        data["mandatory_payments"][0]["is_paid_this_month"] = True
        report = build_report(data)
        family = report["families"][0]
        self.assertEqual(family["status"], "blocked")
        self.assertTrue(any("privacy flag" in reason for reason in family["blocking_reasons"]))
        self.assertTrue(any("snapshot" in warning for warning in family["warnings"]))

    def test_malformed_transaction_privacy_flags_block_instead_of_defaulting_to_shared(self):
        data = fixture()
        data["transactions"][0]["is_personal"] = "maybe"
        data["transactions"][0]["is_salary_contribution"] = None
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("personal-privacy flag" in reason for reason in reasons))
        self.assertTrue(any("salary-contribution flag" in reason for reason in reasons))

    def test_non_positive_amount_and_missing_timestamp_block_historical_mapping(self):
        data = fixture()
        data["transactions"][0]["amount"] = 0
        data["transactions"][0]["created_at"] = None
        report = build_report(data)
        reasons = report["families"][0]["blocking_reasons"]
        self.assertTrue(any("greater than zero" in reason for reason in reasons))
        self.assertTrue(any("missing timestamp" in reason for reason in reasons))

    def test_string_boolean_values_are_parsed_explicitly(self):
        data = fixture()
        data["transactions"][0]["is_personal"] = "false"
        data["transactions"][0]["is_salary_contribution"] = "0"
        report = build_report(data)
        self.assertEqual(report["families"][0]["status"], "ready")

    def test_invalid_unused_category_definition_blocks_family(self):
        data = fixture()
        data["categories"].append({"id": 8, "family_id": 1, "t_type": "transfer", "name": ""})
        report = build_report(data)
        self.assertTrue(any("category 8: invalid transaction type" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_malformed_mandatory_paid_flag_blocks_instead_of_being_truthy(self):
        data = fixture()
        data["mandatory_payments"][0]["is_paid_this_month"] = "maybe"
        report = build_report(data)
        self.assertTrue(any("paid-state flag" in reason
                            for reason in report["families"][0]["blocking_reasons"]))

    def test_orphaned_family_records_are_global_exceptions(self):
        data = fixture()
        data["transactions"].append({
            "id": 99, "family_id": 404, "user_id": 10, "type": "income",
            "category": "Salary", "amount": 100, "created_at": "2026-01-10",
        })
        report = build_report(data)
        self.assertIn({"table": "transactions", "id": 99, "reason": "missing family"},
                      report["global_exceptions"])

    def test_global_orphan_exceptions_make_dry_run_blocked(self):
        data = fixture()
        data["categories"].append({"id": 99, "family_id": 404, "t_type": "expense", "name": "Orphan"})
        report = build_report(data)
        self.assertEqual(len(report["global_exceptions"]), 1)
        self.assertTrue(has_blockers(report))

    def test_human_summary_is_clear_about_read_only_mode(self):
        summary = human_summary(build_report(fixture()))
        self.assertIn("READ ONLY", summary)
        self.assertIn("Family 1: ready", summary)


if __name__ == "__main__":
    unittest.main()
