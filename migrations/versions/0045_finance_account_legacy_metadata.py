"""Preserve legacy savings-account metadata in V2 finance accounts.

Revision ID: 0045_finance_account_legacy_metadata
Revises: 0044_finance_transaction_history
"""
from alembic import op
import sqlalchemy as sa

revision = "0045_finance_account_legacy_metadata"
down_revision = "0044_finance_transaction_history"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_accounts_v2") as batch_op:
        batch_op.add_column(sa.Column("sub_tag", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("is_main", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("months_to_goal", sa.Integer(), nullable=False, server_default="1"))
        batch_op.add_column(sa.Column("allocation_percent", sa.Float(), nullable=False, server_default="0"))
        batch_op.add_column(sa.Column("is_manual_percent", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("allowed_users", sa.Text(), nullable=False, server_default=""))


def downgrade():
    with op.batch_alter_table("finance_accounts_v2") as batch_op:
        batch_op.drop_column("allowed_users")
        batch_op.drop_column("is_manual_percent")
        batch_op.drop_column("allocation_percent")
        batch_op.drop_column("months_to_goal")
        batch_op.drop_column("is_main")
        batch_op.drop_column("sub_tag")
