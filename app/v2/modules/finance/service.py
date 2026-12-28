import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import and_, update, func, or_
from sqlalchemy.orm import Session
from ..identity.models import User
from ...core.workspaces import personal_workspace_scope, workspace_owner_id
from .models import FinanceCategory, FinancePeriod, FinanceTransaction, FinanceAccount, FinanceMandatoryPayment, FinanceIncomeSchedule, FinanceAccountEntry, FinanceAccountTransfer, FinanceMandatoryPaymentRun
from .schemas import FinanceTransactionCreate, FinanceTransactionUpdate, FinanceCategoryCreate, FinanceCategoryUpdate, FinanceAccountCreate, FinanceAccountUpdate, FinanceMandatoryCreate, FinanceCycleUpdate, FinanceAccountTransferCreate, FinanceMandatoryUpdate

from .period_rules import month_day as _month_day, period_bounds, configured_close_day
from .constants import SHOPPING_FUND_NAMES
from .account_access import account_visibility_scope as _account_visibility_scope


from .common import (
    get_or_create_current_period, get_or_create_user_period, list_transactions,
    serialize_period, _account_scope, _can_manage_shared_finance,
    _shared_or_owned_scope, _mandatory_scope,
)


# Account, shopping-fund and mandatory-payment operations are separated to keep
# the finance service focused while preserving its public import surface.
def list_accounts(*args, **kwargs):
    from .account_service import list_accounts as implementation
    return implementation(*args, **kwargs)

def ensure_shopping_funds(*args, **kwargs):
    from .account_service import ensure_shopping_funds as implementation
    return implementation(*args, **kwargs)

def transfer_general_budget_to_fund(*args, **kwargs):
    from .account_service import transfer_general_budget_to_fund as implementation
    return implementation(*args, **kwargs)

def spend_shopping_fund(*args, **kwargs):
    from .account_service import spend_shopping_fund as implementation
    return implementation(*args, **kwargs)

def adjust_account(*args, **kwargs):
    from .account_service import adjust_account as implementation
    return implementation(*args, **kwargs)

def transfer_between_accounts(*args, **kwargs):
    from .account_service import transfer_between_accounts as implementation
    return implementation(*args, **kwargs)

def list_account_entries(*args, **kwargs):
    from .account_service import list_account_entries as implementation
    return implementation(*args, **kwargs)

def list_mandatory(*args, **kwargs):
    from .account_service import list_mandatory as implementation
    return implementation(*args, **kwargs)

# Reporting and scheduled-payment operations live in a separate module.
def mandatory_overview(*args, **kwargs):
    from .analytics import mandatory_overview as implementation
    return implementation(*args, **kwargs)

def spending_forecast(*args, **kwargs):
    from .analytics import spending_forecast as implementation
    return implementation(*args, **kwargs)

def monthly_trend(*args, **kwargs):
    from .analytics import monthly_trend as implementation
    return implementation(*args, **kwargs)

def list_mandatory_runs(*args, **kwargs):
    from .analytics import list_mandatory_runs as implementation
    return implementation(*args, **kwargs)

def pay_mandatory(*args, **kwargs):
    from .analytics import pay_mandatory as implementation
    return implementation(*args, **kwargs)
