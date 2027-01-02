from datetime import date, datetime

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from ...modules.identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id as resolve_workspace_owner_id
from ...modules.finance.models import FinanceTransaction
from ...modules.finance.service import get_or_create_current_period
from .models import ShoppingItem, ShoppingReceipt, ShoppingReceiptLine, ShoppingStore
from .schemas import ShoppingItemCreate, ShoppingItemUpdate




def _can_manage_shared_shopping(user: User) -> bool:
    if getattr(user, "workspace_is_guest", False):
        return False
    return bool(getattr(user, "workspace_is_owner", False) or user.is_admin)


def _workspace_owner_id(user: User) -> int:
    return resolve_workspace_owner_id(user)


def _scope_clause(model, user: User):
    personal = personal_workspace_scope(
        model, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
    )
    if user.family_id is not None:
        family_scope = model.family_id == user.family_id
        if getattr(user, "workspace_is_guest", False):
            family_scope = and_(family_scope, model.is_shared.is_(True))
        else:
            author_field = getattr(model, "created_by", None)
            if author_field is None:
                author_field = getattr(model, "owner_id", None)
            if author_field is not None:
                family_scope = and_(
                    family_scope,
                    or_(model.is_shared.is_(True), author_field == user.id),
                )
        return or_(family_scope, personal)
    return personal


def shopping_scope_clause(model, user: User):
    """Public shared scope helper used by meal and recipe integrations."""
    return _scope_clause(model, user)


def _receipt_scope_clause(user: User):
    return _scope_clause(ShoppingReceipt, user)


def store_scope_clause(user: User):
    return _scope_clause(ShoppingStore, user)


PRODUCT_CATALOG = [
    "Молоко", "Морковь", "Мука", "Макароны", "Масло сливочное", "Масло растительное",
    "Мясо", "Мандарины", "Мёд", "Майонез", "Мыло", "Мешки для мусора",
    "Картофель", "Лук", "Яйца", "Хлеб", "Сыр", "Творог", "Сметана", "Кефир",
    "Курица", "Рис", "Гречка", "Сахар", "Соль", "Помидоры", "Огурцы", "Яблоки",
    "Бананы", "Овсянка", "Чай", "Кофе", "Вода", "Сок", "Йогурт", "Колбаса",
    "Рыба", "Перец", "Чеснок", "Капуста", "Свёкла", "Лимон",
]


def suggest_products(db: Session, user: User, query: str, limit: int = 8) -> list[str]:
    term = query.strip().casefold()
    if not term:
        return []
    recent = db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user)
    ).order_by(ShoppingItem.created_at.desc()).limit(100)).all()
    result, seen = [], set()
    for name in [item.title for item in recent] + PRODUCT_CATALOG:
        key = name.casefold()
        if key not in seen and key.startswith(term):
            result.append(name)
            seen.add(key)
    return result[:limit]


def list_stores(db: Session, user: User) -> list[dict]:
    rows = db.scalars(select(ShoppingStore).where(store_scope_clause(user))
                      .order_by(ShoppingStore.name.asc())).all()
    return [{"id": row.id, "store_name": row.name} for row in rows]


def _ensure_store(
    db: Session, user: User, name: str, is_shared: bool = False,
    scope_family_id: int | None = None, scope_owner_id: int | None = None,
) -> None:
    clean = " ".join((name or "").split())
    if not clean:
        return
    if scope_family_id is None and scope_owner_id is not None:
        store_scope = and_(
            ShoppingStore.family_id.is_(None),
            ShoppingStore.workspace_owner_id == scope_owner_id,
        )
    elif scope_family_id is not None:
        store_scope = ShoppingStore.family_id == scope_family_id
    else:
        store_scope = store_scope_clause(user)
    rows = db.scalars(select(ShoppingStore).where(store_scope)).all()
    existing = next((row for row in rows if row.name.casefold() == clean.casefold()), None)
    if existing is not None:
        if is_shared and _can_manage_shared_shopping(user):
            existing.is_shared = True
        return
    db.add(ShoppingStore(
        family_id=scope_family_id if scope_family_id is not None else None,
        owner_id=user.id,
        workspace_owner_id=(scope_owner_id or _workspace_owner_id(user)) if scope_family_id is None else None,
        is_shared=bool(is_shared or getattr(user, "workspace_is_guest", False)), name=clean,
    ))


