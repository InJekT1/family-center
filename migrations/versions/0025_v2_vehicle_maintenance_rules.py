"""Add configurable vehicle maintenance schedules.

Revision ID: 0025_v2_vehicle_maintenance_rules
Revises: 0024_v2_home_item_expenses
"""
from alembic import op
import sqlalchemy as sa

revision = "0025_v2_vehicle_maintenance_rules"
down_revision = "0024_v2_home_item_expenses"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "vehicle_maintenance_rules_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("vehicle_id", sa.Integer(), sa.ForeignKey("vehicle_profiles_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("item_name", sa.String(160), nullable=False),
        sa.Column("interval_km", sa.Integer(), nullable=True),
        sa.Column("interval_months", sa.Integer(), nullable=True),
        sa.Column("last_service_mileage", sa.Integer(), nullable=True),
        sa.Column("last_service_date", sa.String(10), nullable=True),
        sa.Column("notes", sa.String(1000), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_vehicle_maintenance_rules_v2_family_id", "vehicle_maintenance_rules_v2", ["family_id"])
    op.create_index("ix_vehicle_maintenance_rules_v2_vehicle_id", "vehicle_maintenance_rules_v2", ["vehicle_id"])


def downgrade():
    op.drop_index("ix_vehicle_maintenance_rules_v2_vehicle_id", table_name="vehicle_maintenance_rules_v2")
    op.drop_index("ix_vehicle_maintenance_rules_v2_family_id", table_name="vehicle_maintenance_rules_v2")
    op.drop_table("vehicle_maintenance_rules_v2")
