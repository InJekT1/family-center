"""Persist family and personal recipe category references.

Revision ID: 0031_v2_recipe_categories
Revises: 0030_v2_personal_meal_plans
"""
from alembic import op
import sqlalchemy as sa

revision = "0031_v2_recipe_categories"
down_revision = "0030_v2_personal_meal_plans"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "recipe_categories_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_recipe_categories_v2_family_id", "recipe_categories_v2", ["family_id"])
    op.create_index("ix_recipe_categories_v2_owner_id", "recipe_categories_v2", ["owner_id"])
    op.create_index(
        "uq_recipe_categories_v2_family_name", "recipe_categories_v2", ["family_id", "name"],
        unique=True, sqlite_where=sa.text("family_id IS NOT NULL"),
        postgresql_where=sa.text("family_id IS NOT NULL"),
    )
    op.create_index(
        "uq_recipe_categories_v2_personal_name", "recipe_categories_v2", ["owner_id", "name"],
        unique=True, sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    op.drop_index("uq_recipe_categories_v2_personal_name", table_name="recipe_categories_v2")
    op.drop_index("uq_recipe_categories_v2_family_name", table_name="recipe_categories_v2")
    op.drop_index("ix_recipe_categories_v2_owner_id", table_name="recipe_categories_v2")
    op.drop_index("ix_recipe_categories_v2_family_id", table_name="recipe_categories_v2")
    op.drop_table("recipe_categories_v2")
