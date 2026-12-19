from sqlalchemy import Float, Integer, String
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
