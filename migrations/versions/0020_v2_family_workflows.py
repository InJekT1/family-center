"""Add vehicle, status, chat, notification preference and medication workflows.

Revision ID: 0020_v2_family_workflows
Revises: 0019_v2_finance_close_snapshot
"""
from alembic import op
import sqlalchemy as sa

revision = "0020_v2_family_workflows"
down_revision = "0019_v2_finance_close_snapshot"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("vehicle_profiles_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("make_model", sa.String(160), nullable=False, server_default=""),
        sa.Column("plate", sa.String(24), nullable=False, server_default=""),
        sa.Column("current_mileage", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("oil_interval", sa.Integer(), nullable=False, server_default="10000"),
        sa.Column("last_oil_mileage", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_table("vehicle_logs_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("log_type", sa.String(24), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("mileage", sa.Integer(), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False, server_default="0"),
        sa.Column("event_date", sa.String(10), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""))
    op.create_index("ix_vehicle_logs_v2_family_id", "vehicle_logs_v2", ["family_id"])
    op.create_table("family_statuses_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("note", sa.String(240), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False))
    op.create_index("ix_family_statuses_v2_family_id", "family_statuses_v2", ["family_id"])
    op.create_index("ix_family_statuses_v2_user_id", "family_statuses_v2", ["user_id"])
    op.create_index("ix_family_statuses_v2_expires_at", "family_statuses_v2", ["expires_at"])
    op.create_table("chat_rooms_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("room_type", sa.String(16), nullable=False, server_default="family"),
        sa.Column("member_ids_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_index("ix_chat_rooms_v2_family_id", "chat_rooms_v2", ["family_id"])
    op.create_table("chat_messages_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("chat_rooms_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("sender_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("body", sa.String(10000), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("edited_at", sa.DateTime(), nullable=True))
    op.create_index("ix_chat_messages_v2_room_id", "chat_messages_v2", ["room_id"])
    op.create_index("ix_chat_messages_v2_family_id", "chat_messages_v2", ["family_id"])
    op.create_table("notification_preferences_v2",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("preferences_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(), nullable=False))
    op.create_table("medication_courses_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("member_name", sa.String(120), nullable=False),
        sa.Column("medicine_name", sa.String(160), nullable=False),
        sa.Column("instructions", sa.String(500), nullable=False, server_default=""),
        sa.Column("start_date", sa.String(10), nullable=False),
        sa.Column("end_date", sa.String(10), nullable=False, server_default=""),
        sa.Column("schedule_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("is_shared", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_index("ix_medication_courses_v2_family_id", "medication_courses_v2", ["family_id"])
    op.create_table("medication_doses_v2",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("course_id", sa.Integer(), sa.ForeignKey("medication_courses_v2.id", ondelete="CASCADE"), nullable=False),
        sa.Column("family_id", sa.Integer(), sa.ForeignKey("families.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scheduled_at", sa.String(32), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("note", sa.String(240), nullable=False, server_default=""),
        sa.Column("recorded_at", sa.DateTime(), nullable=False))
    op.create_index("ix_medication_doses_v2_course_id", "medication_doses_v2", ["course_id"])
    op.create_index("ix_medication_doses_v2_family_id", "medication_doses_v2", ["family_id"])


def downgrade():
    op.drop_index("ix_medication_doses_v2_family_id", table_name="medication_doses_v2")
    op.drop_index("ix_medication_doses_v2_course_id", table_name="medication_doses_v2")
    op.drop_table("medication_doses_v2")
    op.drop_index("ix_medication_courses_v2_family_id", table_name="medication_courses_v2")
    op.drop_table("medication_courses_v2")
    op.drop_table("notification_preferences_v2")
    op.drop_index("ix_chat_messages_v2_family_id", table_name="chat_messages_v2")
    op.drop_index("ix_chat_messages_v2_room_id", table_name="chat_messages_v2")
    op.drop_table("chat_messages_v2")
    op.drop_index("ix_chat_rooms_v2_family_id", table_name="chat_rooms_v2")
    op.drop_table("chat_rooms_v2")
    op.drop_index("ix_family_statuses_v2_expires_at", table_name="family_statuses_v2")
    op.drop_index("ix_family_statuses_v2_user_id", table_name="family_statuses_v2")
    op.drop_index("ix_family_statuses_v2_family_id", table_name="family_statuses_v2")
    op.drop_table("family_statuses_v2")
    op.drop_index("ix_vehicle_logs_v2_family_id", table_name="vehicle_logs_v2")
    op.drop_table("vehicle_logs_v2")
    op.drop_table("vehicle_profiles_v2")
