from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ...core.database import Base


class ShoppingItem(Base):
    __tablename__ = "shopping_items_v2"
    __table_args__ = (
        Index("ix_shopping_items_v2_family_purchased", "family_id", "is_purchased"),
        Index("ix_shopping_items_v2_family_created", "family_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(
        ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True
    )
    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    store_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_purchased: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    receipt_id: Mapped[int | None] = mapped_column(ForeignKey("shopping_receipts_v2.id", ondelete="SET NULL"), nullable=True, index=True)
    purchased_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )



class ShoppingReceipt(Base):
    __tablename__ = "shopping_receipts_v2"
    __table_args__ = (
        Index("ix_shopping_receipts_v2_family_purchased", "family_id", "purchased_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    paid_by_user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    store_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    total: Mapped[float] = mapped_column(Float, nullable=False)
    finance_transaction_id: Mapped[int | None] = mapped_column(
        ForeignKey("finance_transactions_v2.id", ondelete="SET NULL"), nullable=True, unique=True
    )
    purchased_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, index=True)



class ShoppingReceiptLine(Base):
    __tablename__ = "shopping_receipt_lines_v2"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    receipt_id: Mapped[int] = mapped_column(
        ForeignKey("shopping_receipts_v2.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_item_id: Mapped[int | None] = mapped_column(
        ForeignKey("shopping_items_v2.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    store_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")



class ShoppingStore(Base):
    __tablename__ = "shopping_stores_v2"
    __table_args__ = (
        Index("ix_shopping_stores_v2_family_owner", "family_id", "owner_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    family_id: Mapped[int | None] = mapped_column(ForeignKey("families.id", ondelete="CASCADE"), nullable=True, index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    workspace_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    is_shared: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
