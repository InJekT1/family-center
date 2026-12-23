"""Support multiple vehicles per family and link logs to a vehicle.

Revision ID: 0021_v2_multiple_vehicles
Revises: 0020_v2_family_workflows
"""
from alembic import op
import sqlalchemy as sa

revision = "0021_v2_multiple_vehicles"
down_revision = "0020_v2_family_workflows"
branch_labels = None
depends_on = None

NAMING = {"uq": "uq_%(table_name)s_%(column_0_name)s"}


def upgrade():
    with op.batch_alter_table("vehicle_profiles_v2", naming_convention=NAMING) as batch:
        batch.drop_constraint("uq_vehicle_profiles_v2_family_id", type_="unique")
        batch.create_index("ix_vehicle_profiles_v2_family_id", ["family_id"])
    with op.batch_alter_table("vehicle_logs_v2") as batch:
        batch.add_column(sa.Column("vehicle_id", sa.Integer(), nullable=True))
        batch.create_foreign_key("fk_vehicle_logs_v2_vehicle_id_vehicle_profiles_v2",
            "vehicle_profiles_v2", ["vehicle_id"], ["id"], ondelete="SET NULL")
        batch.create_index("ix_vehicle_logs_v2_vehicle_id", ["vehicle_id"])
    op.execute(sa.text(
        "UPDATE vehicle_logs_v2 SET vehicle_id = "
        "(SELECT id FROM vehicle_profiles_v2 WHERE vehicle_profiles_v2.family_id = vehicle_logs_v2.family_id "
        "ORDER BY id LIMIT 1) WHERE vehicle_id IS NULL"
    ))


def downgrade():
    with op.batch_alter_table("vehicle_logs_v2") as batch:
        batch.drop_index("ix_vehicle_logs_v2_vehicle_id")
        batch.drop_constraint("fk_vehicle_logs_v2_vehicle_id_vehicle_profiles_v2", type_="foreignkey")
        batch.drop_column("vehicle_id")
    with op.batch_alter_table("vehicle_profiles_v2", naming_convention=NAMING) as batch:
        batch.drop_index("ix_vehicle_profiles_v2_family_id")
        batch.create_unique_constraint("uq_vehicle_profiles_v2_family_id", ["family_id"])
