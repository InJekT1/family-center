"""Allow standalone users to keep private vehicle profiles, logs and maintenance rules.

Revision ID: 0040_personal_vehicle_records
Revises: 0039_personal_child_measurements
"""
from alembic import op
import sqlalchemy as sa

revision = "0040_personal_vehicle_records"
down_revision = "0039_personal_child_measurements"
branch_labels = None
depends_on = None

TABLES = (
    "vehicle_profiles_v2",
    "vehicle_logs_v2",
    "vehicle_maintenance_rules_v2",
)


def upgrade():
    for table in TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)


def downgrade():
    connection = op.get_bind()
    for table in TABLES:
        personal_rows = connection.execute(sa.text(
            f"SELECT COUNT(*) FROM {table} WHERE family_id IS NULL"
        )).scalar_one()
        if personal_rows:
            raise RuntimeError(f"Cannot downgrade while standalone personal rows exist in {table}")
    for table in reversed(TABLES):
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
