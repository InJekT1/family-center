"""Persist shopping receipts and link purchased items to their receipt.

Revision ID: 0027_v2_shopping_receipts
Revises: 0026_v2_calendar_series
"""
from alembic import op
import sqlalchemy as sa

revision = "0027_v2_shopping_receipts"
down_revision = "0026_v2_calendar_series"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "shopping_receipts_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("store_name", sa.String(100), nullable=False, server_default=""),
        sa.Column("total", sa.Float(), nullable=False),
        sa.Column("finance_transaction_id", sa.Integer(), sa.ForeignKey("finance_transactions_v2.id", ondelete="SET NULL"), nullable=True, unique=True),
        sa.Column("purchased_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_shopping_receipts_v2_family_id", "shopping_receipts_v2", ["family_id"])
    op.create_index("ix_shopping_receipts_v2_created_by", "shopping_receipts_v2", ["created_by"])
    op.create_index("ix_shopping_receipts_v2_purchased_at", "shopping_receipts_v2", ["purchased_at"])
    op.create_index("ix_shopping_receipts_v2_family_purchased", "shopping_receipts_v2", ["family_id", "purchased_at"])
    with op.batch_alter_table("shopping_items_v2", recreate="auto") as batch_op:
        batch_op.add_column(sa.Column("receipt_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_shopping_items_v2_receipt_id", "shopping_receipts_v2",
            ["receipt_id"], ["id"], ondelete="SET NULL",
        )
        batch_op.create_index("ix_shopping_items_v2_receipt_id", ["receipt_id"])


def downgrade():
    with op.batch_alter_table("shopping_items_v2", recreate="auto") as batch_op:
        batch_op.drop_index("ix_shopping_items_v2_receipt_id")
        batch_op.drop_constraint("fk_shopping_items_v2_receipt_id", type_="foreignkey")
        batch_op.drop_column("receipt_id")
    op.drop_index("ix_shopping_receipts_v2_family_purchased", table_name="shopping_receipts_v2")
    op.drop_index("ix_shopping_receipts_v2_purchased_at", table_name="shopping_receipts_v2")
    op.drop_index("ix_shopping_receipts_v2_created_by", table_name="shopping_receipts_v2")
    op.drop_index("ix_shopping_receipts_v2_family_id", table_name="shopping_receipts_v2")
    op.drop_table("shopping_receipts_v2")
