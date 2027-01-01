from ...core.workspaces import has_workspace_permission, require_workspace_user
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from ..family.models import WorkspaceAccess
from . import service
from .schemas import ShoppingItemCreate, ShoppingItemUpdate, ShoppingBatchPurchase, ShoppingRepeatPayload, ShoppingRepeatDatePayload, ShoppingRepeatStorePayload, ShoppingCheckoutPayload, ShoppingStoreCreate, ShoppingStoreUpdate
from .intelligence import parse_voice_shopping
from ..push.service import send_push_to_user


def build_shopping_router(session_dependency):
    router = APIRouter(prefix="/api/v2/shopping/items", tags=["shopping"])
    current_user = require_workspace_user("shopping", session_dependency)

    @router.post("/checkout", status_code=status.HTTP_201_CREATED)
    def checkout_items(
        request: Request, payload: ShoppingCheckoutPayload, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if (payload.add_to_budget or payload.fund_account_id is not None) and not has_workspace_permission(user, "finance"):
            raise HTTPException(status_code=403, detail="Для списания в бюджет нужны права на финансы")
        try:
            result = service.checkout_active_items(
                db, user, payload.store_name, payload.receipt_total,
                payload.add_to_budget, request.app.state.settings.timezone_name,
                item_ids=payload.item_ids, fund_account_id=payload.fund_account_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if result is None:
            raise HTTPException(status_code=409, detail="В активном списке нет товаров для закрытия")
        return result

    @router.get("/receipts")
    def get_receipts(
        limit: int = Query(default=30, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        items, total = service.list_receipts(db, user, limit, offset)
        return {"items": items, "total": total, "limit": limit, "offset": offset}

    @router.delete("/receipts")
    def delete_receipts(
        _csrf=Depends(require_csrf), user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return {"deleted_count": service.delete_receipts(db, user)}

    @router.get("/receipts/{receipt_id}")
    def get_receipt(
        receipt_id: int, user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        result = service.get_receipt(db, user, receipt_id)
        if result is None:
            raise HTTPException(status_code=404, detail="Чек не найден")
        return result

    @router.post("/receipts/{receipt_id}/repeat", status_code=status.HTTP_201_CREATED)
    def repeat_receipt(
        receipt_id: int, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        items = service.repeat_receipt(db, user, receipt_id)
        if items is None:
            raise HTTPException(status_code=404, detail="Чек не найден")
        return {"items": [service.serialize_item(item, db) for item in items], "created_count": len(items)}

    @router.get("")
    def get_items(
        include_purchased: bool = Query(default=True),
        q: str = Query(default="", max_length=120),
        store: str = Query(default="", max_length=120),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        items = service.list_items(db, user, include_purchased, q, store)
        return {"items": [service.serialize_item(item, db) for item in items]}

    @router.post("/voice-parse")
    def parse_voice(payload: dict, user: User = Depends(current_user)):
        phrase = str(payload.get("phrase", ""))[:2000]
        return {"items": parse_voice_shopping(phrase)}

    @router.get("/suggestions")
    def get_product_suggestions(
        q: str = Query(default="", min_length=1, max_length=80),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        return {"items": service.suggest_products(db, user, q)}

    @router.get("/stores")
    def get_stores(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": service.list_stores(db, user)}

    @router.post("/stores", status_code=status.HTTP_201_CREATED)
    def post_store(
        payload: ShoppingStoreCreate, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        try:
            return service.create_store(db, user, payload.name)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.patch("/stores/{store_id}")
    def patch_store(
        store_id: int, payload: ShoppingStoreUpdate, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        try:
            result = service.update_store(db, user, store_id, payload.name)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if result is None:
            raise HTTPException(status_code=404, detail="Магазин не найден")
        return result

    @router.delete("/stores/{store_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_store(
        store_id: int, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        if not service.delete_store(db, user, store_id):
            raise HTTPException(status_code=404, detail="Магазин не найден")
        return None

    @router.get("/stores/summary")
    def get_store_summary(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": service.store_summary(db, user)}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_item(
        payload: ShoppingItemCreate,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        try:
            item = service.create_item(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item.is_shared:
            if user.family_id is not None:
                recipients = db.scalars(select(User.id).where(User.family_id == user.family_id, User.id != user.id)).all()
            else:
                owner_id = getattr(user, "workspace_owner_id", None) or user.id
                recipients = db.scalars(select(WorkspaceAccess.member_id).where(WorkspaceAccess.owner_id == owner_id, WorkspaceAccess.is_active.is_(True), WorkspaceAccess.can_shopping.is_(True), WorkspaceAccess.member_id != user.id)).all()
            for recipient_id in recipients:
                send_push_to_user(db, recipient_id, "🛒 Новая покупка в списке", item.title, "/?section=shopping", "shopping")
        return service.serialize_item(item, db)

    @router.get("/history")
    def get_history(
        limit: int = Query(default=30, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        items, total = service.list_history(db, user, limit, offset)
        return {
            "items": [service.serialize_item(item, db) for item in items],
            "total": total,
            "limit": limit,
            "offset": offset,
        }


    @router.post("/history/repeat", status_code=status.HTTP_201_CREATED)
    def repeat_history_items(
        payload: ShoppingRepeatPayload, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        items = service.repeat_purchased_items(db, user, payload.item_ids)
        if items is None:
            raise HTTPException(status_code=404, detail="Одна или несколько покупок не найдены в истории")
        return {"items": [service.serialize_item(item, db) for item in items], "created_count": len(items)}

    @router.post("/history/repeat-date", status_code=status.HTTP_201_CREATED)
    def repeat_history_date(
        payload: ShoppingRepeatDatePayload, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        items = service.repeat_purchase_date(db, user, payload.purchase_date, payload.store_name)
        if items is None:
            raise HTTPException(status_code=404, detail="За выбранную дату нет покупок по заданным условиям")
        return {"items": [service.serialize_item(item, db) for item in items], "created_count": len(items)}

    @router.post("/history/repeat-latest-store", status_code=status.HTTP_201_CREATED)
    def repeat_latest_history_store(
        payload: ShoppingRepeatStorePayload, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        items = service.repeat_latest_store_purchase(db, user, payload.store_name)
        if items is None:
            raise HTTPException(status_code=404, detail="Для этого магазина нет истории покупок с датой")
        return {"items": [service.serialize_item(item, db) for item in items], "created_count": len(items)}

    @router.post("/history/repeat-store", status_code=status.HTTP_201_CREATED)
    def repeat_history_store(
        payload: ShoppingRepeatStorePayload, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        items = service.repeat_purchased_store(db, user, payload.store_name)
        if items is None:
            raise HTTPException(status_code=404, detail="В истории этого магазина нет покупок")
        return {"items": [service.serialize_item(item, db) for item in items], "created_count": len(items)}

    @router.post("/purchase-batch")
    def post_purchase_batch(payload: ShoppingBatchPurchase, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        count = service.update_purchase_batch(db, user, payload.item_ids, payload.is_purchased)
        if count is None:
            raise HTTPException(status_code=404, detail="Один или несколько товаров не найдены")
        return {"updated_count": count, "is_purchased": payload.is_purchased}


    @router.post("/purchase-all")
    def post_purchase_all(_csrf=Depends(require_csrf),
                          user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        count = service.purchase_all_active_items(db, user)
        if count is None:
            raise HTTPException(status_code=404, detail="Семейный список покупок недоступен")
        return {"updated_count": count, "is_purchased": True}

    @router.patch("/{item_id}")
    def patch_item(
        item_id: int,
        payload: ShoppingItemUpdate,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        item = service.update_item(db, user, item_id, payload)
        if item is None:
            raise HTTPException(status_code=404, detail="Товар не найден")
        return service.serialize_item(item, db)

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def remove_item(
        item_id: int,
        _csrf=Depends(require_csrf),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        if not service.delete_item(db, user, item_id):
            raise HTTPException(status_code=404, detail="Товар не найден")
        return None

    return router
