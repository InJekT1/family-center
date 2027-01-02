from datetime import datetime, timedelta

from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from ...core.security import create_session_token, verify_session_token
from . import repository


def build_current_user_dependency(session_dependency):
    """Build a dependency that validates both the signed token and DB session."""
    def current_user(request: Request, response: Response, db: Session = Depends(session_dependency)):
        settings = request.app.state.settings
        token = request.cookies.get(settings.session_cookie_name)
        user_id = verify_session_token(token, settings.session_secret)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        session_id = token.split(".")[4]
        active_session = repository.get_active_auth_session(db, session_id, user_id)
        if active_session is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        now = datetime.utcnow()
        renewal_window = timedelta(days=7)
        if active_session.expires_at - now <= renewal_window:
            ttl = settings.session_ttl_seconds
            current_epoch = int(now.timestamp())
            previous_token_expiry = int(token.split(".")[3])
            renewed_expiry = max(current_epoch + ttl, previous_token_expiry + 1)
            renewed_ttl = renewed_expiry - current_epoch
            active_session.expires_at = datetime.utcfromtimestamp(renewed_expiry)
            db.commit()
            renewed_token = create_session_token(
                user_id, settings.session_secret, renewed_ttl,
                now=current_epoch, nonce=session_id,
            )
            response.set_cookie(
                settings.session_cookie_name, renewed_token, httponly=True,
                secure=settings.cookie_secure, samesite="lax", path="/", max_age=renewed_ttl,
            )
            csrf_token = request.cookies.get("fc_v2_csrf")
            if csrf_token:
                response.set_cookie(
                    "fc_v2_csrf", csrf_token, httponly=False, secure=settings.cookie_secure,
                    samesite="lax", path="/", max_age=60 * 60 * 24 * 90,
                )
        user = repository.get_user_by_id(db, user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Требуется вход")
        return user

    return current_user
