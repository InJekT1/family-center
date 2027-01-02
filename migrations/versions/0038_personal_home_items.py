"""Allow standalone users to keep private home inventory and expenses.

Revision ID: 0038_personal_home_items
Revises: 0037_personal_calendar_events
"""
from alembic import op
import sqlalchemy as sa

revision = "0038_personal_home_items"
down_revision = "0037_personal_calendar_events"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("home_items_v2", "home_item_expenses_v2"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)


def downgrade():
    connection = op.get_bind()
    for table in ("home_items_v2", "home_item_expenses_v2"):
        personal_rows = connection.execute(sa.text(
            f"SELECT COUNT(*) FROM {table} WHERE family_id IS NULL"
        )).scalar_one()
        if personal_rows:
            raise RuntimeError(f"Cannot downgrade while standalone personal rows exist in {table}")
    for table in ("home_item_expenses_v2", "home_items_v2"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
