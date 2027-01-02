"""Merge the independent finance-history and workspace-scope migration heads.

Revision ID: 0047_merge_finance_workspace_heads
Revises: 0046_finance_legacy_period_snapshots, 0046_workspace_chat_scope

This is a graph-only merge. It performs no DDL or data mutation.
"""
revision = "0047_merge_finance_workspace_heads"
down_revision = (
    "0046_finance_legacy_period_snapshots",
    "0046_workspace_chat_scope",
)
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
