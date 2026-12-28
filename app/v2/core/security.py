import hashlib
import hmac
import secrets
import time


def _sign(payload: str, secret: str) -> str:
    if len(secret.encode("utf-8")) < 32:
        raise ValueError("FC_SESSION_SECRET must contain at least 32 bytes")
    return hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()


def create_session_token(user_id: int, secret: str, ttl_seconds: int, now: int | None = None,\n                         nonce: str | None = None) -> str:
    """Create a versioned, tamper-evident session token; never stores credentials."""
    if not isinstance(user_id, int) or user_id <= 0:
        raise ValueError("user_id must be a positive integer")
    if not isinstance(ttl_seconds, int) or ttl_seconds < 300:
        raise ValueError("ttl_seconds must be at least 300")
    issued_at = int(time.time() if now is None else now)
    expires_at = issued_at + ttl_seconds
    nonce = nonce or secrets.token_urlsafe(12)
    if not isinstance(nonce, str) or not nonce or len(nonce) > 128 or "." in nonce:
        raise ValueError("nonce must be a non-empty token-safe value")
    payload = f"v2.{user_id}.{issued_at}.{expires_at}.{nonce}"
    return f"{payload}.{_sign(payload, secret)}"


def verify_session_token(token: str | None, secret: str, now: int | None = None) -> int | None:
    """Return the user id only for a valid, unexpired v2 token."""
    if not token or len(token) > 1024:
        return None
    parts = token.split(".")
    if len(parts) != 6 or parts[0] != "v2":
        return None
    version, raw_user_id, raw_issued, raw_expiry, nonce, supplied_signature = parts
    if not nonce or len(nonce) > 128:
        return None
    try:
        user_id = int(raw_user_id)
        issued_at = int(raw_issued)
        expires_at = int(raw_expiry)
    except (TypeError, ValueError):
        return None
    if user_id <= 0 or issued_at <= 0 or expires_at <= issued_at:
        return None
    current_time = int(time.time() if now is None else now)
    if current_time >= expires_at or issued_at > current_time + 60:
        return None
    payload = ".".join(parts[:5])
    try:
        expected_signature = _sign(payload, secret)
    except ValueError:
        return None
    if not hmac.compare_digest(supplied_signature, expected_signature):
        return None
    return user_id
