"""Allow standalone shopping and recipes; add managed store directory.

Revision ID: 0029_v2_personal_shopping_and_stores
Revises: 0028_v2_shopping_receipt_lines
"""
from alembic import op
import sqlalchemy as sa

revision = "0029_v2_personal_shopping_and_stores"
down_revision = "0028_v2_shopping_receipt_lines"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("shopping_items_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)
    with op.batch_alter_table("shopping_receipts_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)
    with op.batch_alter_table("recipes_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)

    op.create_table(
        "shopping_stores_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_shopping_stores_v2_family_id", "shopping_stores_v2", ["family_id"])
    op.create_index("ix_shopping_stores_v2_owner_id", "shopping_stores_v2", ["owner_id"])
    op.create_index("ix_shopping_stores_v2_family_owner", "shopping_stores_v2", ["family_id", "owner_id"])

    # Preserve existing store names as editable entries without changing purchases.
    connection = op.get_bind()
    rows = connection.execute(sa.text(
        "SELECT family_id, MIN(created_by) AS owner_id, MIN(TRIM(store_name)) AS name "
        "FROM shopping_items_v2 WHERE TRIM(store_name) <> '' "
        "GROUP BY family_id, CASE WHEN family_id IS NULL THEN created_by ELSE 0 END, LOWER(TRIM(store_name))"
    )).mappings()
    from datetime import datetime
    now = datetime.utcnow()
    for row in rows:
        connection.execute(sa.text(
            "INSERT INTO shopping_stores_v2 (family_id, owner_id, name, created_at, updated_at) "
            "VALUES (:family_id, :owner_id, :name, :created_at, :updated_at)"
        ), {"family_id": row["family_id"], "owner_id": row["owner_id"], "name": row["name"],
            "created_at": now, "updated_at": now})


def downgrade():
    op.drop_index("ix_shopping_stores_v2_family_owner", table_name="shopping_stores_v2")
    op.drop_index("ix_shopping_stores_v2_owner_id", table_name="shopping_stores_v2")
    op.drop_index("ix_shopping_stores_v2_family_id", table_name="shopping_stores_v2")
    op.drop_table("shopping_stores_v2")
    with op.batch_alter_table("recipes_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
    with op.batch_alter_table("shopping_receipts_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
    with op.batch_alter_table("shopping_items_v2", recreate="auto") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
