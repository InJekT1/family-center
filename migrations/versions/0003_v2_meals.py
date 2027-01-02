"""Add v2 recipes and weekly/date-specific meal plans.

Revision ID: 0003_v2_meals
Revises: 0002_v2_shopping
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_v2_meals"
down_revision = "0002_v2_shopping"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "recipes_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Другое"),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("ingredients", sa.Text(), nullable=False),
        sa.Column("instructions", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_recipes_v2_family_id", "recipes_v2", ["family_id"])
    op.create_index("ix_recipes_v2_owner_id", "recipes_v2", ["owner_id"])
    op.create_index("ix_recipes_v2_family_category", "recipes_v2", ["family_id", "category"])
    op.create_index("ix_recipes_v2_family_owner", "recipes_v2", ["family_id", "owner_id"])

    op.create_table(
        "weekly_meal_plans_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("day_index", sa.Integer(), nullable=False),
        sa.Column("meal_type", sa.String(length=16), nullable=False),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes_v2.id", ondelete="SET NULL"), nullable=True),
        sa.Column("custom_title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "day_index", "meal_type", name="uq_weekly_meal_v2_slot"),
    )
    op.create_index("ix_weekly_meal_plans_v2_family_id", "weekly_meal_plans_v2", ["family_id"])
    op.create_index("ix_weekly_meal_plans_v2_family_day", "weekly_meal_plans_v2", ["family_id", "day_index"])

    op.create_table(
        "dated_meal_plans_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("meal_type", sa.String(length=16), nullable=False, server_default="dinner"),
        sa.Column("recipe_id", sa.Integer(), sa.ForeignKey("recipes_v2.id", ondelete="SET NULL"), nullable=True),
        sa.Column("custom_title", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint("family_id", "plan_date", "meal_type", name="uq_dated_meal_v2_slot"),
    )
    op.create_index("ix_dated_meal_plans_v2_family_id", "dated_meal_plans_v2", ["family_id"])
    op.create_index("ix_dated_meal_plans_v2_plan_date", "dated_meal_plans_v2", ["plan_date"])
    op.create_index("ix_dated_meal_plans_v2_family_date", "dated_meal_plans_v2", ["family_id", "plan_date"])


def downgrade():
    op.drop_index("ix_dated_meal_plans_v2_family_date", table_name="dated_meal_plans_v2")
    op.drop_index("ix_dated_meal_plans_v2_plan_date", table_name="dated_meal_plans_v2")
    op.drop_index("ix_dated_meal_plans_v2_family_id", table_name="dated_meal_plans_v2")
    op.drop_table("dated_meal_plans_v2")
    op.drop_index("ix_weekly_meal_plans_v2_family_day", table_name="weekly_meal_plans_v2")
    op.drop_index("ix_weekly_meal_plans_v2_family_id", table_name="weekly_meal_plans_v2")
    op.drop_table("weekly_meal_plans_v2")
    op.drop_index("ix_recipes_v2_family_owner", table_name="recipes_v2")
    op.drop_index("ix_recipes_v2_family_category", table_name="recipes_v2")
    op.drop_index("ix_recipes_v2_owner_id", table_name="recipes_v2")
    op.drop_index("ix_recipes_v2_family_id", table_name="recipes_v2")
    op.drop_table("recipes_v2")
