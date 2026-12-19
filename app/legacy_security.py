"""Legacy signed-cookie helpers retained for compatibility during migration."""
import hashlib
import hmac
import os
import secrets


def _session_secret() -> bytes:
    configured = os.getenv("SESSION_SECRET")
    if configured:
        return configured.encode("utf-8")
    secret_path = "/data/.family_session_secret" if os.path.isdir("/data") else ".family_session_secret"
    try:
        if os.path.exists(secret_path):
            with open(secret_path, "rb") as handle:
                value = handle.read().strip()
                if value:
                    return value
        value = secrets.token_bytes(48)
        fd = os.open(secret_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as handle:
            handle.write(value)
        return value
    except FileExistsError:
        with open(secret_path, "rb") as handle:
            return handle.read().strip()
    except OSError as exc:
        raise RuntimeError("Set SESSION_SECRET to a stable secret in the deployment environment") from exc


def make_session_cookie(user_id: int) -> str:
    raw = str(int(user_id))
    signature = hmac.new(_session_secret(), raw.encode("ascii"), hashlib.sha256).hexdigest()
    return raw + "." + signature


def read_session_cookie(value: str | None) -> int | None:
    if not value or "." not in value:
        return None
    raw, supplied = value.split(".", 1)
    if not raw.isdigit() or len(supplied) != 64:
        return None
    expected = hmac.new(_session_secret(), raw.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(supplied, expected):
        return None
    return int(raw)