def create_store(db: Session, user: User, name: str) -> dict:
    clean = " ".join(name.split())
    rows = db.scalars(select(ShoppingStore).where(store_scope_clause(user))).all()
    if any(row.name.casefold() == clean.casefold() for row in rows):
        raise ValueError("Такой магазин уже есть")
    row = ShoppingStore(
        family_id=user.family_id, owner_id=user.id,
        workspace_owner_id=_workspace_owner_id(user),
        is_shared=bool(getattr(user, "workspace_is_guest", False)), name=clean,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "store_name": row.name}


def update_store(db: Session, user: User, store_id: int, name: str) -> dict | None:
    row = db.scalar(select(ShoppingStore).where(
        ShoppingStore.id == store_id, store_scope_clause(user)
    ))
    if row is None:
        return None
    if row.owner_id != user.id and not _can_manage_shared_shopping(user):
        return None
    others = db.scalars(select(ShoppingStore).where(
        store_scope_clause(user), ShoppingStore.id != store_id
    )).all()
    if any(item.name.casefold() == name.casefold() for item in others):
        raise ValueError("Такой магазин уже есть")
    old_name = row.name
    row.name = name
    active = db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user), ShoppingItem.is_purchased.is_(False)
    )).all()
    for item in active:
        if item.store_name.casefold() == old_name.casefold():
            item.store_name = name
    db.commit()
    db.refresh(row)
    return {"id": row.id, "store_name": row.name}


def delete_store(db: Session, user: User, store_id: int) -> bool:
    row = db.scalar(select(ShoppingStore).where(
        ShoppingStore.id == store_id, store_scope_clause(user)
    ))
    if row is None:
        return False
    if row.owner_id != user.id and not _can_manage_shared_shopping(user):
        return False
    old_name = row.name
    active = db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user), ShoppingItem.is_purchased.is_(False)
    )).all()
    for item in active:
        if item.store_name.casefold() == old_name.casefold():
            item.store_name = ""
    db.delete(row)
    db.commit()
    return True


def list_items(
    db: Session, user: User, include_purchased: bool = True,
    search: str = "", store_name: str = "",
) -> list[ShoppingItem]:
    statement = select(ShoppingItem).where(_scope_clause(ShoppingItem, user))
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
    base = select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user),
        ShoppingItem.is_purchased.is_(True),
    )
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(
        base.order_by(ShoppingItem.purchased_at.desc(), ShoppingItem.id.desc())
        .limit(limit).offset(offset)
    ).all()
    return list(rows), total


def store_summary(db: Session, user: User) -> list[dict]:
    items = list(db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user)
    )).all())
    grouped: dict[str, dict] = {}
    no_store = {"store_name": "Без магазина", "active_count": 0,
                "purchased_count": 0, "total_count": 0,
                "latest_purchase_at": None, "latest_purchase_count": 0,
                "_latest_purchase_day": None}
    for item in items:
        key = item.store_name.strip().casefold()
        if not key:
            row = no_store
        else:
            row = grouped.setdefault(key, {
                "store_name": item.store_name.strip(), "active_count": 0,
                "purchased_count": 0, "total_count": 0,
                "latest_purchase_at": None, "latest_purchase_count": 0,
                "_latest_purchase_day": None,
            })
        row["total_count"] += 1
        row["purchased_count" if item.is_purchased else "active_count"] += 1
        if item.is_purchased and item.purchased_at is not None:
            day = item.purchased_at.date()
            latest_day = row.get("_latest_purchase_day")
            if latest_day is None or day > latest_day:
                row["_latest_purchase_day"] = day
                row["latest_purchase_at"] = item.purchased_at.isoformat()
                row["latest_purchase_count"] = 1
            elif day == latest_day:
                row["latest_purchase_count"] += 1
                current = row["latest_purchase_at"]
                if item.purchased_at > datetime.fromisoformat(current):
                    row["latest_purchase_at"] = item.purchased_at.isoformat()

    stores = db.scalars(select(ShoppingStore).where(store_scope_clause(user))
                        .order_by(ShoppingStore.name.asc())).all()
    result = []
    for store in stores:
        stats = grouped.get(store.name.casefold(), {})
        result.append({
            "store_id": store.id, "store_name": store.name,
            "active_count": stats.get("active_count", 0),
            "purchased_count": stats.get("purchased_count", 0),
            "total_count": stats.get("total_count", 0),
            "latest_purchase_at": stats.get("latest_purchase_at"),
            "latest_purchase_count": stats.get("latest_purchase_count", 0),
        })
    if no_store["total_count"]:
        no_store.pop("_latest_purchase_day", None)
        result.append(no_store)
    return result


