from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    """Runtime configuration. Secrets are read from the environment, never committed."""

    app_name: str = "Family Center"
    environment: str = "development"
    database_url: str = "sqlite:///./family-center-v2.db"
    session_secret: str = ""
    timezone_name: str = "Europe/Moscow"
    session_cookie_name: str = "fc_v2_session"
    session_ttl_seconds: int = 60 * 60 * 24 * 30
    cookie_secure: bool = False

    def validate_runtime(self) -> None:
        """Reject unsafe staging/production settings before opening the database."""
        if self.environment not in {"staging", "production"}:
            return
        if len(self.session_secret.encode("utf-8")) < 32:
            raise ValueError("FC_SESSION_SECRET must contain at least 32 bytes in staging/production")
        if not self.cookie_secure:
            raise ValueError("FC_COOKIE_SECURE must be enabled in staging/production")
        if not self.database_url or self.database_url == "sqlite:///./family-center-v2.db":
            raise ValueError("FC_DATABASE_URL must explicitly point to the isolated persistent database")

    @classmethod
    def from_env(cls) -> "Settings":
        environment = os.getenv("FC_ENV", "development").strip().lower()
        return cls(
            app_name=os.getenv("FC_APP_NAME", "Family Center").strip() or "Family Center",
            environment=environment,
            database_url=os.getenv("FC_DATABASE_URL", "sqlite:///./family-center-v2.db").strip(),
            session_secret=os.getenv("FC_SESSION_SECRET", ""),
            timezone_name=os.getenv("FC_TIMEZONE", "Europe/Moscow").strip() or "Europe/Moscow",
            session_cookie_name=os.getenv("FC_SESSION_COOKIE", "fc_v2_session").strip() or "fc_v2_session",
            session_ttl_seconds=min(60 * 60 * 24 * 90, max(60 * 60 * 24 * 30, int(os.getenv("FC_SESSION_TTL_SECONDS", "2592000")))),
            cookie_secure=os.getenv("FC_COOKIE_SECURE", "1" if environment == "production" else "0").lower()
            in {"1", "true", "yes", "on"},
        )
