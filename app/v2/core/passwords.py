from passlib.context import CryptContext


_password_context = CryptContext(
    schemes=["pbkdf2_sha256", "bcrypt"],
    deprecated=["bcrypt"],
)


def hash_password(password: str) -> str:
    if not isinstance(password, str) or not password:
        raise ValueError("password must be a non-empty string")
    return _password_context.hash(password)


def verify_password_and_update(password: str, stored_hash: str) -> tuple[bool, str | None]:
    """Verify legacy bcrypt or current PBKDF2 hash and return an upgraded hash if needed."""
    if not password or not stored_hash:
        return False, None
    try:
        valid, replacement = _password_context.verify_and_update(password, stored_hash)
    except (TypeError, ValueError):
        return False, None
    return bool(valid), replacement
