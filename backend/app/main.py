"""FastAPI application entry point.

Run locally with:
    .\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI

from .api.routes import router as telemetry_router
from .core.alert_config import AlertConfig
from .core.config import Settings
from .db.alert_repository import AlertRepository
from .db.database import DatabaseConfig, DatabaseManager
from .db.migrations import apply_migrations
from .db.telemetry_repository import TelemetryRepository
from .services.alert_engine import PollutionAlertEngine


def create_app(
    alert_config: AlertConfig | None = None,
    alert_clock: Callable[[], datetime] | None = None,
    telemetry_max_records: int | None = None,
    database_path: str | Path | None = None,
) -> FastAPI:
    settings = Settings.from_env()
    _ = telemetry_max_records  # Retained for signature backward compatibility
    db_config = DatabaseConfig(
        database_path=database_path if database_path is not None else settings.database_path,
        busy_timeout_ms=settings.database_busy_timeout_ms,
        wal_enabled=settings.database_wal_enabled,
        foreign_keys=settings.database_foreign_keys,
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        db_manager = DatabaseManager(config=db_config)
        apply_migrations(db_manager)
        telemetry_repo = TelemetryRepository(db_manager)
        alert_repo = AlertRepository(db_manager)
        alert_engine = PollutionAlertEngine(
            config=alert_config,
            clock=alert_clock,
        )
        # Restore authoritative persisted alert state on startup
        alert_engine.restore_state(
            open_alerts=alert_repo.get_open_alerts(),
            resolved_alerts=alert_repo.get_resolved_alerts(
                limit=alert_engine.config.max_history_entries
            ),
        )
        application.state.database = db_manager
        application.state.telemetry_repository = telemetry_repo
        application.state.alert_repository = alert_repo
        application.state.alert_engine = alert_engine
        try:
            yield
        finally:
            db_manager.close()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Simulation-first HTTP REST API for the IoT-Based Air Quality & "
            "Pollution Monitoring Dashboard. Telemetry readings, alert state, "
            "and alert lifecycle events are persisted in SQLite."
        ),
        lifespan=lifespan,
    )
    application.include_router(telemetry_router)
    return application


app = create_app()
