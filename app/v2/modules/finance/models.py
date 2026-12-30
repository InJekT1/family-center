from datetime import datetime, date
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, Index, CheckConstraint, text
from sqlalchemy.orm import Mapped, mapped_column
from ...core.database import Base


class FinanceCategory(Base):
    __tablename__ = "finance_categories_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    entry_type: Mapped[str] = mapped_column(String(12), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    __table_args__ = (
        Index("uq_finance_category_v2_family_name", "family_id", "entry_type", "name", unique=True,
              sqlite_where=text("family_id IS NOT NULL"), postgresql_where=text("family_id IS NOT NULL")),
        Index("uq_finance_category_v2_workspace_name", "workspace_owner_id", "entry_type", "name", unique=True,
              sqlite_where=text("family_id IS NULL"), postgresql_where=text("family_id IS NULL")),
    )


class FinancePeriod(Base):
    __tablename__ = "finance_periods_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="open")
    closed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reopened_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    close_snapshot_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    __table_args__ = (
        Index("uq_finance_period_v2_family_dates", "family_id", "start_date", "end_date", unique=True,
              sqlite_where=(family_id.is_not(None)), postgresql_where=(family_id.is_not(None))),
        Index("uq_finance_period_v2_workspace_dates", "workspace_owner_id", "start_date", "end_date", unique=True,
              sqlite_where=(family_id.is_(None)), postgresql_where=(family_id.is_(None))),
    )


class FinanceLegacyPeriodSnapshot(Base):
    """Archived legacy undo payload; retained verbatim without implying V2 restore support."""
    __tablename__ = "finance_legacy_period_snapshots_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_period_label: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    next_period_label: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


class FinanceTransaction(Base):
    __tablename__ = "finance_transactions_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    period_id: Mapped[int | None] = mapped_column(ForeignKey("finance_periods_v2.id", ondelete="RESTRICT"), nullable=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    entry_type: Mapped[str] = mapped_column(String(12), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    comment: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    is_personal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_salary_contribution: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Historical author snapshot survives account renames and identity imports.
    author_name: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, index=True)


class FinanceAccount(Base):
    __tablename__ = "finance_accounts_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    balance: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    target_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Legacy savings-account metadata retained for lossless finance migration.
    sub_tag: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_main: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    months_to_goal: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    allocation_percent: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    is_manual_percent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Kept verbatim; non-empty lists remain blocked until V2 authorization enforces them.
    allowed_users: Mapped[str] = mapped_column(Text, nullable=False, default="")


class FinanceMandatoryPayment(Base):
    __tablename__ = "finance_mandatory_payments_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    expected_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    due_day: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Обязательные платежи")
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class FinanceAccountTransfer(Base):
    __tablename__ = "finance_account_transfers_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    source_account_id: Mapped[int] = mapped_column(ForeignKey("finance_accounts_v2.id", ondelete="RESTRICT"), nullable=False)
    destination_account_id: Mapped[int] = mapped_column(ForeignKey("finance_accounts_v2.id", ondelete="RESTRICT"), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    comment: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, index=True)


class FinanceAccountEntry(Base):
    __tablename__ = "finance_account_entries_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("finance_accounts_v2.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(String(12), nullable=False)
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    balance_after: Mapped[float] = mapped_column(Float, nullable=False)
    comment: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    transfer_id: Mapped[int | None] = mapped_column(ForeignKey("finance_account_transfers_v2.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, index=True)


class FinanceMandatoryPaymentRun(Base):
    __tablename__ = "finance_mandatory_payment_runs_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    mandatory_payment_id: Mapped[int] = mapped_column(ForeignKey("finance_mandatory_payments_v2.id", ondelete="CASCADE"), nullable=False)
    period_id: Mapped[int] = mapped_column(ForeignKey("finance_periods_v2.id", ondelete="RESTRICT"), nullable=False)
    transaction_id: Mapped[int] = mapped_column(ForeignKey("finance_transactions_v2.id", ondelete="RESTRICT"), nullable=False, unique=True)
    paid_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    paid_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    __table_args__ = (
        Index("uq_finance_mandatory_run_v2_family_period", "family_id", "mandatory_payment_id", "period_id", unique=True,
              sqlite_where=(family_id.is_not(None)), postgresql_where=(family_id.is_not(None))),
        Index("uq_finance_mandatory_run_v2_workspace_period", "workspace_owner_id", "mandatory_payment_id", "period_id", unique=True,
              sqlite_where=(family_id.is_(None)), postgresql_where=(family_id.is_(None))),
    )


Index("ix_finance_tx_v2_family_period_type", FinanceTransaction.family_id, FinanceTransaction.period_id, FinanceTransaction.entry_type)
Index("ix_finance_tx_v2_family_personal", FinanceTransaction.family_id, FinanceTransaction.is_personal)


class FinanceIncomeSchedule(Base):
    __tablename__ = "finance_income_schedules_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True
    )
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    day_of_month: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(80), nullable=False, default="Поступление")
    __table_args__ = (
        Index("uq_finance_income_schedule_v2_family_day", "family_id", "user_id", "day_of_month", unique=True,
              sqlite_where=text("family_id IS NOT NULL"), postgresql_where=text("family_id IS NOT NULL")),
        Index("uq_finance_income_schedule_v2_workspace_day", "workspace_owner_id", "user_id", "day_of_month", unique=True,
              sqlite_where=text("family_id IS NULL"), postgresql_where=text("family_id IS NULL")),
    )


class LegacyRecordMap(Base):
    """Idempotency and audit link between one legacy row and one V2 row."""
    __tablename__ = "legacy_record_maps_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_system: Mapped[str] = mapped_column(String(80), nullable=False)
    source_table: Mapped[str] = mapped_column(String(80), nullable=False)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    family_id: Mapped[int] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True)
    destination_table: Mapped[str] = mapped_column(String(100), nullable=False)
    destination_id: Mapped[int] = mapped_column(Integer, nullable=False)
    source_fingerprint: Mapped[str] = mapped_column(String(64), nullable=False)
    mapped_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    __table_args__ = (
        UniqueConstraint(
            "source_system", "source_table", "source_id",
            name="uq_legacy_record_map_v2_source",
        ),
        UniqueConstraint(
            "destination_table", "destination_id",
            name="uq_legacy_record_map_v2_destination",
        ),
    )


class FinanceCycleSettings(Base):
    __tablename__ = "finance_cycle_settings_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    close_day: Mapped[int] = mapped_column(Integer, nullable=False, default=10, server_default="10")
    cycle_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="salary_overlap", server_default="salary_overlap")
    __table_args__ = (
        Index("uq_finance_cycle_settings_v2_family", "family_id", unique=True,
              sqlite_where=text("family_id IS NOT NULL"), postgresql_where=text("family_id IS NOT NULL")),
        Index("uq_finance_cycle_settings_v2_workspace", "workspace_owner_id", unique=True,
              sqlite_where=text("family_id IS NULL"), postgresql_where=text("family_id IS NULL")),
        CheckConstraint("close_day BETWEEN 1 AND 28", name="ck_finance_cycle_settings_close_day_v2"),
        CheckConstraint("cycle_mode IN ('salary_overlap', 'calendar_shift')", name="ck_finance_cycle_settings_mode_v2"),
    )


class PeriodCloseSnapshot(Base):
    __tablename__ = "finance_period_close_snapshots_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    period_id: Mapped[int] = mapped_column(ForeignKey("finance_periods_v2.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    closed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    allocation_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
