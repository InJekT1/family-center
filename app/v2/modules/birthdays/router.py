from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..identity.auth import require_csrf
from ..identity.dependencies import build_current_user_dependency
from ..identity.models import User
from . import service
from .schemas import BirthdayCreate, BirthdayUpdate


def build_birthdays_router(session_dependency):
    router = APIRouter(prefix="/api/v2/birthdays", tags=["birthdays"])
    current_user = build_current_user_dependency(session_dependency)

    @router.get("")
    def get_birthdays(user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return {"items": service.list_birthdays(db, user)}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def post_birthday(payload: BirthdayCreate, _csrf: Annotated[None, Depends(require_csrf)],
                      user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return service.create_birthday(db, user, payload)

    @router.patch("/{birthday_id}")
    def patch_birthday(birthday_id: int, payload: BirthdayUpdate,
                       _csrf: Annotated[None, Depends(require_csrf)],
                       user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        return service.update_birthday(db, user, birthday_id, payload)

    @router.delete("/{birthday_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_birthday(birthday_id: int, _csrf: Annotated[None, Depends(require_csrf)],
                        user: User = Depends(current_user), db: Session = Depends(session_dependency)):
        service.delete_birthday(db, user, birthday_id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
