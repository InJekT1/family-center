"""Add task parent relationship for one-level subtasks.

Revision ID: 0011_v2_task_hierarchy
Revises: 0010_v2_task_archive
"""
from alembic import op
import sqlalchemy as sa

revision = "0011_v2_task_hierarchy"
down_revision = "0010_v2_task_archive"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("tasks", sa.Column("parent_task_id", sa.Integer(), nullable=True))
    op.create_foreign_key("fk_tasks_parent_task_id_tasks", "tasks", "tasks",
                          ["parent_task_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_tasks_parent_task_id", "tasks", ["parent_task_id"])


def downgrade():
    op.drop_index("ix_tasks_parent_task_id", table_name="tasks")
    op.drop_constraint("fk_tasks_parent_task_id_tasks", "tasks", type_="foreignkey")
    op.drop_column("tasks", "parent_task_id")
