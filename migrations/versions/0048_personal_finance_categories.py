"""Allow finance categories to belong to an individual workspace.

Revision ID: 0048_personal_finance_categories
Revises: 0047_merge_finance_workspace_heads

Existing family categories remain family-scoped. New standalone categories are
scoped by workspace_owner_id; no existing rows are reassigned.
"""
from alembic import op
import sqlalchemy as sa

revision = "0048_personal_finance_categories"
down_revision = "0047_merge_finance_workspace_heads"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_categories_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_finance_categories_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index(
            "ix_finance_categories_v2_workspace_owner_id", ["workspace_owner_id"]
        )
        batch_op.drop_constraint("uq_finance_category_v2_name", type_="unique")

    op.create_index(
        "uq_finance_category_v2_family_name",
        "finance_categories_v2",
        ["family_id", "entry_type", "name"],
        unique=True,
        sqlite_where=sa.text("family_id IS NOT NULL"),
        postgresql_where=sa.text("family_id IS NOT NULL"),
    )
    op.create_index(
        "uq_finance_category_v2_workspace_name",
        "finance_categories_v2",
        ["workspace_owner_id", "entry_type", "name"],
        unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    connection = op.get_bind()
    personal_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_categories_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_count:
        raise RuntimeError(
            "Cannot downgrade personal finance categories without exporting or removing them"
        )

    op.drop_index("uq_finance_category_v2_workspace_name", table_name="finance_categories_v2")
    op.drop_index("uq_finance_category_v2_family_name", table_name="finance_categories_v2")
    with op.batch_alter_table("finance_categories_v2") as batch_op:
        batch_op.create_unique_constraint(
            "uq_finance_category_v2_name", ["family_id", "entry_type", "name"]
        )
        batch_op.drop_index("ix_finance_categories_v2_workspace_owner_id")
        batch_op.drop_constraint(
            "fk_finance_categories_v2_workspace_owner_id_users", type_="foreignkey"
        )
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=False
        )
