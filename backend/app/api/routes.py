"""FastAPI HTTP REST routes for Phase 4 - Task 4.

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import logging
import sqlite3
from typing import Any

from fastapi import APIRouter, Query, Request, status
from fastapi.responses import JSONResponse, Response, StreamingResponse

from ..core.config import Settings
from ..db.alert_repository import AlertRepository
from ..db.database import DatabaseManager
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
    HistoricalTelemetryResponse,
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
from ..services.report_generator import (
    ReportSizeLimitExceededError,
    ReportValidationError,
    build_report_filename,
    generate_telemetry_summary_txt,
    iter_telemetry_csv_chunks,
    validate_export_filters,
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


def _get_alert_repository(request: Request) -> AlertRepository:
    repo = getattr(request.app.state, "alert_repository", None)
    if not isinstance(repo, AlertRepository):
        raise RuntimeError(
            "AlertRepository is not initialized on application state. "
            "Ensure the FastAPI lifespan context has started."
        )
    return repo


def _get_database_manager(request: Request) -> DatabaseManager:
    db = getattr(request.app.state, "database", None)
    if not isinstance(db, DatabaseManager):
        raise RuntimeError(
            "DatabaseManager is not initialized on application state. "
            "Ensure the FastAPI lifespan context has started."
        )
    return db


def _resync_alert_engine(engine: PollutionAlertEngine, alert_repo: AlertRepository) -> None:
    try:
        engine.restore_state(
            open_alerts=alert_repo.get_open_alerts(),
            resolved_alerts=alert_repo.get_resolved_alerts(
                limit=engine.config.max_history_entries
            ),
        )
    except Exception:
        logger.exception("Failed to resynchronize alert engine state from SQLite.")


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant '{token}' is not allowed.")


@router.get("/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Report API & SQLite telemetry + alert persistence availability honestly."""
    settings = Settings.from_env()
    tel_repo = getattr(request.app.state, "telemetry_repository", None)
    alert_repo = getattr(request.app.state, "alert_repository", None)
    tel_ok = isinstance(tel_repo, TelemetryRepository) and tel_repo.ping()
    alert_ok = isinstance(alert_repo, AlertRepository) and alert_repo.ping()
    if tel_ok and alert_ok:
        return HealthResponse(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            persistence_implemented=True,
            database_status="sqlite_operational",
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
    """Validate and atomically persist a flat telemetry JSON record (with alert evaluation) in SQLite."""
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
    alert_repo = _get_alert_repository(request)
    db_manager = _get_database_manager(request)
    classification, readiness = evaluate_ingested_telemetry(result.data, received_at)

    prev_open = alert_engine.get_active_alerts(result.data["device_id"])
    prev_alert = prev_open[0] if prev_open else None
    prev_status = prev_alert.status if prev_alert is not None else None
    prev_severity = prev_alert.severity if prev_alert is not None else None

    try:
        with db_manager.transaction() as conn:
            telemetry_repo.insert_in_tx(
                conn,
                data=result.data,
                received_at=received_at,
                pollution_classification=classification.to_dict(),
                official_aqi_readiness=readiness.to_dict(),
            )
            alert_eval = evaluate_ingested_alerts(
                result.data, classification, received_at, alert_engine
            )
            if alert_eval.alert is not None and alert_eval.action in {
                "created",
                "suppressed",
                "escalated",
                "updated_deescalated",
                "resolved",
            }:
                alert_repo.upsert_alert_in_tx(conn, alert_eval.alert, received_at)
                alert_repo.append_event_in_tx(
                    conn,
                    alert=alert_eval.alert,
                    event_type=alert_eval.action,
                    previous_status=prev_status,
                    previous_severity=prev_severity,
                    event_timestamp=received_at,
                    note=alert_eval.message,
                )
    except sqlite3.Error:
        _resync_alert_engine(alert_engine, alert_repo)
        logger.exception("Failed to persist telemetry and alert state to SQLite.")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "persisted": False,
                "detail": "Failed to persist telemetry reading.",
            },
        )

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


def _parse_utc_query_timestamp(name: str, raw: str) -> tuple[str | None, str | None]:
    text = raw.strip()
    if not text:
        return None, f"{name} must not be empty."
    norm = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(norm)
    except ValueError:
        return None, f"{name} is not a valid ISO 8601 timestamp."
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return None, f"{name} must be a timezone-aware UTC timestamp ('Z' or '+00:00')."
    return parsed.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ"), None


