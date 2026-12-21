"""Add task assignees.

Revision ID: 0013_v2_task_assignees
Revises: 0012_v2_task_recurrence
"""
from alembic import op
import sqlalchemy as sa

revision = "0013_v2_task_assignees"
down_revision = "0012_v2_task_recurrence"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "task_assignees",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("task_id", "user_id", name="uq_task_assignee_user"),
    )
    op.create_index("ix_task_assignees_task_id", "task_assignees", ["task_id"])
    op.create_index("ix_task_assignees_user_id", "task_assignees", ["user_id"])


def downgrade():
    op.drop_index("ix_task_assignees_user_id", table_name="task_assignees")
    op.drop_index("ix_task_assignees_task_id", table_name="task_assignees")
    op.drop_table("task_assignees")
