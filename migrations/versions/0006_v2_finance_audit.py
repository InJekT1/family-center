"""Add finance audit ledger and mandatory payment execution.

Revision ID: 0006_v2_finance_audit
Revises: 0005_v2_finance_income_dates
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_v2_finance_audit"
down_revision = "0005_v2_finance_income_dates"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("finance_mandatory_payments_v2",
                  sa.Column("due_day", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("finance_mandatory_payments_v2",
                  sa.Column("category", sa.String(80), nullable=False, server_default="Обязательные платежи"))

    op.create_table(
        "finance_account_entries_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("finance_accounts_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(12), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("balance_after", sa.Float(), nullable=False),
        sa.Column("comment", sa.String(300), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_finance_account_entries_v2_family_id", "finance_account_entries_v2", ["family_id"])
    op.create_index("ix_finance_account_entries_v2_account_id", "finance_account_entries_v2", ["account_id"])
    op.create_index("ix_finance_account_entries_v2_created_at", "finance_account_entries_v2", ["created_at"])

    op.create_table(
        "finance_mandatory_payment_runs_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mandatory_payment_id", sa.Integer(), sa.ForeignKey("finance_mandatory_payments_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("period_id", sa.Integer(), sa.ForeignKey("finance_periods_v2.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("transaction_id", sa.Integer(), sa.ForeignKey("finance_transactions_v2.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("paid_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("paid_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "mandatory_payment_id", "period_id",
                            name="uq_finance_mandatory_run_v2_period"),
    )
    op.create_index("ix_finance_mandatory_payment_runs_v2_family_id",
                    "finance_mandatory_payment_runs_v2", ["family_id"])


def downgrade():
    op.drop_index("ix_finance_mandatory_payment_runs_v2_family_id",
                  table_name="finance_mandatory_payment_runs_v2")
    op.drop_table("finance_mandatory_payment_runs_v2")
    op.drop_index("ix_finance_account_entries_v2_created_at", table_name="finance_account_entries_v2")
    op.drop_index("ix_finance_account_entries_v2_account_id", table_name="finance_account_entries_v2")
    op.drop_index("ix_finance_account_entries_v2_family_id", table_name="finance_account_entries_v2")
    op.drop_table("finance_account_entries_v2")
    op.drop_column("finance_mandatory_payments_v2", "category")
    op.drop_column("finance_mandatory_payments_v2", "due_day")
