"""Create the V2 foundation tables when deploying to an empty database.

Revision ID: 0000_v2_foundation
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0000_v2_foundation"
down_revision = None
branch_labels = None
depends_on = None


def _tables():
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade():
    # The V2 database is intentionally independent from the legacy database.
    # Older preview attempts may already have created one or both tables.
    tables = _tables()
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

    tables = _tables()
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


def downgrade():
    # Keep foundation tables: they may predate this migration in preview DBs
    # and are also the stable parent tables for the remaining V2 schema.
    pass
