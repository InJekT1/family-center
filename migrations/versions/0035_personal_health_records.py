"""Allow standalone users to store private health records.

Revision ID: 0035_personal_health_records
Revises: 0034_personal_finance_transactions
"""
from alembic import op
import sqlalchemy as sa

revision = "0035_personal_health_records"
down_revision = "0034_personal_finance_transactions"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("health_records_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )


def downgrade():
    connection = op.get_bind()
    personal_rows = connection.execute(sa.text(
        "SELECT COUNT(*) FROM health_records_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_rows:
        raise RuntimeError(
            "Cannot downgrade while standalone personal health records exist"
        )
    with op.batch_alter_table("health_records_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=False
        )
