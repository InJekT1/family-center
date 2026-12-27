"""Allow standalone users to own finance accounts and shopping funds.

Revision ID: 0031_v2_personal_finance_accounts
Revises: 0030_v2_personal_meal_plans
"""
from alembic import op
import sqlalchemy as sa

revision = "0031_v2_personal_finance_accounts"
down_revision = "0030_v2_personal_meal_plans"
branch_labels = None
depends_on = None


def upgrade():
    for table in ("finance_accounts_v2", "finance_account_entries_v2"):
        with op.batch_alter_table(table, recreate="auto") as batch_op:
            batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)

    op.create_index(
        "uq_finance_accounts_v2_personal_owner_name",
        "finance_accounts_v2", ["owner_id", "name"], unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    op.drop_index("uq_finance_accounts_v2_personal_owner_name", table_name="finance_accounts_v2")
    op.execute("DELETE FROM finance_account_entries_v2 WHERE family_id IS NULL")
    op.execute("DELETE FROM finance_accounts_v2 WHERE family_id IS NULL")
    with op.batch_alter_table("finance_account_entries_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
    with op.batch_alter_table("finance_accounts_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
