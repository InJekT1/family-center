"""Store profile-scoped English learning progress for cross-device sync.

Revision ID: 0018_v2_english_progress
Revises: 0017_v2_home_items
"""
from alembic import op
import sqlalchemy as sa

revision = "0018_v2_english_progress"
down_revision = "0017_v2_home_items"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "english_progress_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.func.current_timestamp()),
        sa.UniqueConstraint("user_id", name="uq_english_progress_v2_user"),
    )


def downgrade():
    op.drop_table("english_progress_v2")
