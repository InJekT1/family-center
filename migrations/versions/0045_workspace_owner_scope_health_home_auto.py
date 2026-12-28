"""Extend workspace ownership to health, household and vehicle records.

Revision ID: 0045_workspace_owner_scope_health_home_auto
Revises: 0044_workspace_owner_scope_modules

Existing family rows remain family-scoped. Standalone rows retain their current
owner/author and are backfilled to that user's workspace. New vehicle rows are
private by default; guest access remains controlled by module ACL and is_shared.
"""
from alembic import op
import sqlalchemy as sa

revision = "0045_workspace_owner_scope_health_home_auto"
down_revision = "0044_workspace_owner_scope_modules"
branch_labels = None
depends_on = None


OWNER_COLUMNS = {
    "health_records_v2": "owner_id",
    "child_measurements_v2": "owner_id",
    "home_items_v2": "owner_id",
    "home_item_expenses_v2": "owner_id",
    "vehicle_profiles_v2": "owner_id",
    "vehicle_logs_v2": "owner_id",
    "vehicle_maintenance_rules_v2": "owner_id",
    "medication_courses_v2": "owner_id",
    "medication_doses_v2": "user_id",
}

SHARED_COLUMNS = (
    "vehicle_profiles_v2",
    "vehicle_logs_v2",
    "vehicle_maintenance_rules_v2",
)


def upgrade():
    for table in OWNER_COLUMNS:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(
                f"fk_{table}_workspace_owner_id_users",
                "users",
                ["workspace_owner_id"],
                ["id"],
                ondelete="RESTRICT",
            )
            batch_op.create_index(f"ix_{table}_workspace_owner_id", ["workspace_owner_id"])

    for table in SHARED_COLUMNS:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(
                sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false())
            )
            batch_op.create_index(f"ix_{table}_is_shared", ["is_shared"])

    for table, owner_column in OWNER_COLUMNS.items():
        op.execute(sa.text(
            f"UPDATE {table} SET workspace_owner_id = {owner_column} "
            "WHERE family_id IS NULL AND workspace_owner_id IS NULL"
        ))


def downgrade():
    for table in reversed(SHARED_COLUMNS):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f"ix_{table}_is_shared")
            batch_op.drop_column("is_shared")

    for table in reversed(tuple(OWNER_COLUMNS)):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f"ix_{table}_workspace_owner_id")
            batch_op.drop_constraint(
                f"fk_{table}_workspace_owner_id_users",
                type_="foreignkey",
            )
            batch_op.drop_column("workspace_owner_id")
