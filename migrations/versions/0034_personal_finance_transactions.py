"""Allow standalone users to keep private finance transactions.

Revision ID: 0034_personal_finance_transactions
Revises: 0033_workspace_access
"""
from alembic import op
import sqlalchemy as sa

revision = "0034_personal_finance_transactions"
down_revision = "0033_workspace_access"
branch_labels = None
depends_on = None


def upgrade():
    # A standalone transaction has no family budget period. The actor is still
    # recorded in user_id, and the service restricts family_id IS NULL rows to
    # that actor only.
    with op.batch_alter_table("finance_transactions_v2") as batch_op:
        batch_op.alter_column(
            "family_id",
            existing_type=sa.Integer(),
            nullable=True,
        )
        batch_op.alter_column(
            "period_id",
            existing_type=sa.Integer(),
            nullable=True,
        )


def downgrade():
    connection = op.get_bind()
    personal_rows = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_transactions_v2 "
        "WHERE family_id IS NULL OR period_id IS NULL"
    )).scalar_one()
    if personal_rows:
        raise RuntimeError(
            "Cannot downgrade while standalone personal finance transactions exist"
        )
    with op.batch_alter_table("finance_transactions_v2") as batch_op:
        batch_op.alter_column(
            "family_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.alter_column(
            "period_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
