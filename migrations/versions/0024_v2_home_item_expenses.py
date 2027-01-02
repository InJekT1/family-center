"""Add financial history to home inventory assets.

Revision ID: 0024_v2_home_item_expenses
Revises: 0023_v2_child_measurements
"""
from alembic import op
import sqlalchemy as sa

revision = "0024_v2_home_item_expenses"
down_revision = "0023_v2_child_measurements"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "home_item_expenses_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("home_items_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("expense_type", sa.String(20), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("occurred_on", sa.String(10), nullable=False),
        sa.Column("notes", sa.String(2000), nullable=False, server_default=""),
    )
    op.create_index("ix_home_item_expenses_v2_family_id", "home_item_expenses_v2", ["family_id"])
    op.create_index("ix_home_item_expenses_v2_item_id", "home_item_expenses_v2", ["item_id"])
    op.create_index("ix_home_item_expenses_v2_owner_id", "home_item_expenses_v2", ["owner_id"])


def downgrade():
    op.drop_index("ix_home_item_expenses_v2_owner_id", table_name="home_item_expenses_v2")
    op.drop_index("ix_home_item_expenses_v2_item_id", table_name="home_item_expenses_v2")
    op.drop_index("ix_home_item_expenses_v2_family_id", table_name="home_item_expenses_v2")
    op.drop_table("home_item_expenses_v2")
