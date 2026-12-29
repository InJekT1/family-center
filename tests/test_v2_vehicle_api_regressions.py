import unittest

from tests.test_v2_extended_workflows import V2ExtendedWorkflowTests


VEHICLE_TESTS = [
    "test_vehicle_oil_service_forecast_reports_remaining_and_overdue_mileage",
    "test_vehicle_profile_and_service_log_update_mileage",
    "test_vehicle_log_spends_and_refunds_the_selected_vehicle_fund",
    "test_multiple_vehicles_keep_profiles_and_logs_isolated",
    "test_vehicle_log_history_supports_server_filters_and_pagination",
    "test_vehicle_log_can_create_linked_shared_budget_expense_and_remove_it",
    "test_budgeted_vehicle_log_rejects_zero_and_out_of_period_amounts_without_partial_records",
    "test_workspace_owner_can_remove_guest_created_vehicle_and_log",
    "test_vehicle_delete_cannot_remove_linked_finance_expenses_without_finance_permission",
    "test_workspace_owner_can_manage_guest_vehicle_maintenance_rules",
    "test_vehicle_log_and_vehicle_deletion_are_scoped_and_clean_up_history",
    "test_vehicle_maintenance_rule_supports_mileage_and_date_due_states",
    "test_vehicle_maintenance_completion_resets_due_counters_and_records_service",
    "test_vehicle_maintenance_rejects_backdated_completion_and_future_last_service_date",
    "test_vehicle_maintenance_validates_intervals_and_rule_ownership",
    "test_standalone_user_can_manage_private_vehicle_profile_logs_and_maintenance",
    "test_vehicle_weekly_mileage_patch_and_maintenance_preferences",
    "test_vehicle_month_summary_includes_cost_per_km"
]


def load_tests(loader, tests, pattern):
    return unittest.TestSuite(V2ExtendedWorkflowTests(name) for name in VEHICLE_TESTS)
