"""Snapshot purchased item details inside each shopping receipt.

Revision ID: 0028_v2_shopping_receipt_lines
Revises: 0027_v2_shopping_receipts
"""
from alembic import op
import sqlalchemy as sa

revision = "0028_v2_shopping_receipt_lines"
down_revision = "0027_v2_shopping_receipts"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "shopping_receipt_lines_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("receipt_id", sa.Integer(), sa.ForeignKey("shopping_receipts_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_item_id", sa.Integer(), sa.ForeignKey("shopping_items_v2.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("quantity", sa.String(60), nullable=False, server_default=""),
        sa.Column("store_name", sa.String(100), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index("ix_shopping_receipt_lines_v2_receipt_id", "shopping_receipt_lines_v2", ["receipt_id"])
    op.create_index("ix_shopping_receipt_lines_v2_receipt", "shopping_receipt_lines_v2", ["receipt_id"])


def downgrade():
    op.drop_index("ix_shopping_receipt_lines_v2_receipt", table_name="shopping_receipt_lines_v2")
    op.drop_index("ix_shopping_receipt_lines_v2_receipt_id", table_name="shopping_receipt_lines_v2")
    op.drop_table("shopping_receipt_lines_v2")
