from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from ...core.workspaces import require_workspace_user, workspace_owner_id
from .models import WorkspaceAccess
from .workspace_schemas import WorkspaceAccessCreate, WorkspaceAccessUpdate


PERMISSION_FIELDS = (
    "can_shopping", "can_recipes", "can_finance", "can_tasks",
    "can_auto", "can_home", "can_health", "can_chat",
)


def _require_workspace_owner(user: User) -> None:
    if user.family_id is not None and not user.is_admin:
        raise HTTPException(status_code=403, detail="Управлять приглашениями семьи может только администратор")


def _serialize_access(access: WorkspaceAccess, member: User) -> dict:
    return {
        "member_id": member.id,
        "username": member.username,
        "display_name": member.display_name,
        "is_active": access.is_active,
        **{field: bool(getattr(access, field)) for field in PERMISSION_FIELDS},
    }


def build_workspace_router(session_dependency):
    router = APIRouter(prefix="/api/v2/workspaces", tags=["workspaces"])
    current_user = build_current_user_dependency(session_dependency)
    chat_workspace_user = require_workspace_user("chat", session_dependency)

    @router.get("/members")
    def list_workspace_members(
        user=Depends(chat_workspace_user), db: Session = Depends(session_dependency),
    ):
        owner_id = workspace_owner_id(user)
        member_ids = set(db.scalars(select(WorkspaceAccess.member_id).where(
            WorkspaceAccess.owner_id == owner_id,
            WorkspaceAccess.is_active.is_(True),
        )).all())
        member_ids.add(owner_id)
        if user.family_id is not None and not getattr(user, "workspace_is_guest", False):
            member_ids.update(db.scalars(select(User.id).where(
                User.family_id == user.family_id,
            )).all())
        members = db.scalars(select(User).where(
            User.id.in_(member_ids)
        ).order_by(User.display_name, User.id)).all()
        return {
            "is_guest": bool(getattr(user, "workspace_is_guest", False)),
            "can_view_family_status": user.family_id is not None and not getattr(user, "workspace_is_guest", False),
            "items": [
                {"id": member.id, "display_name": member.display_name, "role": member.role}
                for member in members
            ],
        }

    @router.get("")
    def list_workspaces(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        memberships = db.execute(
            select(WorkspaceAccess, User)
            .join(User, User.id == WorkspaceAccess.owner_id)
            .where(WorkspaceAccess.member_id == user.id, WorkspaceAccess.is_active.is_(True))
            .order_by(User.display_name, User.username)
        ).all()
        owned = db.execute(
            select(WorkspaceAccess, User)
            .join(User, User.id == WorkspaceAccess.member_id)
            .where(WorkspaceAccess.owner_id == user.id)
            .order_by(User.display_name, User.username)
        ).all()
        return {
            "can_manage": user.family_id is None or bool(user.is_admin),
            "personal": {"owner_id": user.id, "label": "Личное пространство", "is_personal": True},
            "available": [
                {"owner_id": owner.id, "label": owner.display_name or owner.username,
                 "username": owner.username,
                 "permissions": {field: bool(getattr(access, field)) for field in PERMISSION_FIELDS},
                 "workspace_ready": True}
                for access, owner in memberships
            ],
            "members": [_serialize_access(access, member) for access, member in owned],
        }

    @router.post("/access", status_code=status.HTTP_201_CREATED)
    def grant_workspace_access(
        payload: WorkspaceAccessCreate, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        _require_workspace_owner(user)
        username = payload.username.strip()
        member = db.scalar(select(User).where(User.username == username))
        if member is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
        if member.id == user.id:
            raise HTTPException(status_code=422, detail="Нельзя выдать доступ самому себе")
        access = db.scalar(select(WorkspaceAccess).where(
            WorkspaceAccess.owner_id == user.id, WorkspaceAccess.member_id == member.id
        ))
        if access is None:
            access = WorkspaceAccess(
                owner_id=user.id, member_id=member.id, invited_by=user.id,
            )
            db.add(access)
        for field in PERMISSION_FIELDS:
            setattr(access, field, getattr(payload, field))
        access.is_active = True
        db.commit()
        db.refresh(access)
        return _serialize_access(access, member)

    @router.patch("/access/{member_id}")
    def update_workspace_access(
        member_id: int, payload: WorkspaceAccessUpdate, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        _require_workspace_owner(user)
        access = db.scalar(select(WorkspaceAccess).where(
            WorkspaceAccess.owner_id == user.id, WorkspaceAccess.member_id == member_id
        ))
        if access is None:
            raise HTTPException(status_code=404, detail="Участник не найден")
        member = db.get(User, member_id)
        for field in PERMISSION_FIELDS:
            setattr(access, field, getattr(payload, field))
        # No granted modules means no usable membership. Keep the ACL row for
        # history/re-invitation, but make the workspace unavailable immediately.
        access.is_active = any(getattr(payload, field) for field in PERMISSION_FIELDS)
        db.commit()
        db.refresh(access)
        return _serialize_access(access, member)

    @router.delete("/access/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
    def revoke_workspace_access(
        member_id: int, _csrf=Depends(require_csrf),
        user: User = Depends(current_user), db: Session = Depends(session_dependency),
    ):
        _require_workspace_owner(user)
        access = db.scalar(select(WorkspaceAccess).where(
            WorkspaceAccess.owner_id == user.id, WorkspaceAccess.member_id == member_id
        ))
        if access is None:
            raise HTTPException(status_code=404, detail="Участник не найден")
        # Revoke access without deleting the membership row. Historical records
        # keep their author IDs, and a later invitation can reactivate this ACL.
        access.is_active = False
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
