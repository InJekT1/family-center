"""Merge the independent personal-medication and shopping-receipt migrations.

Revision ID: 0042_merge_workspace_heads
Revises: 0041_personal_medication_courses, 0041_shopping_receipt_paid_by
"""

revision = "0042_merge_workspace_heads"
down_revision = ("0041_personal_medication_courses", "0041_shopping_receipt_paid_by")
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
