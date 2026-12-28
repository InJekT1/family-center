"""Add explicit owner scope to standalone tasks and calendar events.

Revision ID: 0043_workspace_owner_scope
Revises: 0042_merge_workspace_heads

This is a non-disruptive foundation: family-scoped rows keep their family boundary.
Standalone rows receive their existing creator as workspace owner. Application
access to another standalone workspace remains disabled until all modules have
been migrated and their query paths use this scope.
"""
from alembic import op
import sqlalchemy as sa

revision = "0043_workspace_owner_scope"
down_revision = "0042_merge_workspace_heads"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("tasks", "calendar_events"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(
                f"fk_{table}_workspace_owner_id_users",
                "users",
                ["workspace_owner_id"],
                ["id"],
                ondelete="CASCADE",
            )
            batch_op.create_index(f"ix_{table}_workspace_owner_id", ["workspace_owner_id"])

        # Existing standalone records are personal to their creator. Family
        # records deliberately remain NULL here and continue using family_id.
        op.execute(sa.text(
            f"UPDATE {table} SET workspace_owner_id = created_by "
            "WHERE family_id IS NULL AND workspace_owner_id IS NULL"
        ))


def downgrade():
    for table in ("calendar_events", "tasks"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f"ix_{table}_workspace_owner_id")
            batch_op.drop_constraint(
                f"fk_{table}_workspace_owner_id_users",
                type_="foreignkey",
            )
            batch_op.drop_column("workspace_owner_id")
