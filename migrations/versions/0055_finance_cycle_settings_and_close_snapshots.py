"""Persist finance cycle configuration and period-close allocations."""
from alembic import op
import sqlalchemy as sa

revision = "0055_finance_cycle_settings_and_close_snapshots"
down_revision = "0054_v2_push_subscriptions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "finance_cycle_settings_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=True),
        sa.Column("workspace_owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("close_day", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("cycle_mode", sa.String(24), nullable=False, server_default="salary_overlap"),
        sa.CheckConstraint("close_day BETWEEN 1 AND 28", name="ck_finance_cycle_settings_close_day_v2"),
        sa.CheckConstraint("cycle_mode IN ('salary_overlap', 'calendar_shift')", name="ck_finance_cycle_settings_mode_v2"),
    )
    op.create_index("ix_finance_cycle_settings_v2_family_id", "finance_cycle_settings_v2", ["family_id"])
    op.create_index("ix_finance_cycle_settings_v2_workspace_owner_id", "finance_cycle_settings_v2", ["workspace_owner_id"])
    op.create_index("uq_finance_cycle_settings_v2_family", "finance_cycle_settings_v2", ["family_id"], unique=True,
                    sqlite_where=sa.text("family_id IS NOT NULL"), postgresql_where=sa.text("family_id IS NOT NULL"))
    op.create_index("uq_finance_cycle_settings_v2_workspace", "finance_cycle_settings_v2", ["workspace_owner_id"], unique=True,
                    sqlite_where=sa.text("family_id IS NULL"), postgresql_where=sa.text("family_id IS NULL"))

    op.create_table(
        "finance_period_close_snapshots_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("period_id", sa.Integer(), sa.ForeignKey("finance_periods_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=True),
        sa.Column("workspace_owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("closed_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("allocation_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_finance_period_close_snapshots_v2_period_id", "finance_period_close_snapshots_v2", ["period_id"], unique=True)
    op.create_index("ix_finance_period_close_snapshots_v2_family_id", "finance_period_close_snapshots_v2", ["family_id"])
    op.create_index("ix_finance_period_close_snapshots_v2_workspace_owner_id", "finance_period_close_snapshots_v2", ["workspace_owner_id"])


def downgrade():
    op.drop_index("ix_finance_period_close_snapshots_v2_workspace_owner_id", table_name="finance_period_close_snapshots_v2")
    op.drop_index("ix_finance_period_close_snapshots_v2_family_id", table_name="finance_period_close_snapshots_v2")
    op.drop_index("ix_finance_period_close_snapshots_v2_period_id", table_name="finance_period_close_snapshots_v2")
    op.drop_table("finance_period_close_snapshots_v2")
    op.drop_index("uq_finance_cycle_settings_v2_workspace", table_name="finance_cycle_settings_v2")
    op.drop_index("uq_finance_cycle_settings_v2_family", table_name="finance_cycle_settings_v2")
    op.drop_index("ix_finance_cycle_settings_v2_workspace_owner_id", table_name="finance_cycle_settings_v2")
    op.drop_index("ix_finance_cycle_settings_v2_family_id", table_name="finance_cycle_settings_v2")
    op.drop_table("finance_cycle_settings_v2")
