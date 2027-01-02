from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


class Family(Base):
    __tablename__ = "families"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False, default="Наша семья")
    invite_code: Mapped[str] = mapped_column(String(80), nullable=False, unique=True, index=True)
    current_period: Mapped[str] = mapped_column(String(32), nullable=False, default="")
    budget_close_day: Mapped[int] = mapped_column(Integer, nullable=False, default=9)
    food_fund_budget: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    food_fund_spent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    household_fund_budget: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    household_fund_spent: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class WorkspaceAccess(Base):
    """Granular access granted by a workspace owner to another user."""

    __tablename__ = "workspace_access_v2"
    __table_args__ = (
        UniqueConstraint("owner_id", "member_id", name="uq_workspace_access_v2_owner_member"),
        CheckConstraint("owner_id <> member_id", name="ck_workspace_access_v2_not_self"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    owner_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    can_shopping: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_recipes: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_finance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_tasks: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_auto: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_home: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_health: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    can_chat: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    invited_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )
