"""Add isolated v2 finance ledger, categories, savings accounts and periods.

Revision ID: 0004_v2_finance
Revises: 0003_v2_meals
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_v2_finance"
down_revision = "0003_v2_meals"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("finance_categories_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entry_type", sa.String(12), nullable=False),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("family_id", "entry_type", "name", name="uq_finance_category_v2_name"))
    op.create_index("ix_finance_categories_v2_family_id", "finance_categories_v2", ["family_id"])

    op.create_table("finance_periods_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False, server_default="open"),
        sa.Column("closed_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("closed_at", sa.DateTime(), nullable=True),
        sa.Column("reopened_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("family_id", "start_date", "end_date", name="uq_finance_period_v2_dates"))
    op.create_index("ix_finance_periods_v2_family_id", "finance_periods_v2", ["family_id"])

    op.create_table("finance_transactions_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_id", sa.Integer(), sa.ForeignKey("finance_periods_v2.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("entry_type", sa.String(12), nullable=False),
        sa.Column("category", sa.String(80), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("comment", sa.String(500), nullable=False, server_default=""),
        sa.Column("is_personal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_salary_contribution", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("occurred_at", sa.DateTime(), nullable=False))
    op.create_index("ix_finance_transactions_v2_family_id", "finance_transactions_v2", ["family_id"])
    op.create_index("ix_finance_transactions_v2_period_id", "finance_transactions_v2", ["period_id"])
    op.create_index("ix_finance_transactions_v2_user_id", "finance_transactions_v2", ["user_id"])
    op.create_index("ix_finance_transactions_v2_occurred_at", "finance_transactions_v2", ["occurred_at"])
    op.create_index("ix_finance_tx_v2_family_period_type", "finance_transactions_v2", ["family_id", "period_id", "entry_type"])
    op.create_index("ix_finance_tx_v2_family_personal", "finance_transactions_v2", ["family_id", "is_personal"])

    op.create_table("finance_accounts_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("balance", sa.Float(), nullable=False, server_default="0"),
        sa.Column("target_amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_index("ix_finance_accounts_v2_family_id", "finance_accounts_v2", ["family_id"])

    op.create_table("finance_mandatory_payments_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("expected_amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_index("ix_finance_mandatory_payments_v2_family_id", "finance_mandatory_payments_v2", ["family_id"])


def downgrade():
    op.drop_index("ix_finance_mandatory_payments_v2_family_id", table_name="finance_mandatory_payments_v2")
    op.drop_table("finance_mandatory_payments_v2")
    op.drop_index("ix_finance_accounts_v2_family_id", table_name="finance_accounts_v2")
    op.drop_table("finance_accounts_v2")
    op.drop_index("ix_finance_tx_v2_family_personal", table_name="finance_transactions_v2")
    op.drop_index("ix_finance_tx_v2_family_period_type", table_name="finance_transactions_v2")
    op.drop_index("ix_finance_transactions_v2_occurred_at", table_name="finance_transactions_v2")
    op.drop_index("ix_finance_transactions_v2_user_id", table_name="finance_transactions_v2")
    op.drop_index("ix_finance_transactions_v2_period_id", table_name="finance_transactions_v2")
    op.drop_index("ix_finance_transactions_v2_family_id", table_name="finance_transactions_v2")
    op.drop_table("finance_transactions_v2")
    op.drop_index("ix_finance_periods_v2_family_id", table_name="finance_periods_v2")
    op.drop_table("finance_periods_v2")
    op.drop_index("ix_finance_categories_v2_family_id", table_name="finance_categories_v2")
    op.drop_table("finance_categories_v2")
