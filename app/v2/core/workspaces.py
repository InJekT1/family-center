"""Workspace selection and module-level ACL dependencies.

The selected workspace owner is supplied through X-Workspace-Owner-ID. Omitting
the header always selects the authenticated user's personal workspace.
"""
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..modules.family.models import WorkspaceAccess
from ..modules.identity.dependencies import build_current_user_dependency
from ..modules.identity.models import User


MODULE_PERMISSION_FIELDS = {
    "shopping": "can_shopping",
    "meals": "can_shopping",
    "recipes": "can_recipes",
    "finance": "can_finance",
    "tasks": "can_tasks",
    "calendar": "can_tasks",
    "auto": "can_auto",
    "home": "can_home",
    "health": "can_health",
    "chat": "can_chat",
}


@dataclass(frozen=True)
class WorkspaceContext:
    """Resolved data owner and the authenticated user's authority in that space."""

    owner_id: int
    member_id: int
    is_owner: bool
    module_name: str
    access_id: int | None = None


def require_module_access(module_name: str, session_dependency):
    """Build a FastAPI dependency enforcing access to a selected owner workspace.

    Personal space is the safe default. A foreign workspace is accessible only
    through an active WorkspaceAccess row with the matching module permission.
    """
    permission_field = MODULE_PERMISSION_FIELDS.get(module_name)
    if permission_field is None:
        raise ValueError(f"Unknown workspace module: {module_name}")

    current_user = build_current_user_dependency(session_dependency)

    def dependency(
        owner_id: int | None = Header(default=None, alias="X-Workspace-Owner-ID"),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ) -> WorkspaceContext:
        selected_owner_id = user.id if owner_id is None else owner_id
        if selected_owner_id == user.id:
            return WorkspaceContext(
                owner_id=user.id,
                member_id=user.id,
                is_owner=True,
                module_name=module_name,
            )

        access = db.scalar(
            select(WorkspaceAccess).where(
                WorkspaceAccess.owner_id == selected_owner_id,
                WorkspaceAccess.member_id == user.id,
                WorkspaceAccess.is_active.is_(True),
            )
        )
        if access is None:
            # Do not disclose whether an arbitrary user has a workspace.
            raise HTTPException(status_code=404, detail="Пространство не найдено")
        if not getattr(access, permission_field):
            raise HTTPException(status_code=403, detail="Нет доступа к этому разделу")

        return WorkspaceContext(
            owner_id=selected_owner_id,
            member_id=user.id,
            is_owner=False,
            module_name=module_name,
            access_id=access.id,
        )

    return dependency