def create_item(db: Session, user: User, payload: ShoppingItemCreate) -> ShoppingItem:
    item = ShoppingItem(
        family_id=user.family_id,
        created_by=user.id,
        workspace_owner_id=_workspace_owner_id(user),
        is_shared=(payload.is_shared if _can_manage_shared_shopping(user) else bool(getattr(user, "workspace_is_guest", False))),
        title=payload.title,
        quantity=payload.quantity,
        store_name=payload.store_name,
        notes=payload.notes,
    )
    db.add(item)
    _ensure_store(db, user, payload.store_name, is_shared=item.is_shared)
    db.commit()
    db.refresh(item)
    return item


def update_item(
    db: Session, user: User, item_id: int, payload: ShoppingItemUpdate
) -> ShoppingItem | None:
    item = db.scalar(
        select(ShoppingItem).where(
            ShoppingItem.id == item_id, _scope_clause(ShoppingItem, user)
        )
    )
    if item is None:
        return None
    changes = payload.model_dump(exclude_unset=True)
    if "is_shared" in changes and changes["is_shared"] != item.is_shared:
        if not _can_manage_shared_shopping(user):
            return None
    if getattr(user, "workspace_is_guest", False) and changes.get("is_shared") is False:
        return None
    for field, value in changes.items():
        setattr(item, field, value)
    if "is_purchased" in changes:
        item.purchased_at = datetime.utcnow() if item.is_purchased else None
    if "store_name" in changes:
        _ensure_store(
            db, user, item.store_name, is_shared=item.is_shared,
            scope_family_id=item.family_id, scope_owner_id=item.workspace_owner_id,
        )
    item.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(item)
    return item


def update_purchase_batch(db: Session, user: User, item_ids: list[int], is_purchased: bool) -> int | None:
    rows = list(db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user),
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
            ShoppingItem.id == item_id, _scope_clause(ShoppingItem, user)
        )
    )
    if item is None:
        return False
    if item.created_by != user.id and not _can_manage_shared_shopping(user):
        return False
    db.delete(item)
    db.commit()
    return True


def purchase_all_active_items(db: Session, user: User) -> int | None:
    """Mark every active item in the current family as purchased in one statement."""
    now = datetime.utcnow()
    try:
        result = db.execute(
            update(ShoppingItem)
            .where(
                _scope_clause(ShoppingItem, user),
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
    originals = list(db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user),
        ShoppingItem.id.in_(item_ids),
        ShoppingItem.is_purchased.is_(True),
    )).all())
    if len(originals) != len(item_ids):
        return None
    now = datetime.utcnow()
    copies = [
        ShoppingItem(
            family_id=item.family_id, workspace_owner_id=item.workspace_owner_id or _workspace_owner_id(user),
            created_by=user.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
            is_shared=item.is_shared,
            is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
        )
        for item in originals
    ]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies


def serialize_item(item: ShoppingItem, db: Session | None = None) -> dict:
    author = db.get(User, item.created_by) if db is not None else None
    return {
        "id": item.id,
        "title": item.title,
        "quantity": item.quantity,
        "store_name": item.store_name,
        "notes": item.notes,
        "is_purchased": item.is_purchased,
        "is_shared": item.is_shared,
        "purchased_at": item.purchased_at.isoformat() if item.purchased_at else None,
        "created_at": item.created_at.isoformat(),
        "created_by": item.created_by,
        "created_by_name": author.display_name if author is not None else None,
    }


def repeat_purchased_store(db: Session, user: User, store_name: str) -> list[ShoppingItem] | None:
    """Repeat all purchased rows from one store without modifying purchase history."""
    store_key = store_name.strip().casefold()
    history = list(db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user),
        ShoppingItem.is_purchased.is_(True),
    ).order_by(ShoppingItem.id.asc())).all())
    originals = [item for item in history if item.store_name.strip().casefold() == store_key]
    if not originals:
        return None
    now = datetime.utcnow()
    copies = [
        ShoppingItem(
            family_id=item.family_id, workspace_owner_id=item.workspace_owner_id or _workspace_owner_id(user),
            created_by=user.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
            is_shared=item.is_shared,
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
    query = select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user),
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
        family_id=item.family_id, workspace_owner_id=item.workspace_owner_id or _workspace_owner_id(user),
        created_by=user.id, title=item.title,
        quantity=item.quantity, store_name=item.store_name, notes=item.notes,
        is_shared=item.is_shared,
        is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
    ) for item in originals]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies


