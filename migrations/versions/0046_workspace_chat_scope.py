"""Allow chat records to belong to a personal workspace.

Revision ID: 0046_workspace_chat_scope
Revises: 0045_workspace_owner_scope_health_home_auto

Existing family chats remain unchanged. Personal chat rooms/messages are scoped
to a workspace owner; room sharing is explicit and defaults to private.
"""
from alembic import op
import sqlalchemy as sa

revision = "0046_workspace_chat_scope"
down_revision = "0045_workspace_owner_scope_health_home_auto"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("chat_rooms_v2") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_chat_rooms_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index("ix_chat_rooms_v2_workspace_owner_id", ["workspace_owner_id"])
        batch_op.add_column(
            sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch_op.create_index("ix_chat_rooms_v2_is_shared", ["is_shared"])

    with op.batch_alter_table("chat_messages_v2") as batch_op:
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=True)
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_chat_messages_v2_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index("ix_chat_messages_v2_workspace_owner_id", ["workspace_owner_id"])

    op.execute(sa.text(
        "UPDATE chat_rooms_v2 SET workspace_owner_id = owner_id "
        "WHERE family_id IS NULL AND workspace_owner_id IS NULL"
    ))
    op.execute(sa.text(
        "UPDATE chat_messages_v2 SET workspace_owner_id = ("
        "SELECT workspace_owner_id FROM chat_rooms_v2 "
        "WHERE chat_rooms_v2.id = chat_messages_v2.room_id"
        ") WHERE family_id IS NULL AND workspace_owner_id IS NULL"
    ))


def downgrade():
    with op.batch_alter_table("chat_messages_v2") as batch_op:
        batch_op.drop_index("ix_chat_messages_v2_workspace_owner_id")
        batch_op.drop_constraint("fk_chat_messages_v2_workspace_owner_id_users", type_="foreignkey")
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)

    with op.batch_alter_table("chat_rooms_v2") as batch_op:
        batch_op.drop_index("ix_chat_rooms_v2_is_shared")
        batch_op.drop_column("is_shared")
        batch_op.drop_index("ix_chat_rooms_v2_workspace_owner_id")
        batch_op.drop_constraint("fk_chat_rooms_v2_workspace_owner_id_users", type_="foreignkey")
        batch_op.drop_column("workspace_owner_id")
        batch_op.alter_column("family_id", existing_type=sa.Integer(), nullable=False)
