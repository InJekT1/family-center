"""Allow standalone users to own weekly and dated meal plans.

Revision ID: 0030_v2_personal_meal_plans
Revises: 0029_v2_personal_shopping_and_stores
"""
from alembic import op
import sqlalchemy as sa

revision = "0030_v2_personal_meal_plans"
down_revision = "0029_v2_personal_shopping_and_stores"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("weekly_meal_plans_v2", "dated_meal_plans_v2"):
        with op.batch_alter_table(table, recreate="auto") as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)
            batch_op.add_column(sa.Column("user_id", sa.Integer(), nullable=True))
            batch_op.create_foreign_key(
                f"fk_{table}_user_id", "users", ["user_id"], ["id"],
                ondelete="CASCADE",
            )
        op.create_index(f"ix_{table}_user_id", table, ["user_id"])

    op.create_index(
        "uq_weekly_meal_v2_personal_slot",
        "weekly_meal_plans_v2",
        ["user_id", "day_index", "meal_type"],
        unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )
    op.create_index(
        "uq_dated_meal_v2_personal_slot",
        "dated_meal_plans_v2",
        ["user_id", "plan_date", "meal_type"],
        unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    op.drop_index("uq_dated_meal_v2_personal_slot", table_name="dated_meal_plans_v2")
    op.drop_index("uq_weekly_meal_v2_personal_slot", table_name="weekly_meal_plans_v2")
    # Personal rows cannot be represented by the previous family-only schema.
    op.execute("DELETE FROM dated_meal_plans_v2 WHERE family_id IS NULL")
    op.execute("DELETE FROM weekly_meal_plans_v2 WHERE family_id IS NULL")
    for table in ("dated_meal_plans_v2", "weekly_meal_plans_v2"):
        op.drop_index(f"ix_{table}_user_id", table_name=table)
        with op.batch_alter_table(table, recreate="auto") as batch_op:
            batch_op.drop_constraint(f"fk_{table}_user_id", type_="foreignkey")
            batch_op.drop_column("user_id")
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