@router.get(
    "/readings/history",
    response_model=HistoricalTelemetryResponse,
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ValidationErrorResponse},
    },
)
def get_historical_readings(
    request: Request,
    device_id: str | None = Query(default=None),
    start_time: str | None = Query(default=None),
    end_time: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> JSONResponse:
    """Query bounded chronological telemetry history from SQLite (inclusive UTC bounds)."""
    errors: list[ValidationErrorItem] = []
    norm_start: str | None = None
    norm_end: str | None = None

    if start_time is not None:
        norm_start, err = _parse_utc_query_timestamp("start_time", start_time)
        if err:
            errors.append(
                ValidationErrorItem(field="start_time", code="INVALID_TIMESTAMP", category="timestamp", message=err)
            )
    if end_time is not None:
        norm_end, err = _parse_utc_query_timestamp("end_time", end_time)
        if err:
            errors.append(
                ValidationErrorItem(field="end_time", code="INVALID_TIMESTAMP", category="timestamp", message=err)
            )
    if norm_start is not None and norm_end is not None and norm_start > norm_end:
        errors.append(
            ValidationErrorItem(
                field="start_time",
                code="INVALID_TIME_RANGE",
                category="timestamp",
                message="start_time must not be later than end_time.",
            )
        )

    if errors:
        err_resp = ValidationErrorResponse(
            detail="Invalid historical telemetry query parameters.",
            errors=errors,
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=err_resp.model_dump(),
        )

    repo = _get_telemetry_repository(request)
    try:
        records, total = repo.get_history(
            device_id=device_id,
            start_time=norm_start,
            end_time=norm_end,
            limit=limit,
            offset=offset,
        )
    except sqlite3.Error:
        logger.exception("Failed to query historical telemetry from SQLite.")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": "error", "detail": "Failed to query historical telemetry."},
        )

    items = [TelemetryRecordSnapshot(**r.to_dict()) for r in records]
    resp = HistoricalTelemetryResponse(
        items=items,
        count=len(items),
        total=total,
        limit=limit,
        offset=offset,
        has_more=(offset + len(items)) < total,
        storage_mode=STORAGE_MODE_SQLITE,
        ordering="oldest_to_newest",
        time_field="received_at",
        start_time=norm_start,
        end_time=norm_end,
        device_id=device_id,
    )
    return JSONResponse(status_code=status.HTTP_200_OK, content=resp.model_dump())


@router.get("/alerts", response_model=AlertListResponse, tags=["alerts"])
def list_active_alerts(
    request: Request,
    device_id: str | None = Query(default=None),
) -> AlertListResponse:
    """Return currently open (active and acknowledged) SQLite pollution alerts."""
    alert_repo = _get_alert_repository(request)
    records = [AlertRecordResponse(**a.to_dict()) for a in alert_repo.get_open_alerts(device_id)]
    return AlertListResponse(alerts=records, count=len(records), storage_mode=STORAGE_MODE_SQLITE)


@router.get("/alerts/history", response_model=AlertHistoryResponse, tags=["alerts"])
def list_resolved_alerts(
    request: Request,
    device_id: str | None = Query(default=None),
) -> AlertHistoryResponse:
    """Return resolved SQLite pollution alert history (oldest to newest)."""
    engine = _get_alert_engine(request)
    alert_repo = _get_alert_repository(request)
    records = [
        AlertRecordResponse(**a.to_dict())
        for a in alert_repo.get_resolved_alerts(
            device_id=device_id,
            limit=engine.config.max_history_entries,
        )
    ]
    return AlertHistoryResponse(
        alerts=records,
        count=len(records),
        ordering="oldest_to_newest",
        max_history_entries=engine.config.max_history_entries,
        storage_mode=STORAGE_MODE_SQLITE,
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
    """Acknowledge an existing active pollution alert and persist the transition."""
    engine = _get_alert_engine(request)
    alert_repo = _get_alert_repository(request)
    prev = alert_repo.get_by_id(alert_id)
    prev_status = prev.status if prev is not None else None
    prev_severity = prev.severity if prev is not None else None

    ack = engine.acknowledge_alert(alert_id)
    if ack.status == "acknowledged" and ack.alert is not None:
        try:
            alert_repo.save_transition(
                alert=ack.alert,
                event_type="acknowledged",
                previous_status=prev_status,
                previous_severity=prev_severity,
                event_timestamp=ack.processed_at,
                note=ack.message,
            )
        except sqlite3.Error:
            _resync_alert_engine(engine, alert_repo)
            logger.exception("Failed to persist alert acknowledgement.")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"status": "error", "detail": "Failed to persist alert acknowledgement."},
            )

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


