"""Add multiple monthly income dates per family member.

Revision ID: 0005_v2_finance_income_dates
Revises: 0004_v2_finance
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_v2_finance_income_dates"
down_revision = "0004_v2_finance"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "finance_income_schedules_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day_of_month", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(80), nullable=False, server_default="Поступление"),
        sa.UniqueConstraint("family_id", "user_id", "day_of_month",
                            name="uq_finance_income_schedule_v2_day"),
    )
    op.create_index("ix_finance_income_schedules_v2_family_id",
                    "finance_income_schedules_v2", ["family_id"])
    op.create_index("ix_finance_income_schedules_v2_user_id",
                    "finance_income_schedules_v2", ["user_id"])


def downgrade():
    op.drop_index("ix_finance_income_schedules_v2_user_id",
                  table_name="finance_income_schedules_v2")
    op.drop_index("ix_finance_income_schedules_v2_family_id",
                  table_name="finance_income_schedules_v2")
    op.drop_table("finance_income_schedules_v2")
