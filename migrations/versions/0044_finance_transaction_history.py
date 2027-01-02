"""Preserve historical author labels and archived state on finance rows.

Revision ID: 0044_finance_transaction_history
Revises: 0043_workspace_owner_scope
"""
from alembic import op
import sqlalchemy as sa

revision = "0044_finance_transaction_history"
down_revision = "0043_workspace_owner_scope"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_transactions_v2") as batch_op:
        batch_op.add_column(sa.Column(
            "author_name", sa.String(length=120), nullable=False, server_default=""
        ))
        batch_op.add_column(sa.Column(
            "is_archived", sa.Boolean(), nullable=False, server_default=sa.false()
        ))
        batch_op.create_index("ix_finance_transactions_v2_is_archived", ["is_archived"])


def downgrade():
    with op.batch_alter_table("finance_transactions_v2") as batch_op:
        batch_op.drop_index("ix_finance_transactions_v2_is_archived")
        batch_op.drop_column("is_archived")
        batch_op.drop_column("author_name")
