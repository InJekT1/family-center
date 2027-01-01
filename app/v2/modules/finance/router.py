from datetime import datetime
from zoneinfo import ZoneInfo
from ...core.workspaces import require_workspace_user, workspace_owner_id
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status, Request
from sqlalchemy.orm import Session
from pydantic import ValidationError
from functools import wraps
import inspect
from ..identity.auth import require_csrf
from ..identity.models import User
from ..family.models import WorkspaceAccess
from . import service
from .schemas import FinanceTransactionCreate, FinanceTransactionUpdate, FinanceCategoryCreate, FinanceCategoryUpdate, FinanceAccountCreate, FinanceAccountUpdate, FinanceMandatoryCreate, FinanceMandatoryUpdate, FinanceCycleUpdate, FinanceAccountAdjust, FinanceAccountTransferCreate, FinancePeriodClose


def build_finance_router(session_dependency):
    router = APIRouter(prefix="/api/v2/finance", tags=["finance"])
    current_user = require_workspace_user("finance", session_dependency)

    @router.get("/summary")
    def summary(request: Request, user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if not user.family_id:
            timezone_name = request.app.state.settings.timezone_name
            today = datetime.now(ZoneInfo(timezone_name)).date()
            period = service.get_or_create_user_period(
                db, user, today=today, timezone_name=timezone_name
            )
            _, cycle_mode = service.configured_cycle_settings(
                db, owner_id=workspace_owner_id(user)
            )
            income_period = (
                service.get_or_create_transaction_period(
                    db, user, "income", today, timezone_name
                ) if cycle_mode == "salary_overlap" else period
            )
            income_rows = [
                item for item in service.list_transactions(db, user, income_period.id)
                if item.entry_type == "income"
            ]
            expense_rows = [
                item for item in service.list_transactions(db, user, period.id)
                if item.entry_type == "expense"
            ]
            transactions = income_rows + expense_rows
            active_workspace_members = db.query(WorkspaceAccess).filter(
                WorkspaceAccess.owner_id == workspace_owner_id(user),
                WorkspaceAccess.is_active.is_(True),
            ).count()
            personal_expense = sum(
                x.amount for x in transactions
                if x.entry_type == "expense" and (
                    x.is_personal if active_workspace_members else True
                )
            )
            return {
                "period": service.serialize_period(period),
                "income": round(sum(x.amount for x in transactions if x.entry_type == "income"), 2),
                "expense": round(sum(x.amount for x in transactions if x.entry_type == "expense"), 2),
                "balance": round(sum(x.amount if x.entry_type == "income" else -x.amount for x in transactions), 2),
                "personal_income": round(sum(x.amount for x in transactions if x.entry_type == "income" and x.is_personal), 2),
                # Without invited participants all expenses are personal by definition.
                # Once the workspace is shared, only explicitly personal expenses
                # belong in this separate subtotal.
                "personal_expense": round(personal_expense, 2),
                "transactions": [serialize_transaction(x) for x in transactions],
                "categories": [{"id": x.id, "entry_type": x.entry_type, "name": x.name}
                               for x in service.list_categories(db, user)],
            }
        timezone_name = request.app.state.settings.timezone_name
        today = datetime.now(ZoneInfo(timezone_name)).date()
        period = service.get_or_create_current_period(
            db, user.family_id, today=today, timezone_name=timezone_name
        )
        _, cycle_mode = service.configured_cycle_settings(
            db, family_id=user.family_id, owner_id=workspace_owner_id(user)
        )
        income_period = (
            service.get_or_create_transaction_period(
                db, user, "income", today, timezone_name
            ) if cycle_mode == "salary_overlap" else period
        )
        # In salary-overlap mode income is attached to the calendar month's
        # income window, while expenses remain in the shifted current cycle.
        income_rows = [
            item for item in service.list_transactions(db, user, income_period.id)
            if item.entry_type == "income"
        ]
        expense_rows = [
            item for item in service.list_transactions(db, user, period.id)
            if item.entry_type == "expense"
        ]
        transactions = income_rows + expense_rows
        shared = [item for item in transactions if (
            item.family_id == user.family_id and not item.is_personal
        )]
        personal = [item for item in transactions if (
            item.family_id is None or (
                item.is_personal and (item.user_id == user.id or item.is_shared)
            )
        )]
        return {
            "period": service.serialize_period(period),
            "income": round(sum(x.amount for x in shared if x.entry_type == "income"), 2),
            "expense": round(sum(x.amount for x in shared if x.entry_type == "expense"), 2),
            "balance": round(sum(x.amount if x.entry_type == "income" else -x.amount for x in shared), 2),
            "personal_income": round(sum(x.amount for x in personal if x.entry_type == "income"), 2),
            "personal_expense": round(sum(x.amount for x in personal if x.entry_type == "expense"), 2),
            "transactions": [serialize_transaction(x) for x in transactions if (
                x.family_id is None or not x.is_personal or x.user_id == user.id or x.is_shared
            )],
            "categories": [{"id": x.id, "entry_type": x.entry_type, "name": x.name} for x in service.list_categories(db, user)],
        }

    @router.get("/transactions")
    def get_transactions(period_id: int | None = None, user: User = Depends(current_user),
                         db: Session = Depends(session_dependency)):
        return {"items": [serialize_transaction(item) for item in service.list_transactions(db, user, period_id)]}

    @router.get("/transactions/archive")
    def get_archived_transactions(limit: int = Query(default=100, ge=1, le=200),
                                  offset: int = Query(default=0, ge=0),
                                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": [
            serialize_transaction(item)
            for item in service.list_archived_transactions(db, user, limit, offset)
        ]}

    @router.get("/forecast")
    def get_spending_forecast(request: Request, user: User = Depends(current_user),
                              db: Session = Depends(session_dependency)):
        return service.spending_forecast(db, user, request.app.state.settings.timezone_name)

    @router.get("/trend")
    def trend(request: Request, months: int = 12,
              user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        if months < 1 or months > 36:
            raise HTTPException(status_code=422, detail="Период аналитики должен быть от 1 до 36 месяцев")
        return service.monthly_trend(db, user, months, request.app.state.settings.timezone_name)

    @router.get("/breakdown")
    def breakdown(period_id: int | None = None, user: User = Depends(current_user),
                  db: Session = Depends(session_dependency)):
        try:
            return service.period_breakdown(db, user, period_id)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @router.get("/cycle")
    def get_cycle(request: Request, user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return service.cycle_summary(db, user, request.app.state.settings.timezone_name)

    @router.put("/cycle")
    def put_cycle(payload: FinanceCycleUpdate, _csrf=Depends(require_csrf),
                  user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            return service.update_cycle(db, user, payload)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.post("/transactions", status_code=status.HTTP_201_CREATED)
    def post_transaction(request: Request, payload: FinanceTransactionCreate, _csrf=Depends(require_csrf),
                         user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            return serialize_transaction(service.create_transaction(db, user, payload, request.app.state.settings.timezone_name))
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc


    @router.patch("/transactions/{transaction_id}")
    def patch_transaction(request: Request, transaction_id: int, payload: FinanceTransactionUpdate,
                          _csrf=Depends(require_csrf), user: User = Depends(current_user),
                          db: Session = Depends(session_dependency)):
        try:
            item = service.update_transaction(
                db, user, transaction_id, payload,
                request.app.state.settings.timezone_name,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors(include_context=False)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Операция не найдена")
        return serialize_transaction(item)

    @router.delete("/transactions/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_transaction(transaction_id: int, _csrf=Depends(require_csrf),
                           user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.archive_transaction(db, user, transaction_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Операция не найдена")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.post("/categories", status_code=status.HTTP_201_CREATED)
    def post_category(payload: FinanceCategoryCreate, _csrf=Depends(require_csrf),
                      user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.create_category(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        return {"id": item.id, "entry_type": item.entry_type, "name": item.name}

    @router.patch("/categories/{category_id}")
    def patch_category(category_id: int, payload: FinanceCategoryUpdate,
                       _csrf=Depends(require_csrf), user: User = Depends(current_user),
                       db: Session = Depends(session_dependency)):
        try:
            item = service.update_category(db, user, category_id, payload)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Категория не найдена")
        return {"id": item.id, "entry_type": item.entry_type, "name": item.name}

    @router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_category(category_id: int, _csrf=Depends(require_csrf),
                        user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.deactivate_category(db, user, category_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Категория не найдена")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.get("/accounts")
    def get_accounts(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": [
            {"id": x.id, "name": x.name, "balance": x.balance, "target_amount": x.target_amount,
             "target_progress_percent": min(100, round(x.balance / x.target_amount * 100, 1)) if x.target_amount > 0 else None,
             "target_remaining": round(max(0, x.target_amount - x.balance), 2) if x.target_amount > 0 else None,
             "target_reached": bool(x.target_amount > 0 and x.balance >= x.target_amount),
             "is_shared": x.is_shared, "owner_id": x.owner_id,
             "sub_tag": x.sub_tag, "is_main": x.is_main,
             "months_to_goal": x.months_to_goal,
             "allocation_percent": x.allocation_percent,
             "is_manual_percent": x.is_manual_percent}
            for x in service.list_accounts(db, user) if x.name != "Общий бюджет"
        ]}

    @router.get("/accounts/shopping-funds")
    def get_shopping_funds(request: Request, user: User = Depends(current_user),
                           db: Session = Depends(session_dependency)):
        timezone_name = request.app.state.settings.timezone_name
        # Opening the dedicated funds screen is an explicit finance setup action:
        # provision the default fund accounts once, then return a read-only snapshot.
        service.ensure_shopping_funds(db, user, timezone_name)
        return service.list_shopping_funds_snapshot(db, user, timezone_name)

    @router.post("/accounts/shopping-funds/{account_id}/topup")
    def topup_shopping_fund(request: Request, account_id: int, payload: FinanceAccountAdjust,
                            _csrf=Depends(require_csrf), user: User = Depends(current_user),
                            db: Session = Depends(session_dependency)):
        if payload.action != "add":
            raise HTTPException(status_code=422, detail="Пополнение должно быть зачислением")
        try:
            result = service.transfer_general_budget_to_fund(
                db, user, account_id, payload.amount,
                request.app.state.settings.timezone_name,
            )
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if result is None:
            raise HTTPException(status_code=404, detail="Целевой фонд не найден")
        return result

    @router.post("/accounts/{account_id}/spend")
    def spend_fund_and_record_expense(
        request: Request, account_id: int, payload: FinanceAccountAdjust,
        _csrf=Depends(require_csrf), user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        if payload.action != "subtract":
            raise HTTPException(status_code=422, detail="Для покупки доступно только списание")
        account = next((item for item in service.list_accounts(db, user)
                        if item.id == account_id and item.name in {"Продукты", "Дом и быт"}), None)
        if account is None:
            raise HTTPException(status_code=404, detail="Фонд покупок не найден")
        balance = service.spend_shopping_fund(
            db, user, account.id, payload.amount, payload.comment
        )
        if balance is None:
            db.rollback()
            raise HTTPException(status_code=409, detail="Недостаточно средств в фонде «" + account.name + "»")
        try:
            transaction = service.create_transaction(
                db, user,
                FinanceTransactionCreate(
                    entry_type="expense", category=account.name,
                    amount=payload.amount, comment=payload.comment,
                    is_shared=account.is_shared,
                ),
                request.app.state.settings.timezone_name,
                commit=False,
            )
            db.commit()
        except ValueError as exc:
            db.rollback()
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except Exception:
            db.rollback()
            raise
        return {
            "account_id": account.id, "account_name": account.name,
            "balance": round(float(balance), 2),
            "transaction": serialize_transaction(transaction),
        }

    @router.post("/accounts/transfer")
    def post_account_transfer(payload: FinanceAccountTransferCreate, _csrf=Depends(require_csrf),
                              user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.transfer_between_accounts(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Счёт не найден")
        return {key: value.isoformat() if hasattr(value, "isoformat") else value
                for key, value in item.items()}

    @router.get("/accounts/{account_id}/history")
    def get_account_history(account_id: int, user: User = Depends(current_user),
                            db: Session = Depends(session_dependency)):
        items = service.list_account_entries(db, user, account_id)
        if items is None:
            raise HTTPException(status_code=404, detail="Счёт не найден")
        return {"items": [
            {"id": x.id, "action": x.action, "amount": x.amount, "balance_after": x.balance_after,
             "comment": x.comment, "user_id": x.user_id, "transfer_id": x.transfer_id,
             "created_at": x.created_at.isoformat()}
            for x in items
        ]}

    @router.post("/accounts/{account_id}/adjust")
    def post_account_adjust(account_id: int, payload: FinanceAccountAdjust, _csrf=Depends(require_csrf),
                            user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.adjust_account(db, user, account_id, payload.action, payload.amount, payload.comment)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Счёт не найден")
        return {"id": item.id, "name": item.name, "balance": item.balance,
                "target_amount": item.target_amount, "is_shared": item.is_shared}

    @router.post("/accounts", status_code=status.HTTP_201_CREATED)
    def post_account(payload: FinanceAccountCreate, _csrf=Depends(require_csrf),
                     user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.create_account(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"id": item.id, "name": item.name, "balance": item.balance,
                "target_amount": item.target_amount, "is_shared": item.is_shared}

    @router.patch("/accounts/{account_id}")
    def patch_account(account_id: int, payload: FinanceAccountUpdate,
                      _csrf=Depends(require_csrf), user: User = Depends(current_user),
                      db: Session = Depends(session_dependency)):
        try:
            item = service.update_account(db, user, account_id, payload)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Счёт не найден")
        return {"id": item.id, "name": item.name, "balance": item.balance,
                "target_amount": item.target_amount, "is_shared": item.is_shared}

    @router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_account(account_id: int, _csrf=Depends(require_csrf),
                       user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.deactivate_account(db, user, account_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Счёт не найден")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.get("/mandatory")
    def get_mandatory(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": [
            {"id": x.id, "title": x.title, "expected_amount": x.expected_amount,
             "due_day": x.due_day, "category": x.category, "is_shared": x.is_shared,
             "owner_id": x.owner_id}
            for x in service.list_mandatory(db, user)
        ]}


    @router.get("/mandatory/overview")
    def get_mandatory_overview(
        request: Request,
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return service.mandatory_overview(
            db, user, request.app.state.settings.timezone_name
        )

    @router.get("/mandatory/runs")
    def get_mandatory_runs(request: Request, user: User = Depends(current_user),
                           db: Session = Depends(session_dependency)):
        period = service.get_or_create_user_period(
            db, user, timezone_name=request.app.state.settings.timezone_name
        )
        return {"items": [
            {"id": x.id, "mandatory_payment_id": x.mandatory_payment_id,
             "period_id": x.period_id, "transaction_id": x.transaction_id,
             "paid_by": x.paid_by, "paid_at": x.paid_at.isoformat()}
            for x in service.list_mandatory_runs(db, user, period.id)
        ]}

    @router.patch("/mandatory/{payment_id}")
    def patch_mandatory(payment_id: int, payload: FinanceMandatoryUpdate,
                        _csrf=Depends(require_csrf), user: User = Depends(current_user),
                        db: Session = Depends(session_dependency)):
        try:
            item = service.update_mandatory(db, user, payment_id, payload)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Обязательный платёж не найден")
        return {"id": item.id, "title": item.title, "expected_amount": item.expected_amount,
                "due_day": item.due_day, "category": item.category, "is_shared": item.is_shared}

    @router.delete("/mandatory/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_mandatory(payment_id: int, _csrf=Depends(require_csrf),
                         user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.deactivate_mandatory(db, user, payment_id)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if item is None:
            raise HTTPException(status_code=404, detail="Обязательный платёж не найден")
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    @router.post("/mandatory/{payment_id}/pay")
    def post_mandatory_pay(request: Request, payment_id: int, _csrf=Depends(require_csrf),
                           user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            run = service.pay_mandatory(db, user, payment_id, request.app.state.settings.timezone_name)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        if run is None:
            raise HTTPException(status_code=404, detail="Обязательный платёж не найден")
        return {"id": run.id, "mandatory_payment_id": run.mandatory_payment_id,
                "period_id": run.period_id, "transaction_id": run.transaction_id,
                "paid_by": run.paid_by, "paid_at": run.paid_at.isoformat()}

    @router.post("/mandatory", status_code=status.HTTP_201_CREATED)
    def post_mandatory(payload: FinanceMandatoryCreate, _csrf=Depends(require_csrf),
                       user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        try:
            item = service.create_mandatory(db, user, payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        return {"id": item.id, "title": item.title, "expected_amount": item.expected_amount,
                "due_day": item.due_day, "category": item.category, "is_shared": item.is_shared}

    @router.get("/periods/archive")
    def get_closed_periods_archive(user: User = Depends(current_user),
                                   db: Session = Depends(session_dependency),
                                   limit: int = Query(default=100, ge=1, le=100),
                                   offset: int = Query(default=0, ge=0)):
        try:
            items = service.list_closed_periods_archive(db, user, limit=limit, offset=offset)
            return {"items": [service.serialize_period(item) for item in items]}
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors(include_context=False)) from exc

    @router.get("/period/close-preview")
    def get_close_preview(request: Request, user: User = Depends(current_user),
                          db: Session = Depends(session_dependency)):
        try:
            return service.close_period_preview(db, user, request.app.state.settings.timezone_name)
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/period/close")
    def post_close(request: Request, payload: FinancePeriodClose | None = None,
                   _csrf=Depends(require_csrf), user: User = Depends(current_user),
                   db: Session = Depends(session_dependency)):
        try:
            return service.serialize_period(service.close_period(
                db, user, request.app.state.settings.timezone_name, payload
            ))
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors(include_context=False)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @router.post("/period/reopen")
    def post_reopen(request: Request, _csrf=Depends(require_csrf), user: User = Depends(current_user),
                    db: Session = Depends(session_dependency)):
        try:
            return service.serialize_period(service.reopen_period(
                db, user, request.app.state.settings.timezone_name
            ))
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    # Normalize service-level Pydantic validation failures across finance endpoints.
    for route in router.routes:
        if not hasattr(route, "dependant") or not hasattr(route, "endpoint"):
            continue
        endpoint = route.endpoint
        @wraps(endpoint)
        async def validation_guard(*args, _endpoint=endpoint, **kwargs):
            try:
                result = _endpoint(*args, **kwargs)
                if inspect.isawaitable(result):
                    result = await result
                return result
            except ValidationError as exc:
                raise HTTPException(status_code=422, detail=exc.errors(include_context=False)) from exc
        route.endpoint = validation_guard
        route.dependant.call = validation_guard

    return router


def serialize_transaction(item):
    return {"id": item.id, "entry_type": item.entry_type, "category": item.category, "amount": item.amount,
            "comment": item.comment, "is_personal": item.is_personal, "is_shared": item.is_shared,
            "is_salary_contribution": item.is_salary_contribution, "is_archived": item.is_archived,
            "author_name": item.author_name,
            "user_id": item.user_id, "occurred_at": item.occurred_at.isoformat()}
