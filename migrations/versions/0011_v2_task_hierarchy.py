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


def _ensure_foundation_tables():
    """Repair preview databases created before the standalone foundation migration."""
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "families" not in tables:
        op.create_table(
            "families",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(160), nullable=False, server_default="Наша семья"),
            sa.Column("invite_code", sa.String(80), nullable=False),
            sa.Column("current_period", sa.String(32), nullable=False, server_default=""),
            sa.Column("budget_close_day", sa.Integer(), nullable=False, server_default="9"),
            sa.Column("food_fund_budget", sa.Float(), nullable=False, server_default="0"),
            sa.Column("food_fund_spent", sa.Float(), nullable=False, server_default="0"),
            sa.Column("household_fund_budget", sa.Float(), nullable=False, server_default="0"),
            sa.Column("household_fund_spent", sa.Float(), nullable=False, server_default="0"),
            sa.UniqueConstraint("invite_code", name="uq_families_invite_code"),
        )
        op.create_index("ix_families_invite_code", "families", ["invite_code"], unique=True)

    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "users" not in tables:
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("username", sa.String(120), nullable=False),
            sa.Column("display_name", sa.String(160), nullable=False, server_default=""),
            sa.Column("hashed_password", sa.String(255), nullable=False),
            sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id"), nullable=True),
            sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("role", sa.String(32), nullable=False, server_default="close_circle"),
            sa.Column("birth_date", sa.String(10), nullable=False, server_default=""),
            sa.Column("gender", sa.String(1), nullable=False, server_default="M"),
            sa.Column("theme", sa.String(12), nullable=False, server_default="dark"),
            sa.Column("show_budget", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_shopping", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_tasks", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_auto", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_english", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_chat", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_health", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_recipes", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_bdays", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("show_storage", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("last_seen", sa.DateTime(), nullable=True),
            sa.Column("push_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("mute_until", sa.DateTime(), nullable=True),
            sa.Column("show_statuses", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("salary_day", sa.Integer(), nullable=True),
            sa.UniqueConstraint("username", name="uq_users_username"),
        )
        op.create_index("ix_users_username", "users", ["username"], unique=True)
        op.create_index("ix_users_family_id", "users", ["family_id"])


def upgrade():
    _ensure_foundation_tables()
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