def repeat_latest_store_purchase(db: Session, user: User, store_name: str) -> list[ShoppingItem] | None:
    """Copy the most recent calendar-day purchase batch for one store."""
    store_key = store_name.strip().casefold()
    if not store_key:
        return None
    history = list(db.scalars(select(ShoppingItem).where(
        _scope_clause(ShoppingItem, user),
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
            family_id=item.family_id, workspace_owner_id=item.workspace_owner_id or _workspace_owner_id(user),
            created_by=user.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
            is_shared=item.is_shared,
            is_purchased=False, purchased_at=None, created_at=now, updated_at=now,
        )
        for item in originals
    ]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies



def checkout_active_items(
    db: Session, user: User, store_name: str, total: float, add_to_budget: bool,
    timezone_name: str = "Europe/Moscow", item_ids: list[int] | None = None,
    fund_account_id: int | None = None,
) -> dict | None:
    """Persist a receipt for the selected checked items (or all active items for legacy callers)."""
    from zoneinfo import ZoneInfo

    query = select(ShoppingItem).where(_scope_clause(ShoppingItem, user))
    if item_ids is not None:
        query = query.where(ShoppingItem.id.in_(item_ids), ShoppingItem.is_purchased.is_(True))
    else:
        query = query.where(ShoppingItem.is_purchased.is_(False))
    active = list(db.scalars(query.order_by(ShoppingItem.created_at, ShoppingItem.id)).all())
    if not active or (item_ids is not None and len(active) != len(item_ids)):
        return None

    scope_keys = {
        (item.family_id, item.workspace_owner_id if item.family_id is None else None)
        for item in active
    }
    if len(scope_keys) != 1:
        raise ValueError("Нельзя закрыть одним чеком товары из разных пространств")
    if len({item.is_shared for item in active}) != 1:
        raise ValueError("Разделите личные и общие товары на разные чеки")
    receipt_family_id = active[0].family_id
    receipt_owner_id = (
        active[0].workspace_owner_id or _workspace_owner_id(user)
        if receipt_family_id is None else None
    )
    receipt_is_shared = bool(
        getattr(user, "workspace_is_guest", False) or any(item.is_shared for item in active)
    )

    now_local = datetime.now(ZoneInfo(timezone_name))
    now = now_local.replace(tzinfo=None)
    transaction = None
    expense_category = "Продукты"
    try:
        if fund_account_id is not None:
            from ...modules.finance.service import list_accounts, SHOPPING_FUND_NAMES
            selected_fund = next((account for account in list_accounts(db, user)
                                  if account.id == fund_account_id and account.name in SHOPPING_FUND_NAMES), None)
            if selected_fund is None:
                raise ValueError("Выбранный фонд не найден")
            if selected_fund.family_id != receipt_family_id or (
                receipt_family_id is None and selected_fund.workspace_owner_id != receipt_owner_id
            ):
                raise ValueError("Фонд и список покупок принадлежат разным пространствам")
            expense_category = selected_fund.name
        if add_to_budget and receipt_family_id is None and fund_account_id is None:
            raise ValueError("Личный список не связан с семейным бюджетом. Выберите личный фонд или отключите запись расхода.")
        if add_to_budget and receipt_family_id is not None:
            period = get_or_create_current_period(
                db, receipt_family_id, today=now_local.date(), timezone_name=timezone_name
            )
            if period.status != "open":
                raise ValueError("Финансовый период закрыт. Откройте период или отключите запись расхода.")
            transaction = FinanceTransaction(
                family_id=receipt_family_id, period_id=period.id, user_id=user.id,
                workspace_owner_id=None, is_shared=receipt_is_shared,
                entry_type="expense", category=expense_category, amount=round(total, 2),
                comment=("Покупка · " + store_name if store_name else "Покупка · Family Center"),
                is_personal=False, is_salary_contribution=False,
                author_name=(user.display_name or user.username or "")[:120], occurred_at=now,
            )
            db.add(transaction)
            db.flush()

        if fund_account_id is not None:
            from ...modules.finance.service import spend_shopping_fund
            balance_after = spend_shopping_fund(
                db, user, fund_account_id, total,
                "Оплата чека" + ((" · " + store_name) if store_name else ""),
            )
            if balance_after is None:
                raise ValueError("Выбранный фонд не найден")

        receipt = ShoppingReceipt(
            family_id=receipt_family_id, created_by=user.id, paid_by_user_id=user.id,
            workspace_owner_id=receipt_owner_id, is_shared=receipt_is_shared,
            store_name=store_name, total=round(total, 2),
            finance_transaction_id=transaction.id if transaction else None,
            purchased_at=now,
        )
        db.add(receipt)
        _ensure_store(
            db, user, store_name, is_shared=receipt.is_shared,
            scope_family_id=receipt.family_id, scope_owner_id=receipt.workspace_owner_id,
        )
        db.flush()
        db.add_all([ShoppingReceiptLine(
            receipt_id=receipt.id, source_item_id=item.id, title=item.title,
            quantity=item.quantity, store_name=item.store_name, notes=item.notes,
        ) for item in active])
        for item in active:
            item.is_purchased = True
            item.purchased_at = item.purchased_at or now
            item.receipt_id = receipt.id
            item.updated_at = now
        db.commit()
        db.refresh(receipt)
        return serialize_receipt(db, receipt, include_items=True)
    except Exception:
        db.rollback()
        raise


def serialize_receipt(db: Session, receipt: ShoppingReceipt, include_items: bool = False) -> dict:
    lines = list(db.scalars(select(ShoppingReceiptLine).where(
        ShoppingReceiptLine.receipt_id == receipt.id,
    ).order_by(ShoppingReceiptLine.id)).all())
    payer = db.get(User, receipt.paid_by_user_id)
    creator = db.get(User, receipt.created_by)
    result = {
        "id": receipt.id, "store_name": receipt.store_name, "total": round(receipt.total, 2),
        "paid_by_user_id": receipt.paid_by_user_id,
        "paid_by_name": payer.display_name if payer is not None else None,
        "created_by": receipt.created_by,
        "created_by_name": creator.display_name if creator is not None else None,
        "is_shared": receipt.is_shared,
        "finance_transaction_id": receipt.finance_transaction_id,
        "purchased_at": receipt.purchased_at.isoformat(),
        "item_count": len(lines),
    }
    if include_items:
        result["items"] = [{
            "id": line.source_item_id, "title": line.title, "quantity": line.quantity,
            "store_name": line.store_name, "notes": line.notes, "is_purchased": True,
        } for line in lines]
    return result


def list_receipts(db: Session, user: User, limit: int = 30, offset: int = 0) -> tuple[list[dict], int]:
    base = select(ShoppingReceipt).where(_receipt_scope_clause(user))
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = db.scalars(base.order_by(ShoppingReceipt.purchased_at.desc(), ShoppingReceipt.id.desc())
                     .limit(limit).offset(offset)).all()
    return [serialize_receipt(db, row) for row in rows], total


def get_receipt(db: Session, user: User, receipt_id: int) -> dict | None:
    receipt = db.scalar(select(ShoppingReceipt).where(
        ShoppingReceipt.id == receipt_id, _receipt_scope_clause(user)
    ))
    return serialize_receipt(db, receipt, include_items=True) if receipt else None


def repeat_receipt(db: Session, user: User, receipt_id: int) -> list[ShoppingItem] | None:
    receipt = db.scalar(select(ShoppingReceipt).where(
        ShoppingReceipt.id == receipt_id, _receipt_scope_clause(user)
    ))
    if receipt is None:
        return None
    lines = list(db.scalars(select(ShoppingReceiptLine).where(
        ShoppingReceiptLine.receipt_id == receipt.id,
    ).order_by(ShoppingReceiptLine.id)).all())
    if not lines:
        return []
    now = datetime.utcnow()
    copies = [ShoppingItem(
        family_id=receipt.family_id, workspace_owner_id=receipt.workspace_owner_id or _workspace_owner_id(user),
        created_by=user.id, title=line.title,
        quantity=line.quantity, store_name=line.store_name, notes=line.notes,
        is_shared=receipt.is_shared or bool(getattr(user, "workspace_is_guest", False)),
        is_purchased=False, purchased_at=None, receipt_id=None,
        created_at=now, updated_at=now,
    ) for line in lines]
    db.add_all(copies)
    db.commit()
    for item in copies:
        db.refresh(item)
    return copies



def delete_receipts(db: Session, user: User) -> int:
    """Delete only the caller's visible receipt history; keep budget transactions intact."""
    receipts = list(db.scalars(
        select(ShoppingReceipt).where(
            _receipt_scope_clause(user),
            ShoppingReceipt.created_by == user.id,
        )
    ).all())
    if not receipts:
        return 0
    receipt_ids = [receipt.id for receipt in receipts]
    try:
        db.query(ShoppingReceiptLine).filter(
            ShoppingReceiptLine.receipt_id.in_(receipt_ids)
        ).delete(synchronize_session=False)
        db.query(ShoppingItem).filter(
            ShoppingItem.receipt_id.in_(receipt_ids)
        ).update({ShoppingItem.receipt_id: None}, synchronize_session=False)
        db.query(ShoppingReceipt).filter(
            ShoppingReceipt.id.in_(receipt_ids),
            ShoppingReceipt.created_by == user.id,
            _receipt_scope_clause(user),
        ).delete(synchronize_session=False)
        db.commit()
        return len(receipt_ids)
    except Exception:
        db.rollback()
        raise
