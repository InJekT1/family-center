"""Merge the personal finance and workspace ownership migration heads.

Revision ID: 0053_merge_personal_finance_workspace_heads
Revises: 0052_finance_category_authorship, 0050_personal_mandatory_payments

Both migration lines are required: one adds personal transfer/income schedules,
birthdays and category authorship; the other adds personal mandatory payments.
"""
revision = "0053_merge_personal_finance_workspace_heads"
down_revision = (
    "0052_finance_category_authorship",
    "0050_personal_mandatory_payments",
)
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
