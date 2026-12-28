"""Add workspace ownership to finance income schedules.

Revision ID: 0050_personal_finance_income_schedules
Revises: 0049_personal_finance_transfers

Existing family schedules remain family-scoped. Personal schedules are keyed by
workspace owner and acting user; no historical family schedule is rewritten.
"""
from alembic import op
import sqlalchemy as sa

revision = "0050_personal_finance_income_schedules"
down_revision = "0049_personal_finance_transfers"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_income_schedules_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_finance_income_schedules_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index(
            "ix_finance_income_schedules_v2_workspace_owner_id", ["workspace_owner_id"]
        )
        batch_op.drop_constraint("uq_finance_income_schedule_v2_day", type_="unique")

    op.create_index(
        "uq_finance_income_schedule_v2_family_day",
        "finance_income_schedules_v2",
        ["family_id", "user_id", "day_of_month"],
        unique=True,
        sqlite_where=sa.text("family_id IS NOT NULL"),
        postgresql_where=sa.text("family_id IS NOT NULL"),
    )
    op.create_index(
        "uq_finance_income_schedule_v2_workspace_day",
        "finance_income_schedules_v2",
        ["workspace_owner_id", "user_id", "day_of_month"],
        unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    connection = op.get_bind()
    personal_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_income_schedules_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_count:
        raise RuntimeError(
            "Cannot downgrade personal income schedules without exporting or removing them"
        )

    op.drop_index(
        "uq_finance_income_schedule_v2_workspace_day",
        table_name="finance_income_schedules_v2",
    )
    op.drop_index(
        "uq_finance_income_schedule_v2_family_day",
        table_name="finance_income_schedules_v2",
    )
    with op.batch_alter_table("finance_income_schedules_v2") as batch_op:
        batch_op.create_unique_constraint(
            "uq_finance_income_schedule_v2_day",
            ["family_id", "user_id", "day_of_month"],
        )
        batch_op.drop_index("ix_finance_income_schedules_v2_workspace_owner_id")
        batch_op.drop_constraint(
            "fk_finance_income_schedules_v2_workspace_owner_id_users",
            type_="foreignkey",
        )
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=False
        )
