from fastapi import FastAPI

from .core.config import Settings
from .modules.dashboard.router import router as dashboard_router


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the v2 application without opening databases or starting background jobs."""
    runtime_settings = settings or Settings.from_env()
    application = FastAPI(title=runtime_settings.app_name, version="2.0.0")
    application.state.settings = runtime_settings
    application.include_router(dashboard_router)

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
