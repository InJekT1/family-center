"""Add structured family growth measurements.

Revision ID: 0023_v2_child_measurements
Revises: 0022_v2_vehicle_budget_link
"""
from alembic import op
import sqlalchemy as sa

revision = "0023_v2_child_measurements"
down_revision = "0022_v2_vehicle_budget_link"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "child_measurements_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_name", sa.String(120), nullable=False),
        sa.Column("measured_on", sa.String(10), nullable=False),
        sa.Column("height_cm", sa.Float(), nullable=True),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("notes", sa.String(500), nullable=False, server_default=""),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_child_measurements_v2_family_id", "child_measurements_v2", ["family_id"])
    op.create_index("ix_child_measurements_v2_owner_id", "child_measurements_v2", ["owner_id"])
    op.create_index("ix_child_measurements_v2_measured_on", "child_measurements_v2", ["measured_on"])


def downgrade():
    op.drop_index("ix_child_measurements_v2_measured_on", table_name="child_measurements_v2")
    op.drop_index("ix_child_measurements_v2_owner_id", table_name="child_measurements_v2")
    op.drop_index("ix_child_measurements_v2_family_id", table_name="child_measurements_v2")
    op.drop_table("child_measurements_v2")
