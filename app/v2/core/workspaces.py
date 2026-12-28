"""Workspace selection and module-level ACL dependencies.

The selected workspace owner is supplied through X-Workspace-Owner-ID. Omitting
the header always selects the authenticated user's personal workspace.
"""
from dataclasses import dataclass
from types import SimpleNamespace

from fastapi import Depends, Header, HTTPException
from sqlalchemy import and_, select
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


def workspace_owner_id(user) -> int:
    """Return the selected workspace owner, never the acting member.

    The authenticated user ID remains the author/actor identity. This helper is
    only for data ownership and personal-scope predicates.
    """
    return int(getattr(user, "workspace_owner_id", user.id) or user.id)


def personal_workspace_scope(model, user, *, shared_only: bool = False):
    """Build the personal-row predicate for the selected workspace.

    Family rows are intentionally excluded; callers combine this predicate with
    their existing family scope. Guest reads can request shared rows only.
    """
    conditions = [
        model.family_id.is_(None),
        model.workspace_owner_id == workspace_owner_id(user),
    ]
    if shared_only and hasattr(model, "is_shared"):
        conditions.append(model.is_shared.is_(True))
    return and_(*conditions)


def has_workspace_permission(user, module_name: str) -> bool:
    """Check a secondary module permission for cross-module workflows.

    Workspace owners have full authority in their own space. Projected member
    users carry only the permission set granted by the owner.
    """
    if module_name not in MODULE_PERMISSION_FIELDS:
        raise ValueError(f"Unknown workspace module: {module_name}")
    permissions = getattr(user, "workspace_permissions", None)
    if permissions is None:
        return True
    return bool(permissions.get(module_name, False))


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
        owner = db.get(User, selected_owner_id)
        if owner is None or (owner.family_id is not None and not owner.is_admin):
            raise HTTPException(status_code=404, detail="Пространство не найдено")

        return WorkspaceContext(
            owner_id=selected_owner_id,
            member_id=user.id,
            is_owner=False,
            module_name=module_name,
            access_id=access.id,
        )

    return dependency


def require_workspace_user(module_name: str, session_dependency):
    """Resolve selected workspace and preserve the authenticated actor ID.

    Services use user.id as actor/creator and workspace_owner_id as the
    personal data boundary. For a member view, family_id mirrors the selected
    owner's family (and remains None for a standalone personal workspace),
    while id always remains the signed-in member. Personal-row queries must
    combine family_id IS NULL with the selected workspace_owner_id.
    """
    current_user = build_current_user_dependency(session_dependency)
    access_dependency = require_module_access(module_name, session_dependency)

    def dependency(
        context: WorkspaceContext = Depends(access_dependency),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        if context.is_owner:
            # A user who has invited members is the authority for shared rows
            # in their workspace; ordinary family members retain family-admin
            # semantics for records created by other people.
            user.workspace_is_guest = False
            # Only a standalone account or a family administrator owns the
            # family-wide workspace. An ordinary member cannot gain family
            # administration merely by inviting an external account.
            user.workspace_is_owner = user.family_id is None or bool(user.is_admin)
            user.workspace_owner_id = user.id
            return user
        owner = db.get(User, context.owner_id)
        if owner is None:
            raise HTTPException(status_code=404, detail="Пространство не найдено")
        access = db.get(WorkspaceAccess, context.access_id)
        if access is None or not access.is_active:
            raise HTTPException(status_code=404, detail="Пространство не найдено")
        permissions = {
            module: bool(getattr(access, field))
            for module, field in MODULE_PERMISSION_FIELDS.items()
        }
        return SimpleNamespace(
            # A guest's admin flag belongs to their own family, not the
            # selected owner's family. Never project it across workspace boundaries.
            id=user.id, family_id=owner.family_id, is_admin=False,
            username=user.username, display_name=user.display_name, role=user.role,
            salary_day=owner.salary_day,
            workspace_permissions=permissions, workspace_is_guest=True,
            workspace_is_owner=False, workspace_owner_id=context.owner_id,
        )

    return dependency


@dataclass(frozen=True)
class WorkspaceActor:
    """Authenticated actor projected into a selected workspace for aggregate views."""

    user: object
    context: WorkspaceContext
    permissions: dict[str, bool]


def resolve_workspace_actor(session_dependency):
    """Resolve workspace membership without granting any individual module.

    Aggregate dashboard responses use the returned permission map to include
    only data from modules the member may access.
    """
    current_user = build_current_user_dependency(session_dependency)

    def dependency(
        owner_id: int | None = Header(default=None, alias="X-Workspace-Owner-ID"),
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ) -> WorkspaceActor:
        selected_owner_id = user.id if owner_id is None else owner_id
        if selected_owner_id == user.id:
            context = WorkspaceContext(
                owner_id=user.id, member_id=user.id, is_owner=True,
                module_name="dashboard",
            )
            # Only a standalone account or a family administrator owns the
            # family-wide workspace. An ordinary member cannot gain family
            # administration merely by inviting an external account.
            user.workspace_is_owner = user.family_id is None or bool(user.is_admin)
            user.workspace_owner_id = user.id
            return WorkspaceActor(
                user=user, context=context,
                permissions={field: True for field in MODULE_PERMISSION_FIELDS.values()},
            )
        access = db.scalar(select(WorkspaceAccess).where(
            WorkspaceAccess.owner_id == selected_owner_id,
            WorkspaceAccess.member_id == user.id,
            WorkspaceAccess.is_active.is_(True),
        ))
        if access is None:
            raise HTTPException(status_code=404, detail="Пространство не найдено")
        owner = db.get(User, selected_owner_id)
        if owner is None or (owner.family_id is not None and not owner.is_admin):
            raise HTTPException(status_code=404, detail="Пространство не найдено")
        context = WorkspaceContext(
            owner_id=selected_owner_id, member_id=user.id, is_owner=False,
            module_name="dashboard", access_id=access.id,
        )
        actor = SimpleNamespace(
            # Dashboard services must not treat a guest's home-family
            # administrator role as authority in the selected workspace.
            id=user.id, family_id=owner.family_id, is_admin=False,
            username=user.username, display_name=user.display_name, role=user.role,
            salary_day=owner.salary_day,
            workspace_is_guest=True, workspace_is_owner=False,
            workspace_owner_id=selected_owner_id,
        )
        permissions = {
            field: bool(getattr(access, field))
            for field in set(MODULE_PERMISSION_FIELDS.values())
        }
        return WorkspaceActor(user=actor, context=context, permissions=permissions)

    return dependency
