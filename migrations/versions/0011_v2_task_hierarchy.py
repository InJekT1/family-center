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
    # A previous app build may have created this nullable column before Alembic
    # recorded revision 0011. Reconcile the schema instead of failing startup.
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("tasks")}
    if "parent_task_id" not in columns:
        op.add_column("tasks", sa.Column("parent_task_id", sa.Integer(), nullable=True))

    inspector = sa.inspect(op.get_bind())
    foreign_keys = inspector.get_foreign_keys("tasks")
    has_parent_fk = any(
        fk.get("constrained_columns") == ["parent_task_id"]
        and fk.get("referred_table") == "tasks"
        and fk.get("referred_columns") == ["id"]
        for fk in foreign_keys
    )
    if not has_parent_fk:
        with op.batch_alter_table("tasks") as batch_op:
            batch_op.create_foreign_key(
                "fk_tasks_parent_task_id_tasks",
                "tasks",
                ["parent_task_id"],
                ["id"],
                ondelete="SET NULL",
            )

    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes("tasks")}
    if "ix_tasks_parent_task_id" not in indexes:
        op.create_index("ix_tasks_parent_task_id", "tasks", ["parent_task_id"])


def downgrade():
    inspector = sa.inspect(op.get_bind())
    indexes = {index["name"] for index in inspector.get_indexes("tasks")}
    if "ix_tasks_parent_task_id" in indexes:
        op.drop_index("ix_tasks_parent_task_id", table_name="tasks")

    foreign_keys = inspector.get_foreign_keys("tasks")
    has_parent_fk = any(
        fk.get("constrained_columns") == ["parent_task_id"]
        and fk.get("referred_table") == "tasks"
        for fk in foreign_keys
    )
    columns = {column["name"] for column in inspector.get_columns("tasks")}
    if has_parent_fk or "parent_task_id" in columns:
        with op.batch_alter_table("tasks") as batch_op:
            if has_parent_fk:
                batch_op.drop_constraint("fk_tasks_parent_task_id_tasks", type_="foreignkey")
            if "parent_task_id" in columns:
                batch_op.drop_column("parent_task_id")
