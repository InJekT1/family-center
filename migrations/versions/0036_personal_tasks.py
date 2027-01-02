"""Allow standalone users to keep private tasks.

Revision ID: 0036_personal_tasks
Revises: 0035_personal_health_records
"""
from alembic import op
import sqlalchemy as sa

revision = "0036_personal_tasks"
down_revision = "0035_personal_health_records"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("tasks") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)


def downgrade():
    connection = op.get_bind()
    personal_rows = connection.execute(sa.text(
        "SELECT COUNT(*) FROM tasks WHERE family_id IS NULL"
    )).scalar_one()
    if personal_rows:
        raise RuntimeError("Cannot downgrade while standalone personal tasks exist")
    with op.batch_alter_table("tasks") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
