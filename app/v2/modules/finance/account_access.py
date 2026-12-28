"""Per-account access rules, including legacy per-user allow lists."""
from sqlalchemy import and_, func, or_
from ...core.workspaces import personal_workspace_scope, workspace_owner_id

from ..identity.models import User
from .models import FinanceAccount

def account_visibility_scope(user: User):
    """Match legacy account visibility: owner, explicit allow-list, else shared."""
    if not user.family_id:
        return personal_workspace_scope(
            FinanceAccount, user, shared_only=bool(getattr(user, "workspace_is_guest", False))
        )
    compact = func.replace(
        func.replace(
            func.replace(
                func.replace(FinanceAccount.allowed_users, " ", ""),
                "\t", "",
            ),
            "\n", "",
        ),
        "\r", "",
    )
    has_allow_list = compact != ""
    allow_listed = and_(
        has_allow_list,
        func.instr("," + compact + ",", f",{user.id},") > 0,
    )
    shared_without_allow_list = and_(
        ~has_allow_list,
        FinanceAccount.is_shared.is_(True),
    )
    if getattr(user, "workspace_is_guest", False):
        return or_(allow_listed, shared_without_allow_list)
    return or_(FinanceAccount.owner_id == user.id, allow_listed, shared_without_allow_list)


