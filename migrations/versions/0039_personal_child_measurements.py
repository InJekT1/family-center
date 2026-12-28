"""Allow standalone users to keep private child growth measurements.

Revision ID: 0039_personal_child_measurements
Revises: 0038_personal_home_items
"""
from alembic import op
import sqlalchemy as sa

revision = "0039_personal_child_measurements"
down_revision = "0038_personal_home_items"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("child_measurements_v2") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)


def downgrade():
    connection = op.get_bind()
    personal_rows = connection.execute(sa.text(
        "SELECT COUNT(*) FROM child_measurements_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_rows:
        raise RuntimeError("Cannot downgrade while standalone personal measurements exist")
    with op.batch_alter_table("child_measurements_v2") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
