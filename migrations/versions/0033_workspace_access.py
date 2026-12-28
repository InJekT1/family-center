"""Create granular owner-workspace access control.

Revision ID: 0033_workspace_access
Revises: 0032_merge_recipe_categories_finance
"""
from alembic import op
import sqlalchemy as sa

revision = "0033_workspace_access"
down_revision = "0032_merge_recipe_categories_finance"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "workspace_access_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("can_shopping", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_recipes", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_finance", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_tasks", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_auto", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_home", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_health", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("can_chat", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("invited_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("owner_id", "member_id", name="uq_workspace_access_v2_owner_member"),
        sa.CheckConstraint("owner_id <> member_id", name="ck_workspace_access_v2_not_self"),
    )
    op.create_index("ix_workspace_access_v2_owner_id", "workspace_access_v2", ["owner_id"])
    op.create_index("ix_workspace_access_v2_member_id", "workspace_access_v2", ["member_id"])
    op.create_index("ix_workspace_access_v2_is_active", "workspace_access_v2", ["is_active"])


def downgrade():
    op.drop_index("ix_workspace_access_v2_is_active", table_name="workspace_access_v2")
    op.drop_index("ix_workspace_access_v2_member_id", table_name="workspace_access_v2")
    op.drop_index("ix_workspace_access_v2_owner_id", table_name="workspace_access_v2")
    op.drop_table("workspace_access_v2")
