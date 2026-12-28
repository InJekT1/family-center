"""Allow account transfers to be recorded in a personal workspace.

Revision ID: 0049_personal_finance_transfers
Revises: 0048_personal_finance_categories

Existing family transfers remain family-scoped. The migration does not rewrite
or move historical transfer rows.
"""
from alembic import op
import sqlalchemy as sa

revision = "0049_personal_finance_transfers"
down_revision = "0048_personal_finance_categories"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_account_transfers_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_finance_account_transfers_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index(
            "ix_finance_account_transfers_v2_workspace_owner_id", ["workspace_owner_id"]
        )

    op.execute(sa.text(
        "UPDATE finance_account_transfers_v2 SET workspace_owner_id = ("
        "SELECT COALESCE(workspace_owner_id, owner_id) FROM finance_accounts_v2 "
        "WHERE finance_accounts_v2.id = finance_account_transfers_v2.source_account_id"
        ") WHERE family_id IS NULL AND workspace_owner_id IS NULL"
    ))


def downgrade():
    connection = op.get_bind()
    personal_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_account_transfers_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_count:
        raise RuntimeError(
            "Cannot downgrade personal account transfers without exporting or removing them"
        )

    with op.batch_alter_table("finance_account_transfers_v2") as batch_op:
        batch_op.drop_index("ix_finance_account_transfers_v2_workspace_owner_id")
        batch_op.drop_constraint(
            "fk_finance_account_transfers_v2_workspace_owner_id_users", type_="foreignkey"
        )
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=False
        )
