"""Add task recurrence fields.

Revision ID: 0012_v2_task_recurrence
Revises: 0011_v2_task_hierarchy
"""
from alembic import op
import sqlalchemy as sa

revision = "0012_v2_task_recurrence"
down_revision = "0011_v2_task_hierarchy"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("tasks", sa.Column("repeat_interval", sa.String(length=12),
                                     nullable=False, server_default="once"))
    op.add_column("tasks", sa.Column("custom_next_at", sa.DateTime(), nullable=True))
    op.add_column("tasks", sa.Column("recurrence_root_id", sa.Integer(), nullable=True))
    with op.batch_alter_table("tasks") as batch_op:
        batch_op.create_foreign_key(
            "fk_tasks_recurrence_root_id_tasks",
            "tasks",
            ["recurrence_root_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_index("ix_tasks_recurrence_root_id", "tasks", ["recurrence_root_id"])


def downgrade():
    op.drop_index("ix_tasks_recurrence_root_id", table_name="tasks")
    with op.batch_alter_table("tasks") as batch_op:
        batch_op.drop_constraint("fk_tasks_recurrence_root_id_tasks", type_="foreignkey")
        batch_op.drop_column("recurrence_root_id")
        batch_op.drop_column("custom_next_at")
        batch_op.drop_column("repeat_interval")
