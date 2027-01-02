"""Extend V2 calendar events with recurrence and visibility.

Revision ID: 0008_v2_calendar_reminders
Revises: 0007_v2_birthdays
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_v2_calendar_reminders"
down_revision = "0007_v2_birthdays"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("calendar_events", sa.Column("repeat_interval", sa.String(12), nullable=False, server_default="once"))
    op.add_column("calendar_events", sa.Column("custom_next_at", sa.DateTime(), nullable=True))
    op.add_column("calendar_events", sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("calendar_events", sa.Column("allowed_users", sa.String(500), nullable=False, server_default=""))
    op.add_column("calendar_events", sa.Column("is_completed", sa.Boolean(), nullable=False, server_default=sa.false()))


def downgrade():
    op.drop_column("calendar_events", "is_completed")
    op.drop_column("calendar_events", "allowed_users")
    op.drop_column("calendar_events", "is_shared")
    op.drop_column("calendar_events", "custom_next_at")
    op.drop_column("calendar_events", "repeat_interval")
