"""Add task archive flag.

Revision ID: 0010_v2_task_archive
Revises: 0009_v2_task_visibility
"""
from alembic import op
import sqlalchemy as sa

revision = "0010_v2_task_archive"
down_revision = "0009_v2_task_visibility"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("tasks", sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_tasks_is_archived", "tasks", ["is_archived"])


def downgrade():
    op.drop_index("ix_tasks_is_archived", table_name="tasks")
    op.drop_column("tasks", "is_archived")
