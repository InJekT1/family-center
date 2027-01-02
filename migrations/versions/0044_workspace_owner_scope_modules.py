"""Extend explicit workspace ownership to shopping, meals, recipes and finance.

Revision ID: 0044_workspace_owner_scope_modules
Revises: 0043_workspace_owner_scope

Family-scoped rows retain family_id. Standalone rows are backfilled to their
existing owner/creator without changing author IDs. New standalone rows remain
private unless explicitly shared. No guest access is enabled by this migration.
"""
from alembic import op
import sqlalchemy as sa

revision = "0044_workspace_owner_scope_modules"
down_revision = "0043_workspace_owner_scope"
branch_labels = None
depends_on = None


SCOPE_TABLES = {
    "shopping_items_v2": "created_by",
    "shopping_receipts_v2": "created_by",
    "shopping_stores_v2": "owner_id",
    "weekly_meal_plans_v2": "user_id",
    "dated_meal_plans_v2": "user_id",
    "recipes_v2": "owner_id",
    "recipe_categories_v2": "owner_id",
    "finance_transactions_v2": "user_id",
    "finance_accounts_v2": "owner_id",
    "finance_account_entries_v2": None,
}

SHARED_TABLES = (
    "shopping_items_v2",
    "shopping_receipts_v2",
    "shopping_stores_v2",
    "weekly_meal_plans_v2",
    "dated_meal_plans_v2",
    "finance_transactions_v2",
)


def upgrade():
    for table, owner_column in SCOPE_TABLES.items():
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

    for table in SHARED_TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(
                sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false())
            )
            batch_op.create_index(f"ix_{table}_is_shared", ["is_shared"])

    # Backfill only standalone rows. Family rows keep their existing family scope.
    for table, owner_column in SCOPE_TABLES.items():
        if owner_column:
            op.execute(sa.text(
                f"UPDATE {table} SET workspace_owner_id = {owner_column} "
                "WHERE family_id IS NULL AND workspace_owner_id IS NULL"
            ))

    # Personal meal slots are unique per workspace, not per acting member.
    with op.batch_alter_table("weekly_meal_plans_v2") as batch_op:
        batch_op.drop_index("uq_weekly_meal_v2_personal_slot")
        batch_op.create_index(
            "uq_weekly_meal_v2_personal_slot",
            ["workspace_owner_id", "day_index", "meal_type"],
            unique=True,
            sqlite_where=sa.text("family_id IS NULL"),
            postgresql_where=sa.text("family_id IS NULL"),
        )
    with op.batch_alter_table("dated_meal_plans_v2") as batch_op:
        batch_op.drop_index("uq_dated_meal_v2_personal_slot")
        batch_op.create_index(
            "uq_dated_meal_v2_personal_slot",
            ["workspace_owner_id", "plan_date", "meal_type"],
            unique=True,
            sqlite_where=sa.text("family_id IS NULL"),
            postgresql_where=sa.text("family_id IS NULL"),
        )

    op.execute(sa.text(
        "UPDATE finance_account_entries_v2 "
        "SET workspace_owner_id = ("
        "SELECT owner_id FROM finance_accounts_v2 "
        "WHERE finance_accounts_v2.id = finance_account_entries_v2.account_id"
        ") WHERE family_id IS NULL AND workspace_owner_id IS NULL"
    ))


def downgrade():
    with op.batch_alter_table("weekly_meal_plans_v2") as batch_op:
        batch_op.drop_index("uq_weekly_meal_v2_personal_slot")
        batch_op.create_index(
            "uq_weekly_meal_v2_personal_slot",
            ["user_id", "day_index", "meal_type"],
            unique=True,
            sqlite_where=sa.text("family_id IS NULL"),
            postgresql_where=sa.text("family_id IS NULL"),
        )
    with op.batch_alter_table("dated_meal_plans_v2") as batch_op:
        batch_op.drop_index("uq_dated_meal_v2_personal_slot")
        batch_op.create_index(
            "uq_dated_meal_v2_personal_slot",
            ["user_id", "plan_date", "meal_type"],
            unique=True,
            sqlite_where=sa.text("family_id IS NULL"),
            postgresql_where=sa.text("family_id IS NULL"),
        )

    for table in reversed(SHARED_TABLES):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f"ix_{table}_is_shared")
            batch_op.drop_column("is_shared")

    for table in reversed(tuple(SCOPE_TABLES)):
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_index(f"ix_{table}_workspace_owner_id")
            batch_op.drop_constraint(
                f"fk_{table}_workspace_owner_id_users",
                type_="foreignkey",
            )
            batch_op.drop_column("workspace_owner_id")
