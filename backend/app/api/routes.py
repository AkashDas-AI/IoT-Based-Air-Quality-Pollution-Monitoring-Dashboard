"""FastAPI HTTP REST routes for Phase 4 - Task 4.

Project Author: Akash Das
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from ..core.config import Settings
from ..schemas.telemetry import (
    HealthResponse,
    IngestionAcceptedResponse,
    OfficialAqiReadinessResponse,
    PollutionClassificationResponse,
    ValidationErrorItem,
    ValidationErrorResponse,
)
from ..services.ingestion import (
    current_utc_timestamp,
    evaluate_ingested_telemetry,
    process_telemetry_payload,
)

router = APIRouter(prefix="/api/v1", tags=["telemetry"])


def _reject_non_finite_constant(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant '{token}' is not allowed.")


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Report API availability honestly (persistence not implemented yet)."""
    settings = Settings.from_env()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        persistence_implemented=False,
        database_status="not_implemented",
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

    classification, readiness = evaluate_ingested_telemetry(result.data, received_at)
    accepted = IngestionAcceptedResponse(
        status="accepted",
        persisted=False,
        storage_status="not_persisted_in_memory_only",
        received_at=received_at,
        data=result.data,
        pollution_classification=PollutionClassificationResponse(**classification.to_dict()),
        official_aqi_readiness=OfficialAqiReadinessResponse(**readiness.to_dict()),
    )
    return JSONResponse(status_code=status.HTTP_202_ACCEPTED, content=accepted.model_dump())
