"""Add family-scoped health records.

Revision ID: 0016_v2_health_records
Revises: 0015_v2_legacy_record_map
"""
from alembic import op
import sqlalchemy as sa

revision = "0016_v2_health_records"
down_revision = "0015_v2_legacy_record_map"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "health_records_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_name", sa.String(120), nullable=False),
        sa.Column("record_type", sa.String(24), nullable=False, server_default="note"),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("details", sa.Text(), nullable=False, server_default=""),
        sa.Column("event_date", sa.String(10), nullable=False, server_default=""),
        sa.Column("reminder_date", sa.String(10), nullable=False, server_default=""),
        sa.Column("status", sa.String(20), nullable=False, server_default="planned"),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_health_records_v2_family_id", "health_records_v2", ["family_id"])
    op.create_index("ix_health_records_v2_owner_id", "health_records_v2", ["owner_id"])


def downgrade():
    op.drop_index("ix_health_records_v2_owner_id", table_name="health_records_v2")
    op.drop_index("ix_health_records_v2_family_id", table_name="health_records_v2")
    op.drop_table("health_records_v2")
