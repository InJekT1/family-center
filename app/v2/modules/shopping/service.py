from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from .models import ShoppingItem
from .schemas import ShoppingItemCreate, ShoppingItemUpdate


def list_items(db: Session, user: User, include_purchased: bool = True) -> list[ShoppingItem]:
    statement = select(ShoppingItem).where(ShoppingItem.family_id == user.family_id)
    if not include_purchased:
        statement = statement.where(ShoppingItem.is_purchased.is_(False))
    statement = statement.order_by(
        ShoppingItem.is_purchased.asc(), ShoppingItem.created_at.desc(), ShoppingItem.id.desc()
    )
    return list(db.scalars(statement).all())


def list_history(
    db: Session, user: User, limit: int = 30, offset: int = 0
) -> tuple[list[ShoppingItem], int]:
    if user.family_id is None:
        return [], 0
    base = select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id,
        ShoppingItem.is_purchased.is_(True),
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(ShoppingItem.purchased_at.desc(), ShoppingItem.id.desc())
        .limit(limit).offset(offset)
    ).all()
    return list(rows), total


def create_item(db: Session, user: User, payload: ShoppingItemCreate) -> ShoppingItem:
    if user.family_id is None:
        raise ValueError("Пользователь не состоит в семье")
    item = ShoppingItem(
        family_id=user.family_id,
        created_by=user.id,
        title=payload.title,
        quantity=payload.quantity,
        store_name=payload.store_name,
        notes=payload.notes,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def update_item(
    db: Session, user: User, item_id: int, payload: ShoppingItemUpdate
) -> ShoppingItem | None:
    item = db.scalar(
        select(ShoppingItem).where(
            ShoppingItem.id == item_id, ShoppingItem.family_id == user.family_id
        )
    )
    if item is None:
        return None
    changes = payload.model_dump(exclude_unset=True)
    for field, value in changes.items():
        setattr(item, field, value)
    if "is_purchased" in changes:
        item.purchased_at = datetime.utcnow() if item.is_purchased else None
    item.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, user: User, item_id: int) -> bool:
    item = db.scalar(
        select(ShoppingItem).where(
            ShoppingItem.id == item_id, ShoppingItem.family_id == user.family_id
        )
    )
    if item is None:
        return False
    db.delete(item)
    db.commit()
    return True


def delete_purchased_items(db: Session, user: User) -> int:
    """Clear only purchased items belonging to the current family."""
    if user.family_id is None:
        return 0
    result = db.execute(
        delete(ShoppingItem).where(
            ShoppingItem.family_id == user.family_id,
            ShoppingItem.is_purchased.is_(True),
        )
    )
    db.commit()
    return int(result.rowcount or 0)


def serialize_item(item: ShoppingItem) -> dict:
    return {
        "id": item.id,
        "title": item.title,
        "quantity": item.quantity,
        "store_name": item.store_name,
        "notes": item.notes,
        "is_purchased": item.is_purchased,
        "purchased_at": item.purchased_at.isoformat() if item.purchased_at else None,
        "created_at": item.created_at.isoformat(),
    }
