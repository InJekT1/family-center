from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ...core.security import verify_session_token
from . import repository


def build_current_user_dependency(session_dependency):
    """Build a dependency that validates both the signed token and DB session."""
    def current_user(request: Request, db: Session = Depends(session_dependency)):
        settings = request.app.state.settings
        token = request.cookies.get(settings.session_cookie_name)
        user_id = verify_session_token(token, settings.session_secret)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        session_id = token.split(".")[4]
        if repository.get_active_auth_session(db, session_id, user_id) is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        user = repository.get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        return user

    return current_user
