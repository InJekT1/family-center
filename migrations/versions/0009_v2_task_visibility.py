"""Add task visibility scope for private and shared family tasks.

Revision ID: 0009_v2_task_visibility
Revises: 0008_v2_calendar_reminders
"""
from alembic import op
import sqlalchemy as sa

revision = "0009_v2_task_visibility"
down_revision = "0008_v2_calendar_reminders"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("tasks", sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_index("ix_tasks_is_shared", "tasks", ["is_shared"])


def downgrade():
    op.drop_index("ix_tasks_is_shared", table_name="tasks")
    op.drop_column("tasks", "is_shared")
