"""Add explicit workspace ownership to personal birthday records.

Revision ID: 0051_personal_birthday_workspace_owner
Revises: 0050_personal_mandatory_payments

Legacy family birthdays remain family-scoped. Existing standalone birthdays
are backfilled to their original owner without changing author attribution.
"""
from alembic import op
import sqlalchemy as sa

revision = "0051_personal_birthday_workspace_owner"
down_revision = "0050_personal_mandatory_payments"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("birthdays_v2") as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_birthdays_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index("ix_birthdays_v2_workspace_owner_id", ["workspace_owner_id"])

    connection = op.get_bind()
    connection.execute(sa.text(
        "UPDATE birthdays_v2 SET workspace_owner_id = owner_id "
        "WHERE family_id IS NULL AND workspace_owner_id IS NULL"
    ))


def downgrade():
    connection = op.get_bind()
    personal_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM birthdays_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if personal_count:
        raise RuntimeError(
            "Cannot downgrade while standalone birthday records exist"
        )

    with op.batch_alter_table("birthdays_v2") as batch_op:
        batch_op.drop_index("ix_birthdays_v2_workspace_owner_id")
        batch_op.drop_constraint(
            "fk_birthdays_v2_workspace_owner_id_users", type_="foreignkey"
        )
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=False
        )
