"""FastAPI HTTP REST routes for Phase 4 - Task 4.

Project Author: Akash Das
"""

from __future__ import annotations

import json
import logging
import sqlite3
from typing import Any

from fastapi import APIRouter, Query, Request, status
from fastapi.responses import JSONResponse

from ..core.config import Settings
from ..db.telemetry_repository import (
    STORAGE_MODE_SQLITE,
    STORAGE_STATUS_PERSISTED_SQLITE,
    TelemetryRepository,
)
from ..schemas.telemetry import (
    AlertAcknowledgementApiResponse,
    AlertEvaluationApiResponse,
    AlertHistoryResponse,
    AlertListResponse,
    AlertRecordResponse,
    HealthResponse,
    IngestionAcceptedResponse,
    LatestTelemetryResponse,
    OfficialAqiReadinessResponse,
    PollutionClassificationResponse,
    RecentTelemetryResponse,
    TelemetryRecordSnapshot,
    ValidationErrorItem,
    ValidationErrorResponse,
)
from ..services.alert_engine import PollutionAlertEngine
from ..services.ingestion import (
    current_utc_timestamp,
    evaluate_ingested_alerts,
    evaluate_ingested_telemetry,
    process_telemetry_payload,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["telemetry"])


def _get_alert_engine(request: Request) -> PollutionAlertEngine:
    engine = getattr(request.app.state, "alert_engine", None)
    if not isinstance(engine, PollutionAlertEngine):
        raise RuntimeError(
            "PollutionAlertEngine is not initialized on application state. "
            "Ensure the FastAPI lifespan context has started."
        )
    return engine


