"""Link vehicle expenses to the family finance ledger.

Revision ID: 0022_v2_vehicle_budget_link
Revises: 0021_v2_multiple_vehicles
"""
from alembic import op
import sqlalchemy as sa

revision = "0022_v2_vehicle_budget_link"
down_revision = "0021_v2_multiple_vehicles"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("vehicle_logs_v2") as batch:
        batch.add_column(sa.Column("finance_transaction_id", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("is_budgeted", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch.create_foreign_key(
            "fk_vehicle_logs_v2_finance_transaction_id_finance_transactions_v2",
            "finance_transactions_v2", ["finance_transaction_id"], ["id"], ondelete="SET NULL",
        )
        batch.create_index("ix_vehicle_logs_v2_finance_transaction_id", ["finance_transaction_id"])


def downgrade():
    with op.batch_alter_table("vehicle_logs_v2") as batch:
        batch.drop_index("ix_vehicle_logs_v2_finance_transaction_id")
        batch.drop_constraint("fk_vehicle_logs_v2_finance_transaction_id_finance_transactions_v2", type_="foreignkey")
        batch.drop_column("is_budgeted")
        batch.drop_column("finance_transaction_id")
