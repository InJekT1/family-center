"""Create isolated V2 birthday records.

Revision ID: 0007_v2_birthdays
Revises: 0006_v2_finance_audit
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_v2_birthdays"
down_revision = "0006_v2_finance_audit"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "birthdays_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("person_name", sa.String(length=120), nullable=False),
        sa.Column("birth_date", sa.String(length=10), nullable=False),
        sa.Column("gift_ideas", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_index("ix_birthdays_v2_family_id", "birthdays_v2", ["family_id"])
    op.create_index("ix_birthdays_v2_owner_id", "birthdays_v2", ["owner_id"])


def downgrade():
    op.drop_index("ix_birthdays_v2_owner_id", table_name="birthdays_v2")
    op.drop_index("ix_birthdays_v2_family_id", table_name="birthdays_v2")
    op.drop_table("birthdays_v2")
