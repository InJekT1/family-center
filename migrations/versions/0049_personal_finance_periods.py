"""Add period boundaries to personal finance workspaces.

Revision ID: 0049_personal_finance_periods
Revises: 0048_personal_finance_categories

Existing family periods keep their family ownership. New personal periods are
owned by workspace_owner_id and are never visible through another workspace.
"""
from alembic import op
import sqlalchemy as sa

revision = "0049_personal_finance_periods"
down_revision = "0048_personal_finance_categories"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_periods_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_finance_periods_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index(
            "ix_finance_periods_v2_workspace_owner_id", ["workspace_owner_id"]
        )
        batch_op.drop_constraint("uq_finance_period_v2_dates", type_="unique")

    op.create_index(
        "uq_finance_period_v2_family_dates",
        "finance_periods_v2",
        ["family_id", "start_date", "end_date"],
        unique=True,
        sqlite_where=sa.text("family_id IS NOT NULL"),
        postgresql_where=sa.text("family_id IS NOT NULL"),
    )
    op.create_index(
        "uq_finance_period_v2_workspace_dates",
        "finance_periods_v2",
        ["workspace_owner_id", "start_date", "end_date"],
        unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    connection = op.get_bind()
    personal_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_periods_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_count:
        raise RuntimeError(
            "Cannot downgrade personal finance periods without exporting or removing them"
        )

    op.drop_index("uq_finance_period_v2_workspace_dates", table_name="finance_periods_v2")
    op.drop_index("uq_finance_period_v2_family_dates", table_name="finance_periods_v2")
    with op.batch_alter_table("finance_periods_v2") as batch_op:
        batch_op.create_unique_constraint(
            "uq_finance_period_v2_dates", ["family_id", "start_date", "end_date"]
        )
        batch_op.drop_index("ix_finance_periods_v2_workspace_owner_id")
        batch_op.drop_constraint(
            "fk_finance_periods_v2_workspace_owner_id_users", type_="foreignkey"
        )
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=False
        )
