from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .core.config import Settings
from .modules.dashboard.router import router as dashboard_router

PROJECT_ROOT = Path(__file__).resolve().parents[2]
templates = Jinja2Templates(directory=str(PROJECT_ROOT / "templates" / "v2"))


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the v2 application without opening databases or starting background jobs."""
    runtime_settings = settings or Settings.from_env()
    application = FastAPI(title=runtime_settings.app_name, version="2.0.0")
    application.state.settings = runtime_settings
    application.mount("/assets/v2", StaticFiles(directory=str(PROJECT_ROOT / "static" / "v2")), name="v2-static")
    application.include_router(dashboard_router)

    @application.get("/", response_class=HTMLResponse, tags=["dashboard"])
    def today_dashboard(request: Request):
        try:
            local_now = datetime.now(ZoneInfo(runtime_settings.timezone_name))
        except Exception:
            local_now = datetime.now()
        return templates.TemplateResponse(
            request=request,
            name="today.html",
            context={"current_date": local_now.strftime("%d.%m.%Y")},
        )

    @application.get("/healthz", tags=["system"])
    def healthcheck():
        return {"status": "ok", "version": "2.0.0"}

    @application.get("/api/v2/meta", tags=["system"])
    def metadata():
        return {
            "name": runtime_settings.app_name,
            "version": "2.0.0",
            "environment": runtime_settings.environment,
        }

    return application


app = create_app()
