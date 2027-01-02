"""Merge recipe category and personal finance migration heads.

Revision ID: 0032_merge_recipe_categories_finance
Revises: 0031_v2_recipe_categories, 0031_v2_personal_finance_accounts
"""
revision = "0032_merge_recipe_categories_finance"
down_revision = ("0031_v2_recipe_categories", "0031_v2_personal_finance_accounts")
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
