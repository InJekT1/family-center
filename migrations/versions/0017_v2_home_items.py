"""Add family home inventory and warranty reminders.

Revision ID: 0017_v2_home_items
Revises: 0016_v2_health_records
"""
from alembic import op
import sqlalchemy as sa

revision = "0017_v2_home_items"
down_revision = "0016_v2_health_records"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "home_items_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item_name", sa.String(180), nullable=False),
        sa.Column("category", sa.String(80), nullable=False, server_default=""),
        sa.Column("room", sa.String(80), nullable=False, server_default=""),
        sa.Column("storage_location", sa.String(120), nullable=False, server_default=""),
        sa.Column("brand_model", sa.String(160), nullable=False, server_default=""),
        sa.Column("serial_number", sa.String(160), nullable=False, server_default=""),
        sa.Column("purchase_date", sa.String(10), nullable=False, server_default=""),
        sa.Column("warranty_until", sa.String(10), nullable=False, server_default=""),
        sa.Column("maintenance_date", sa.String(10), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_home_items_v2_family_id", "home_items_v2", ["family_id"])
    op.create_index("ix_home_items_v2_owner_id", "home_items_v2", ["owner_id"])


def downgrade():
    op.drop_index("ix_home_items_v2_owner_id", table_name="home_items_v2")
    op.drop_index("ix_home_items_v2_family_id", table_name="home_items_v2")
    op.drop_table("home_items_v2")
