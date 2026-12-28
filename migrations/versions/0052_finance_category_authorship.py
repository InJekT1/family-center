"""Persist finance category authors for controlled CRUD and audit history.

Revision ID: 0052_finance_category_authorship
Revises: 0051_personal_workspace_birthdays

Legacy categories keep a NULL creator because their author cannot be inferred
reliably from the existing rows.
"""
from alembic import op
import sqlalchemy as sa

revision = "0052_finance_category_authorship"
down_revision = "0051_personal_workspace_birthdays"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("finance_categories_v2") as batch_op:
        batch_op.add_column(sa.Column("created_by", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_finance_categories_v2_created_by_users",
            "users", ["created_by"], ["id"], ondelete="SET NULL",
        )
        batch_op.create_index("ix_finance_categories_v2_created_by", ["created_by"])


def downgrade():
    connection = op.get_bind()
    authored_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_categories_v2 WHERE created_by IS NOT NULL"
    )).scalar_one()
    if authored_count:
        raise RuntimeError(
            "Cannot downgrade finance category authorship without exporting or preserving creator IDs"
        )

    with op.batch_alter_table("finance_categories_v2") as batch_op:
        batch_op.drop_index("ix_finance_categories_v2_created_by")
        batch_op.drop_constraint(
            "fk_finance_categories_v2_created_by_users", type_="foreignkey"
        )
        batch_op.drop_column("created_by")
