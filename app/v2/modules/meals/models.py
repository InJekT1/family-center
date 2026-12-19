from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


class WeeklyMealPlan(Base):
    __tablename__ = "weekly_meal_plans_v2"
    __table_args__ = (
        UniqueConstraint("family_id", "day_index", "meal_type", name="uq_weekly_meal_v2_slot"),
        Index("ix_weekly_meal_plans_v2_family_day", "family_id", "day_index"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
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
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    meal_type: Mapped[str] = mapped_column(String(16), nullable=False, default="dinner")
    recipe_id: Mapped[int | None] = mapped_column(
        ForeignKey("recipes_v2.id", ondelete="SET NULL"), nullable=True
    )
    custom_title: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
