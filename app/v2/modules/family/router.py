from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from .schemas import FamilyAdminTransfer, FamilyPatch, JoinFamilyPayload
from .service import (create_family, get_family_overview, join_family, leave_family, remove_member,
                      rotate_invite_code, transfer_admin, grant_admin, revoke_admin, update_family_name)


def build_family_router(session_dependency):
    router = APIRouter(prefix="/api/v2/family", tags=["family"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("")
    def get_family(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        result = get_family_overview(db, user)
        if result is None:
            # Absence of family membership is a normal account state, not an API error.
            return {
                "has_family": False,
                "id": None,
                "name": "",
                "members": [],
                "is_admin": False,
                "current_user_id": user.id,
                "invite_code": None,
            }
        return result

    @router.post("")
    def post_family(
        payload: FamilyPatch,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return create_family(db, user, payload.name)

    @router.patch("")
    def patch_family(
        payload: FamilyPatch,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return update_family_name(db, user, payload.name)

    @router.post("/admin/transfer")
    def post_admin_transfer(
        payload: FamilyAdminTransfer,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return transfer_admin(db, user, payload.member_id)

    @router.post("/admin/grant")
    def post_admin_grant(payload: FamilyAdminTransfer, _csrf: Annotated[None, Depends(require_csrf)],
                         user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return grant_admin(db, user, payload.member_id)

    @router.post("/admin/revoke")
    def post_admin_revoke(payload: FamilyAdminTransfer, _csrf: Annotated[None, Depends(require_csrf)],
                          user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return revoke_admin(db, user, payload.member_id)

    @router.delete("/members/{member_id}")
    def delete_member(
        member_id: int,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return remove_member(db, user, member_id)

    @router.post("/invite/rotate")
    def rotate_invite(
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return rotate_invite_code(db, user)

    @router.post("/leave")
    def post_leave(
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return leave_family(db, user)

    @router.post("/join")
    def join(
        payload: JoinFamilyPayload,
        _csrf: Annotated[None, Depends(require_csrf)],
        user: User = Depends(current_user),
        db: Session = Depends(session_dependency),
    ):
        return join_family(db, user, payload.invite_code)

    return router
