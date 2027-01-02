"""Allow standalone users to keep private medication courses and dose history.

Revision ID: 0041_personal_medication_courses
Revises: 0040_personal_vehicle_records
"""
from alembic import op
import sqlalchemy as sa

revision = "0041_personal_medication_courses"
down_revision = "0040_personal_vehicle_records"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("medication_courses_v2", "medication_doses_v2"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)


def downgrade():
    connection = op.get_bind()
    for table in ("medication_courses_v2", "medication_doses_v2"):
        personal_rows = connection.execute(sa.text(
            f"SELECT COUNT(*) FROM {table} WHERE family_id IS NULL"
        )).scalar_one()
        if personal_rows:
            raise RuntimeError(f"Cannot downgrade while standalone personal rows exist in {table}")
    for table in ("medication_doses_v2", "medication_courses_v2"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
