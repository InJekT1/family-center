"""Add stable provenance mapping for legacy V2 records.

Revision ID: 0015_v2_legacy_record_map
Revises: 0014_v2_finance_account_transfers
"""
from alembic import op
import sqlalchemy as sa

revision = "0015_v2_legacy_record_map"
down_revision = "0014_v2_finance_account_transfers"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "legacy_record_maps_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_system", sa.String(80), nullable=False),
        sa.Column("source_table", sa.String(80), nullable=False),
        sa.Column("source_id", sa.String(128), nullable=False),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("destination_table", sa.String(100), nullable=False),
        sa.Column("destination_id", sa.Integer(), nullable=False),
        sa.Column("source_fingerprint", sa.String(64), nullable=False),
        sa.Column("mapped_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "source_system", "source_table", "source_id",
            name="uq_legacy_record_map_v2_source",
        ),
        sa.UniqueConstraint(
            "destination_table", "destination_id",
            name="uq_legacy_record_map_v2_destination",
        ),
    )
    op.create_index(
        "ix_legacy_record_maps_v2_family_id",
        "legacy_record_maps_v2", ["family_id"],
    )


def downgrade():
    op.drop_index("ix_legacy_record_maps_v2_family_id", table_name="legacy_record_maps_v2")
    op.drop_table("legacy_record_maps_v2")
