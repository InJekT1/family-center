"""Record the user who paid each closed shopping receipt.

Revision ID: 0041_shopping_receipt_paid_by
Revises: 0040_personal_vehicle_records
"""
from alembic import op
import sqlalchemy as sa

revision = "0041_shopping_receipt_paid_by"
down_revision = "0040_personal_vehicle_records"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("shopping_receipts_v2") as batch_op:
        batch_op.add_column(sa.Column("paid_by_user_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_shopping_receipts_v2_paid_by_user_id", "users",
            ["paid_by_user_id"], ["id"], ondelete="RESTRICT",
        )
    connection = op.get_bind()
    connection.execute(sa.text(
        "UPDATE shopping_receipts_v2 SET paid_by_user_id = created_by "
        "WHERE paid_by_user_id IS NULL"
    ))
    with op.batch_alter_table("shopping_receipts_v2") as batch_op:
        batch_op.alter_column("paid_by_user_id", existing_type=sa.Integer(), nullable=False)
        batch_op.create_index("ix_shopping_receipts_v2_paid_by_user_id", ["paid_by_user_id"])


def downgrade():
    with op.batch_alter_table("shopping_receipts_v2") as batch_op:
        batch_op.drop_index("ix_shopping_receipts_v2_paid_by_user_id")
        batch_op.drop_constraint("fk_shopping_receipts_v2_paid_by_user_id", type_="foreignkey")
        batch_op.drop_column("paid_by_user_id")
