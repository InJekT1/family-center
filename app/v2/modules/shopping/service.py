from datetime import date, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from .models import ShoppingItem
from .schemas import ShoppingItemCreate, ShoppingItemUpdate


def list_items(
    db: Session, user: User, include_purchased: bool = True,
    search: str = "", store_name: str = "",
) -> list[ShoppingItem]:
    statement = select(ShoppingItem).where(ShoppingItem.family_id == user.family_id)
    if not include_purchased:
        statement = statement.where(ShoppingItem.is_purchased.is_(False))
    statement = statement.order_by(
        ShoppingItem.is_purchased.asc(), ShoppingItem.created_at.desc(), ShoppingItem.id.desc()
    )
    items = list(db.scalars(statement).all())
    # SQLite's lower()/ILIKE handling is ASCII-only; filter text in Python so
    # Cyrillic names and notes are matched case-insensitively as users expect.
    term = search.strip().casefold()
    if term:
        items = [
            item for item in items
            if term in item.title.casefold() or term in item.notes.casefold()
        ]
    store = store_name.strip().casefold()
    if store:
        items = [item for item in items if item.store_name.strip().casefold() == store]
    return items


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


def store_summary(db: Session, user: User) -> list[dict]:
    if user.family_id is None:
        return []
    items = list(db.scalars(select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id
    )).all())
    grouped: dict[str, dict] = {}
    for item in items:
        name = item.store_name.strip() or "Без магазина"
        key = name.casefold()
        row = grouped.setdefault(key, {
            "store_name": name, "active_count": 0, "purchased_count": 0,
            "total_count": 0,
        })
        row["total_count"] += 1
        row["purchased_count" if item.is_purchased else "active_count"] += 1
        if item.is_purchased and item.purchased_at is not None:
            latest_day = row.get("_latest_purchase_day")
            item_day = item.purchased_at.date()
            if latest_day is None or item_day > latest_day:
                row["_latest_purchase_day"] = item_day
                row["latest_purchase_at"] = item.purchased_at
                row["latest_purchase_count"] = 1
            elif item_day == latest_day:
                row["latest_purchase_count"] = row.get("latest_purchase_count", 0) + 1
                if item.purchased_at > row["latest_purchase_at"]:
                    row["latest_purchase_at"] = item.purchased_at
    for row in grouped.values():
        row.pop("_latest_purchase_day", None)
        if row.get("latest_purchase_at") is not None:
            row["latest_purchase_at"] = row["latest_purchase_at"].isoformat()
        else:
            row["latest_purchase_at"] = None
            row["latest_purchase_count"] = 0
    return sorted(grouped.values(), key=lambda row: row["store_name"].casefold())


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


def update_purchase_batch(db: Session, user: User, item_ids: list[int], is_purchased: bool) -> int | None:
    if user.family_id is None:
        return None
    rows = list(db.scalars(select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id,
        ShoppingItem.id.in_(item_ids),
    )).all())
    if len(rows) != len(item_ids):
        return None
    now = datetime.utcnow()
    for item in rows:
        item.is_purchased = is_purchased
        item.purchased_at = now if is_purchased else None
        item.updated_at = now
    db.commit()
    return len(rows)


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


def purchase_all_active_items(db: Session, user: User) -> int | None:
    """Mark every active item in the current family as purchased in one statement."""
    if user.family_id is None:
        return None
    now = datetime.utcnow()
    try:
        result = db.execute(
            update(ShoppingItem)
            .where(
                ShoppingItem.family_id == user.family_id,
                ShoppingItem.is_purchased.is_(False),
            )
            .values(is_purchased=True, purchased_at=now, updated_at=now)
        )
        db.commit()
    except Exception:
        db.rollback()
        raise
    return int(result.rowcount or 0)


def repeat_purchased_items(db: Session, user: User, item_ids: list[int]) -> list[ShoppingItem] | None:
    """Copy selected family purchase-history rows into the active list atomically."""
    if user.family_id is None:
        return None
    originals = list(db.scalars(select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id,
        ShoppingItem.id.in_(item_ids),
        ShoppingItem.is_purchased.is_(True),
    )).all())
    if len(originals) != len(item_ids):
        return None
    now = datetime.utcnow()
    copies = [
        ShoppingItem(
            family_id=user.family_id, created_by=user.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
            is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
        )
        for item in originals
    ]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies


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


def repeat_purchased_store(db: Session, user: User, store_name: str) -> list[ShoppingItem] | None:
    """Repeat all purchased rows from one store without modifying purchase history."""
    if user.family_id is None:
        return None
    store_key = store_name.strip().casefold()
    history = list(db.scalars(select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id,
        ShoppingItem.is_purchased.is_(True),
    ).order_by(ShoppingItem.id.asc())).all())
    originals = [item for item in history if item.store_name.strip().casefold() == store_key]
    if not originals:
        return None
    now = datetime.utcnow()
    copies = [
        ShoppingItem(
            family_id=user.family_id, created_by=user.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
            is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
        )
        for item in originals
    ]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies


def repeat_purchase_date(db: Session, user: User, purchase_date: date, store_name: str | None = None) -> list[ShoppingItem] | None:
    """Copy all purchased items from a selected day, optionally narrowed to a store."""
    if user.family_id is None:
        return None
    query = select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id,
        ShoppingItem.is_purchased.is_(True),
        func.date(ShoppingItem.purchased_at) == purchase_date.isoformat(),
    )
    originals = list(db.scalars(query.order_by(ShoppingItem.store_name.asc(), ShoppingItem.id.asc())).all())
    if store_name:
        store_key = store_name.strip().casefold()
        originals = [item for item in originals if item.store_name.strip().casefold() == store_key]
    if not originals:
        return None
    now = datetime.utcnow()
    copies = [ShoppingItem(
        family_id=user.family_id, created_by=user.id, title=item.title,
        quantity=item.quantity, store_name=item.store_name, notes=item.notes,
        is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
    ) for item in originals]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies


def repeat_latest_store_purchase(db: Session, user: User, store_name: str) -> list[ShoppingItem] | None:
    """Copy the most recent calendar-day purchase batch for one store."""
    if user.family_id is None:
        return None
    store_key = store_name.strip().casefold()
    if not store_key:
        return None
    history = list(db.scalars(select(ShoppingItem).where(
        ShoppingItem.family_id == user.family_id,
        ShoppingItem.is_purchased.is_(True),
    )).all())
    matching = [
        item for item in history
        if item.store_name.strip().casefold() == store_key and item.purchased_at is not None
    ]
    if not matching:
        return None
    latest_day = max(item.purchased_at.date() for item in matching)
    originals = [item for item in matching if item.purchased_at.date() == latest_day]
    now = datetime.utcnow()
    copies = [
        ShoppingItem(
            family_id=user.family_id, created_by=user.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
            is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
        )
        for item in originals
    ]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies
