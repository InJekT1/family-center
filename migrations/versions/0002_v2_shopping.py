"""Add family-scoped v2 shopping items.

Revision ID: 0002_v2_shopping
Revises: 0001_v2_core
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_v2_shopping"
down_revision = "0001_v2_core"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "shopping_items_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("quantity", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("store_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_purchased", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("purchased_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_shopping_items_v2_family_id", "shopping_items_v2", ["family_id"])
    op.create_index("ix_shopping_items_v2_created_by", "shopping_items_v2", ["created_by"])
    op.create_index(
        "ix_shopping_items_v2_family_purchased",
        "shopping_items_v2",
        ["family_id", "is_purchased"],
    )
    op.create_index(
        "ix_shopping_items_v2_family_created",
        "shopping_items_v2",
        ["family_id", "created_at"],
    )


def downgrade():
    op.drop_index("ix_shopping_items_v2_family_created", table_name="shopping_items_v2")
    op.drop_index("ix_shopping_items_v2_family_purchased", table_name="shopping_items_v2")
    op.drop_index("ix_shopping_items_v2_created_by", table_name="shopping_items_v2")
    op.drop_index("ix_shopping_items_v2_family_id", table_name="shopping_items_v2")
    op.drop_table("shopping_items_v2")
