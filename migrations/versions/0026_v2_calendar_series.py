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
    op.add_column(
        "calendar_events",
        sa.Column("recurrence_root_id", sa.Integer(),
                  sa.ForeignKey("calendar_events.id", ondelete="SET NULL"), nullable=True),
    )
    op.create_index("ix_calendar_events_recurrence_root_id", "calendar_events", ["recurrence_root_id"])


def downgrade():
    op.drop_index("ix_calendar_events_recurrence_root_id", table_name="calendar_events")
    op.drop_column("calendar_events", "recurrence_root_id")
