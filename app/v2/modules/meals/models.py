from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


class WeeklyMealPlan(Base):
    __tablename__ = "weekly_meal_plans_v2"
    __table_args__ = (
        UniqueConstraint("family_id", "day_index", "meal_type", name="uq_weekly_meal_v2_slot"),
        Index("ix_weekly_meal_plans_v2_family_day", "family_id", "day_index"),
        Index("ix_weekly_meal_plans_v2_user_id", "user_id"),
        Index("uq_weekly_meal_v2_personal_slot", "workspace_owner_id", "day_index", "meal_type",
              unique=True, sqlite_where=text("family_id IS NULL"),
              postgresql_where=text("family_id IS NULL")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE", name="fk_weekly_meal_plans_v2_user_id"), nullable=True
    )
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    day_index: Mapped[int] = mapped_column(Integer, nullable=False)
    meal_type: Mapped[str] = mapped_column(String(16), nullable=False)
    recipe_id: Mapped[int | None] = mapped_column(
        ForeignKey("recipes_v2.id", ondelete="SET NULL"), nullable=True
    )
    custom_title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class DatedMealPlan(Base):
    __tablename__ = "dated_meal_plans_v2"
    __table_args__ = (
        UniqueConstraint("family_id", "plan_date", "meal_type", name="uq_dated_meal_v2_slot"),
        Index("ix_dated_meal_plans_v2_family_date", "family_id", "plan_date"),
        Index("ix_dated_meal_plans_v2_user_id", "user_id"),
        Index("uq_dated_meal_v2_personal_slot", "workspace_owner_id", "plan_date", "meal_type",
              unique=True, sqlite_where=text("family_id IS NULL"),
              postgresql_where=text("family_id IS NULL")),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE", name="fk_dated_meal_plans_v2_user_id"), nullable=True
    )
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    plan_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    meal_type: Mapped[str] = mapped_column(String(16), nullable=False, default="dinner")
    recipe_id: Mapped[int | None] = mapped_column(
        ForeignKey("recipes_v2.id", ondelete="SET NULL"), nullable=True
    )
    custom_title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
