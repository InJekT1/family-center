from datetime import datetime
import asyncio
from contextlib import asynccontextmanager
import hashlib
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from sqlalchemy import text
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .core.config import Settings
from .core.database import Base, build_engine, build_session_factory, ensure_vehicle_schema, ensure_user_weather_schema, get_db
from .modules.dashboard.router import build_dashboard_router
from .modules.identity.auth import build_auth_router
from .modules.tasks.router import build_tasks_router
from .modules.calendar.router import build_calendar_router
from .modules.shopping.router import build_shopping_router
from .modules.recipes.router import build_recipes_router
from .modules.meals.router import build_meals_router
from .modules.finance.router import build_finance_router
from .modules.identity.profile import build_profile_router
from .modules.family.router import build_family_router
from .modules.family.workspace_router import build_workspace_router
from .modules.birthdays.router import build_birthdays_router
from .modules.health.module import build_health_router
from .modules.home.module import build_home_router
from .modules.english_progress.module import build_english_progress_router
from .modules.extended.router import build_extended_router
from .modules.push.router import build_push_router
from .modules.push.scheduler import push_scheduler_loop
from .modules.weather_service import weather_alert_loop
from .modules.push.models import PushSubscriptionV2

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _static_asset_version() -> str:
    """Fingerprint the complete V2 asset tree so every deployment gets fresh URLs."""
    asset_root = PROJECT_ROOT / "static" / "v2"
    digest = hashlib.sha256()
    for path in sorted(item for item in asset_root.rglob("*") if item.is_file()):
        digest.update(path.relative_to(asset_root).as_posix().encode("utf-8"))
        with path.open("rb") as asset:
            for chunk in iter(lambda: asset.read(128 * 1024), b""):
                digest.update(chunk)
    return digest.hexdigest()[:16]
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates" / "v2"))


def create_app(settings: Settings | None = None, session_factory=None) -> FastAPI:
    """Create V2 app; provision the push subscription table idempotently."""
    runtime_settings = settings or Settings.from_env()
    runtime_settings.validate_runtime()
    engine = None

    @asynccontextmanager
    async def lifespan(app):
        scheduler_task = None
        weather_task = None
        if runtime_settings.environment.lower() != "test":
            scheduler_task = asyncio.create_task(
                push_scheduler_loop(session_factory, runtime_settings.timezone_name),
                name="family-center-v2-push-scheduler",
            )
            weather_task = asyncio.create_task(
                weather_alert_loop(session_factory),
                name="family-center-v2-weather-alert-scheduler",
            )
        try:
            yield
        finally:
            for task in (scheduler_task, weather_task):
                if task is not None:
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
            if engine is not None:
                engine.dispose()

    application = FastAPI(title=runtime_settings.app_name, version="2.0.0", lifespan=lifespan)
    application.state.settings = runtime_settings
    application.state.asset_version = _static_asset_version()
    if session_factory is None:
        engine = build_engine(runtime_settings.database_url)
        # Router imports above register the V2 ORM models in Base.metadata.
        # Provision missing tables on existing installations, then apply the
        # additive vehicle columns to both newly created and older tables.
        Base.metadata.create_all(bind=engine)
        ensure_vehicle_schema(engine)
        ensure_user_weather_schema(engine)
        session_factory = build_session_factory(engine)
    else:
        # Also apply the additive SQLite migration when the app is built around
        # an externally supplied SQLAlchemy session factory (e.g. embedded runtime).
        bound_engine = getattr(session_factory, "kw", {}).get("bind") or getattr(session_factory, "bind", None)
        if bound_engine is not None:
            ensure_user_weather_schema(bound_engine)
    application.state.session_factory = session_factory

    @application.middleware("http")
    async def revalidate_v2_assets(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/assets/v2/"):
            response.headers["Cache-Control"] = "no-cache, must-revalidate"
        return response

    def session_dependency():
        yield from get_db(session_factory)

    application.include_router(build_auth_router(session_dependency))
    application.include_router(build_profile_router(session_dependency))
    application.include_router(build_family_router(session_dependency))
    application.include_router(build_workspace_router(session_dependency))
    application.include_router(build_birthdays_router(session_dependency))
    application.include_router(build_health_router(session_dependency))
    application.include_router(build_home_router(session_dependency))
    application.include_router(build_english_progress_router(session_dependency))
    application.include_router(build_dashboard_router(session_dependency))
    application.include_router(build_tasks_router(session_dependency))
    application.include_router(build_calendar_router(session_dependency))
    application.include_router(build_shopping_router(session_dependency))
    application.include_router(build_recipes_router(session_dependency))
    application.include_router(build_meals_router(session_dependency))
    application.include_router(build_finance_router(session_dependency))
    application.include_router(build_extended_router(session_dependency))
    application.include_router(build_push_router(session_dependency))

    @application.get("/sw.js", include_in_schema=False)
    def service_worker():
        return FileResponse(
            PROJECT_ROOT / "static" / "sw.js",
            media_type="application/javascript",
            headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"},
        )

    @application.get("/manifest.json", include_in_schema=False)
    def pwa_manifest():
        return JSONResponse(
            content={
                "name": "Family Center",
                "short_name": "Family",
                "start_url": "/",
                "scope": "/",
                "display": "standalone",
                "background_color": "#10141c",
                "theme_color": "#10141c",
                "orientation": "portrait",
                "icons": [
                    {"src": "/assets/v2/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                    {"src": "/assets/v2/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                ],
            },
            headers={"Cache-Control": "no-cache"},
        )

    @application.get("/apple-touch-icon.png", include_in_schema=False)
    @application.get("/apple-touch-icon-precomposed.png", include_in_schema=False)
    def apple_touch_icon():
        return FileResponse(
            PROJECT_ROOT / "static" / "icon-192.png",
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @application.get("/assets/v2/icon-192.png", include_in_schema=False)
    def pwa_icon_192():
        return FileResponse(PROJECT_ROOT / "static" / "icon-192.png", media_type="image/png",
                           headers={"Cache-Control": "public, max-age=86400"})

    @application.get("/assets/v2/icon-512.png", include_in_schema=False)
    def pwa_icon_512():
        return FileResponse(PROJECT_ROOT / "static" / "icon-512.png", media_type="image/png",
                           headers={"Cache-Control": "public, max-age=86400"})

    application.mount("/assets/v2", StaticFiles(directory=str(PROJECT_ROOT / "static" / "v2")), name="v2-static")

    @application.get("/", response_class=HTMLResponse, tags=["dashboard"])
    def today_dashboard(request: Request):
        try:
            local_now = datetime.now(ZoneInfo(runtime_settings.timezone_name))
        except Exception:
            local_now = datetime.now()
        return templates.TemplateResponse(
            request=request,
            name="today.html",
            context={"current_date": local_now.strftime("%d.%m.%Y"), "asset_version": application.state.asset_version},
        )

    @application.get("/healthz", tags=["system"])
    def healthcheck():
        return {"status": "ok", "version": "2.0.0"}

    @application.get("/readyz", tags=["system"])
    def readiness():
        """Readiness check includes a real database round-trip; healthz stays a liveness check."""
        try:
            with session_factory() as db:
                db.execute(text("SELECT 1"))
        except Exception:
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "checks": {"database": "unavailable"}},
            )
        return {"status": "ready", "checks": {"database": "ok"}}

    @application.get("/api/v2/meta", tags=["system"])
    def metadata():
        return {
            "name": runtime_settings.app_name,
            "version": "2.0.0",
            "environment": runtime_settings.environment,
        }

    return application


app = create_app()
