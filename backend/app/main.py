"""FastAPI application entry point.

Run locally with:
    .\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

Project Author: Akash Das
"""

from __future__ import annotations

from fastapi import FastAPI

from .api.routes import router as telemetry_router
from .core.config import Settings


def create_app() -> FastAPI:
    settings = Settings.from_env()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Simulation-first HTTP REST API for the IoT-Based Air Quality & "
            "Pollution Monitoring Dashboard. Note: SQLite persistence is not "
            "implemented in Phase 4 - Task 4."
        ),
    )
    application.include_router(telemetry_router)
    return application


app = create_app()
