"""Add atomic account-to-account transfers and linked ledger entries.

Revision ID: 0014_v2_finance_account_transfers
Revises: 0013_v2_task_assignees
"""
from alembic import op
import sqlalchemy as sa

revision = "0014_v2_finance_account_transfers"
down_revision = "0013_v2_task_assignees"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "finance_account_transfers_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_account_id", sa.Integer(), sa.ForeignKey("finance_accounts_v2.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("destination_account_id", sa.Integer(), sa.ForeignKey("finance_accounts_v2.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("comment", sa.String(300), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_finance_account_transfers_v2_family_id",
                    "finance_account_transfers_v2", ["family_id"])
    op.create_index("ix_finance_account_transfers_v2_created_at",
                    "finance_account_transfers_v2", ["created_at"])
    op.add_column(
        "finance_account_entries_v2",
        sa.Column("transfer_id", sa.Integer(),
                  sa.ForeignKey("finance_account_transfers_v2.id", ondelete="SET NULL"),
                  nullable=True),
    )
    op.create_index("ix_finance_account_entries_v2_transfer_id",
                    "finance_account_entries_v2", ["transfer_id"])


def downgrade():
    op.drop_index("ix_finance_account_entries_v2_transfer_id",
                  table_name="finance_account_entries_v2")
    op.drop_column("finance_account_entries_v2", "transfer_id")
    op.drop_index("ix_finance_account_transfers_v2_created_at",
                  table_name="finance_account_transfers_v2")
    op.drop_index("ix_finance_account_transfers_v2_family_id",
                  table_name="finance_account_transfers_v2")
    op.drop_table("finance_account_transfers_v2")
