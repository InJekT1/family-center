"""Retain inactive legacy period-close undo payloads for audit.

Revision ID: 0046_finance_legacy_period_snapshots
Revises: 0045_finance_account_legacy_metadata
"""
from alembic import op
import sqlalchemy as sa

revision = "0046_finance_legacy_period_snapshots"
down_revision = "0045_finance_account_legacy_metadata"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "finance_legacy_period_snapshots_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_period_label", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("next_period_label", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_finance_legacy_period_snapshots_v2_family_id", "finance_legacy_period_snapshots_v2", ["family_id"])
    op.create_index("ix_finance_legacy_period_snapshots_v2_is_active", "finance_legacy_period_snapshots_v2", ["is_active"])


def downgrade():
    op.drop_index("ix_finance_legacy_period_snapshots_v2_is_active", table_name="finance_legacy_period_snapshots_v2")
    op.drop_index("ix_finance_legacy_period_snapshots_v2_family_id", table_name="finance_legacy_period_snapshots_v2")
    op.drop_table("finance_legacy_period_snapshots_v2")