def _get_telemetry_repository(request: Request) -> TelemetryRepository:
    repo = getattr(request.app.state, "telemetry_repository", None)
    if not isinstance(repo, TelemetryRepository):
        raise RuntimeError(
            "TelemetryRepository is not initialized on application state. "
            "Ensure the FastAPI lifespan context has started."
        )
    return repo


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant '{token}' is not allowed.")


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Report API & SQLite telemetry availability honestly (alerts still in-memory)."""
    settings = Settings.from_env()
    repo = getattr(request.app.state, "telemetry_repository", None)
    if isinstance(repo, TelemetryRepository) and repo.ping():
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            persistence_implemented=True,
            database_status="sqlite_telemetry_operational_alerts_in_memory",
            timestamp=current_utc_timestamp(),
        )
    return HealthResponse(
        status="degraded",
        service=settings.app_name,
        version=settings.app_version,
        persistence_implemented=True,
        database_status="unavailable",
        timestamp=current_utc_timestamp(),
    )


@router.post(
    "/readings",
    response_model=IngestionAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": ValidationErrorResponse},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ValidationErrorResponse},
    },
)
async def ingest_reading(request: Request) -> JSONResponse:
    """Validate and acknowledge a flat telemetry JSON record (no DB write yet)."""
    raw_body = await request.body()
    if not raw_body:
        err = ValidationErrorResponse(
            detail="Request body is empty.",
            errors=[
                ValidationErrorItem(
                    field="$",
                    code="EMPTY_BODY",
                    category="metadata",
                    message="Request body must contain a JSON object.",
                )
            ],
        )
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=err.model_dump())

    try:
        payload = json.loads(
            raw_body.decode("utf-8"),
            parse_constant=_reject_non_finite_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        err = ValidationErrorResponse(
            detail="Malformed JSON payload.",
            errors=[
                ValidationErrorItem(
                    field="$",
                    code="MALFORMED_JSON",
                    category="type",
                    message=str(exc),
                )
            ],
        )
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=err.model_dump())

    if not isinstance(payload, dict):
        err = ValidationErrorResponse(
            detail="Telemetry payload must be a JSON object.",
            errors=[
                ValidationErrorItem(
                    field="$",
                    code="INVALID_RECORD_TYPE",
                    category="type",
                    message="Expected a top-level JSON object matching the flat telemetry contract.",
                )
            ],
        )
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content=err.model_dump())

    result, received_at = process_telemetry_payload(payload)
    if not result.is_valid or result.data is None:
        err = ValidationErrorResponse(
            detail="Telemetry record failed validation.",
            errors=[ValidationErrorItem(**e.to_dict()) for e in result.errors],
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=err.model_dump(),
        )

    alert_engine = _get_alert_engine(request)
    telemetry_repo = _get_telemetry_repository(request)
    classification, readiness = evaluate_ingested_telemetry(result.data, received_at)

    try:
        telemetry_repo.insert(
            data=result.data,
            received_at=received_at,
            pollution_classification=classification.to_dict(),
            official_aqi_readiness=readiness.to_dict(),
        )
    except sqlite3.Error:
        logger.exception("Failed to persist telemetry reading to SQLite.")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "persisted": False,
                "detail": "Failed to persist telemetry reading.",
            },
        )

    alert_eval = evaluate_ingested_alerts(result.data, classification, received_at, alert_engine)
    accepted = IngestionAcceptedResponse(
        status="accepted",
        persisted=True,
        storage_status=STORAGE_STATUS_PERSISTED_SQLITE,
        received_at=received_at,
        data=result.data,
        pollution_classification=PollutionClassificationResponse(**classification.to_dict()),
        official_aqi_readiness=OfficialAqiReadinessResponse(**readiness.to_dict()),
        alert_evaluation=AlertEvaluationApiResponse(**alert_eval.to_dict()),
    )
    return JSONResponse(status_code=status.HTTP_202_ACCEPTED, content=accepted.model_dump())


@router.get("/readings/latest", response_model=LatestTelemetryResponse)
def get_latest_reading(
    request: Request,
    device_id: str | None = Query(default=None),
) -> LatestTelemetryResponse:
    """Return the most recently persisted SQLite telemetry snapshot."""
    repo = _get_telemetry_repository(request)
    record = repo.get_latest(device_id=device_id)
    if record is None:
        return LatestTelemetryResponse(
            found=False,
            storage_mode=STORAGE_MODE_SQLITE,
            data=None,
        )
    snapshot = TelemetryRecordSnapshot(**record.to_dict())
    return LatestTelemetryResponse(
        found=True,
        storage_mode=STORAGE_MODE_SQLITE,
        data=snapshot,
    )


@router.get("/readings/recent", response_model=RecentTelemetryResponse)
def get_recent_readings(
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    device_id: str | None = Query(default=None),
) -> RecentTelemetryResponse:
    """Return up to ``limit`` newest SQLite snapshots ordered oldest to newest."""
    repo = _get_telemetry_repository(request)
    records = repo.get_recent(limit=limit, device_id=device_id)
    items = [TelemetryRecordSnapshot(**r.to_dict()) for r in records]
    return RecentTelemetryResponse(
        items=items,
        count=len(items),
        limit=limit,
        storage_mode=STORAGE_MODE_SQLITE,
        ordering="oldest_to_newest",
    )


@router.get("/alerts", response_model=AlertListResponse, tags=["alerts"])
def list_active_alerts(
    request: Request,
    device_id: str | None = Query(default=None),
) -> AlertListResponse:
    """Return currently open (active and acknowledged) in-memory pollution alerts."""
    engine = _get_alert_engine(request)
    records = [AlertRecordResponse(**a.to_dict()) for a in engine.get_active_alerts(device_id)]
    return AlertListResponse(alerts=records, count=len(records), storage_mode="in_memory_only")


@router.get("/alerts/history", response_model=AlertHistoryResponse, tags=["alerts"])
def list_resolved_alerts(
    request: Request,
    device_id: str | None = Query(default=None),
) -> AlertHistoryResponse:
    """Return bounded in-memory resolved pollution alert history (oldest to newest)."""
    engine = _get_alert_engine(request)
    records = [AlertRecordResponse(**a.to_dict()) for a in engine.get_resolved_alerts(device_id)]
    return AlertHistoryResponse(
        alerts=records,
        count=len(records),
        ordering="oldest_to_newest",
        max_history_entries=engine.config.max_history_entries,
        storage_mode="in_memory_only",
    )


@router.post(
    "/alerts/{alert_id}/acknowledge",
    response_model=AlertAcknowledgementApiResponse,
    tags=["alerts"],
    responses={
        status.HTTP_400_BAD_REQUEST: {"model": AlertAcknowledgementApiResponse},
        status.HTTP_404_NOT_FOUND: {"model": AlertAcknowledgementApiResponse},
        status.HTTP_409_CONFLICT: {"model": AlertAcknowledgementApiResponse},
    },
)
def acknowledge_alert_endpoint(alert_id: str, request: Request) -> JSONResponse:
    """Acknowledge an existing active pollution alert by ``alert_id``."""
    engine = _get_alert_engine(request)
    ack = engine.acknowledge_alert(alert_id)
    payload = AlertAcknowledgementApiResponse(**ack.to_dict()).model_dump()

    status_map = {
        "acknowledged": status.HTTP_200_OK,
        "already_acknowledged": status.HTTP_200_OK,
        "not_found": status.HTTP_404_NOT_FOUND,
        "already_resolved": status.HTTP_409_CONFLICT,
        "invalid_input": status.HTTP_400_BAD_REQUEST,
    }
    http_status = status_map.get(ack.status, status.HTTP_500_INTERNAL_SERVER_ERROR)
    return JSONResponse(status_code=http_status, content=payload)