def _report_error_response(exc: Exception) -> JSONResponse:
    """Map report-generation exceptions to safe, predictable HTTP responses."""
    if isinstance(exc, ReportValidationError):
        err = ValidationErrorResponse(
            detail="Invalid report query parameters.",
            errors=[
                ValidationErrorItem(
                    field="query",
                    code="INVALID_REPORT_FILTER",
                    category="metadata",
                    message=str(exc),
                )
            ],
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=err.model_dump(),
        )
    if isinstance(exc, ReportSizeLimitExceededError):
        return JSONResponse(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            content={
                "status": "error",
                "detail": str(exc),
                "row_count": exc.row_count,
                "max_rows": exc.max_rows,
            },
        )
    logger.exception("Failed to generate report from SQLite.")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"status": "error", "detail": "Failed to generate report."},
    )


@router.get(
    "/reports/telemetry.csv",
    tags=["reports"],
    responses={
        status.HTTP_413_CONTENT_TOO_LARGE: {"description": "Export exceeds MAX_REPORT_ROWS."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ValidationErrorResponse},
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"description": "Database or report generation failure."},
    },
)
def export_telemetry_csv(
    request: Request,
    device_id: str | None = Query(default=None),
    start_time: str | None = Query(default=None),
    end_time: str | None = Query(default=None),
) -> Response:
    """Stream persisted SQLite telemetry as a UTF-8 CSV attachment (17 columns)."""
    tel_repo = _get_telemetry_repository(request)
    try:
        norm_device, norm_start, norm_end, limit = validate_export_filters(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )
        row_count = tel_repo.count_for_export(
            device_id=norm_device,
            start_time=norm_start,
            end_time=norm_end,
        )
        if row_count > limit:
            raise ReportSizeLimitExceededError(row_count=row_count, max_rows=limit)
        filename = build_report_filename(
            device_id=norm_device,
            start_time=norm_start,
            end_time=norm_end,
            extension="csv",
        )
    except (ReportValidationError, ReportSizeLimitExceededError, sqlite3.Error) as exc:
        return _report_error_response(exc)

    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "X-Content-Type-Options": "nosniff",
        "X-Report-Time-Field": "received_at",
        "X-Report-Record-Count": str(row_count),
    }
    stream = iter_telemetry_csv_chunks(
        tel_repo,
        device_id=norm_device,
        start_time=norm_start,
        end_time=norm_end,
        max_rows=limit,
    )
    return StreamingResponse(
        stream,
        status_code=status.HTTP_200_OK,
        media_type="text/csv; charset=utf-8",
        headers=headers,
    )


@router.get(
    "/reports/summary.txt",
    tags=["reports"],
    responses={
        status.HTTP_413_CONTENT_TOO_LARGE: {"description": "Report exceeds MAX_REPORT_ROWS."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": ValidationErrorResponse},
        status.HTTP_500_INTERNAL_SERVER_ERROR: {"description": "Database or report generation failure."},
    },
)
def export_summary_txt(
    request: Request,
    device_id: str | None = Query(default=None),
    start_time: str | None = Query(default=None),
    end_time: str | None = Query(default=None),
) -> Response:
    """Return a UTF-8 plain-text telemetry and alert summary report attachment."""
    tel_repo = _get_telemetry_repository(request)
    alert_repo = _get_alert_repository(request)
    try:
        report_text, row_count, filename = generate_telemetry_summary_txt(
            tel_repo,
            alert_repo,
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )
    except (ReportValidationError, ReportSizeLimitExceededError, sqlite3.Error) as exc:
        return _report_error_response(exc)

    headers = {
        "Content-Disposition": f'attachment; filename="{filename}"',
        "X-Content-Type-Options": "nosniff",
        "X-Report-Time-Field": "received_at",
        "X-Report-Record-Count": str(row_count),
    }
    return Response(
        content=report_text.encode("utf-8"),
        status_code=status.HTTP_200_OK,
        media_type="text/plain; charset=utf-8",
        headers=headers,
    )
