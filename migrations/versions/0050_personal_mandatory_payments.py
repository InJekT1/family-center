"""Add personal workspace ownership to mandatory finance payments.

Revision ID: 0050_personal_mandatory_payments
Revises: 0049_personal_finance_periods

Family payment definitions and payment runs remain family-scoped. Standalone
records are scoped by workspace_owner_id and are not reassigned.
"""
from alembic import op
import sqlalchemy as sa

revision = "0050_personal_mandatory_payments"
down_revision = "0049_personal_finance_periods"
branch_labels = None
depends_on = None


def _upgrade_table(table_name, unique_name=None):
    with op.batch_alter_table(table_name) as batch_op:
        batch_op.alter_column(
            "family_id", existing_type=sa.Integer(), nullable=True
        )
        batch_op.add_column(sa.Column("workspace_owner_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            f"fk_{table_name}_workspace_owner_id_users",
            "users", ["workspace_owner_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_index(f"ix_{table_name}_workspace_owner_id", ["workspace_owner_id"])
        if unique_name:
            batch_op.drop_constraint(unique_name, type_="unique")


def upgrade():
    _upgrade_table("finance_mandatory_payments_v2")
    _upgrade_table(
        "finance_mandatory_payment_runs_v2",
        "uq_finance_mandatory_run_v2_period",
    )

    op.create_index(
        "uq_finance_mandatory_run_v2_family_period",
        "finance_mandatory_payment_runs_v2",
        ["family_id", "mandatory_payment_id", "period_id"],
        unique=True,
        sqlite_where=sa.text("family_id IS NOT NULL"),
        postgresql_where=sa.text("family_id IS NOT NULL"),
    )
    op.create_index(
        "uq_finance_mandatory_run_v2_workspace_period",
        "finance_mandatory_payment_runs_v2",
        ["workspace_owner_id", "mandatory_payment_id", "period_id"],
        unique=True,
        sqlite_where=sa.text("family_id IS NULL"),
        postgresql_where=sa.text("family_id IS NULL"),
    )


def downgrade():
    connection = op.get_bind()
    payment_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_mandatory_payments_v2 WHERE family_id IS NULL"
    )).scalar_one()
    run_count = connection.execute(sa.text(
        "SELECT COUNT(*) FROM finance_mandatory_payment_runs_v2 WHERE family_id IS NULL"
    )).scalar_one()
    if payment_count or run_count:
        raise RuntimeError(
            "Cannot downgrade personal mandatory payments without exporting or removing them"
        )

    op.drop_index(
        "uq_finance_mandatory_run_v2_workspace_period",
        table_name="finance_mandatory_payment_runs_v2",
    )
    op.drop_index(
        "uq_finance_mandatory_run_v2_family_period",
        table_name="finance_mandatory_payment_runs_v2",
    )
    for table_name, unique_name in (
        ("finance_mandatory_payment_runs_v2", "uq_finance_mandatory_run_v2_period"),
        ("finance_mandatory_payments_v2", None),
    ):
        with op.batch_alter_table(table_name) as batch_op:
            if unique_name:
                batch_op.create_unique_constraint(
                    unique_name, ["family_id", "mandatory_payment_id", "period_id"]
                )
            batch_op.drop_index(f"ix_{table_name}_workspace_owner_id")
            batch_op.drop_constraint(
                f"fk_{table_name}_workspace_owner_id_users", type_="foreignkey"
            )
            batch_op.drop_column("workspace_owner_id")
            batch_op.alter_column(
                "family_id", existing_type=sa.Integer(), nullable=False
            )
