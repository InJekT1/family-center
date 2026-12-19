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
    session_ttl_seconds: int = 60 * 60 * 24 * 14
    cookie_secure: bool = False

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
            session_ttl_seconds=max(300, int(os.getenv("FC_SESSION_TTL_SECONDS", "1209600"))),
            cookie_secure=os.getenv("FC_COOKIE_SECURE", "1" if environment == "production" else "0").lower()
            in {"1", "true", "yes", "on"},
        )
