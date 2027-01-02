"""Add immutable-at-close finance period snapshots.

Revision ID: 0019_v2_finance_close_snapshot
Revises: 0018_v2_english_progress
"""
from alembic import op
import sqlalchemy as sa

revision = "0019_v2_finance_close_snapshot"
down_revision = "0018_v2_english_progress"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("finance_periods_v2", sa.Column("close_snapshot_json", sa.Text(), nullable=True))


def downgrade():
    op.drop_column("finance_periods_v2", "close_snapshot_json")
