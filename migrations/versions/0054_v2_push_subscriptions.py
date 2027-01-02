"""Create isolated V2 Web Push subscription storage.

Revision ID: 0054_v2_push_subscriptions
Revises: 0053_merge_personal_finance_workspace_heads
"""
from alembic import op
import sqlalchemy as sa

revision = "0054_v2_push_subscriptions"
down_revision = "0053_merge_personal_finance_workspace_heads"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "push_subscriptions_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("endpoint", sa.String(2048), nullable=False),
        sa.Column("p256dh", sa.String(512), nullable=False),
        sa.Column("auth", sa.String(512), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("user_id", "endpoint", name="uq_push_subscription_v2_user_endpoint"),
    )
    op.create_index("ix_push_subscriptions_v2_user_id", "push_subscriptions_v2", ["user_id"])


def downgrade():
    op.drop_index("ix_push_subscriptions_v2_user_id", table_name="push_subscriptions_v2")
    op.drop_table("push_subscriptions_v2")
