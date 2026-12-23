"""Track recurring calendar event series and preserve completed occurrences.

Revision ID: 0026_v2_calendar_series
Revises: 0025_v2_vehicle_maintenance_rules
"""
from alembic import op
import sqlalchemy as sa

revision = "0026_v2_calendar_series"
down_revision = "0025_v2_vehicle_maintenance_rules"
branch_labels = None
depends_on = None


def upgrade():
    # Batch mode is required for SQLite staging rehearsals because adding a
    # foreign-key constraint with ALTER TABLE is not supported there.
    with op.batch_alter_table("calendar_events", recreate="auto") as batch_op:
        batch_op.add_column(sa.Column("recurrence_root_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_calendar_events_recurrence_root_id",
            "calendar_events",
            ["recurrence_root_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_index("ix_calendar_events_recurrence_root_id", ["recurrence_root_id"])


def downgrade():
    with op.batch_alter_table("calendar_events", recreate="auto") as batch_op:
        batch_op.drop_index("ix_calendar_events_recurrence_root_id")
        batch_op.drop_constraint("fk_calendar_events_recurrence_root_id", type_="foreignkey")
        batch_op.drop_column("recurrence_root_id")
