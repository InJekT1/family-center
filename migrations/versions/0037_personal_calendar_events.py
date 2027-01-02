"""Allow standalone users to keep private calendar events.

Revision ID: 0037_personal_calendar_events
Revises: 0036_personal_tasks
"""
from alembic import op
import sqlalchemy as sa

revision = "0037_personal_calendar_events"
down_revision = "0036_personal_tasks"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("calendar_events") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)


def downgrade():
    connection = op.get_bind()
    personal_rows = connection.execute(sa.text(
        "SELECT COUNT(*) FROM calendar_events WHERE family_id IS NULL"
    )).scalar_one()
    if personal_rows:
        raise RuntimeError("Cannot downgrade while standalone personal calendar events exist")
    with op.batch_alter_table("calendar_events") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
