"""FastAPI application entry point.

Run locally with:
    .\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI

from .api.routes import router as telemetry_router
from .core.alert_config import AlertConfig
from .core.config import Settings
from .services.alert_engine import PollutionAlertEngine
from .services.telemetry_store import InMemoryTelemetryStore


def create_app(
    alert_config: AlertConfig | None = None,
    alert_clock: Callable[[], datetime] | None = None,
    telemetry_max_records: int | None = None,
) -> FastAPI:
    settings = Settings.from_env()
    store_capacity = (
        telemetry_max_records
        if telemetry_max_records is not None
        else settings.telemetry_max_records
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        application.state.alert_engine = PollutionAlertEngine(
            config=alert_config,
            clock=alert_clock,
        )
        application.state.telemetry_store = InMemoryTelemetryStore(
            max_records=store_capacity,
        )
        yield

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Simulation-first HTTP REST API for the IoT-Based Air Quality & "
            "Pollution Monitoring Dashboard. Note: Alert state, alert history, "
            "and recent telemetry are in-memory only (lost on restart). "
            "SQLite persistence and external notifications are not implemented."
        ),
        lifespan=lifespan,
    )
    application.include_router(telemetry_router)
    return application


app = create_app()
