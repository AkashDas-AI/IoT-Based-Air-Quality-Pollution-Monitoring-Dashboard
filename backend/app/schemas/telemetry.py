"""Pydantic response schemas for health and telemetry ingestion endpoints.

Project Author: Akash Das
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health status payload reporting availability without claiming DB readiness."""

    status: str = Field(default="ok")
    service: str
    version: str
    persistence_implemented: bool = Field(default=False)
    database_status: str = Field(default="not_implemented")
    timestamp: str


class ValidationErrorItem(BaseModel):
    """Field-level validation error matching simulator.validation.ValidationErrorDetail."""

    field: str
    code: str
    category: str
    message: str


class ValidationErrorResponse(BaseModel):
    """Structured error body returned for rejected telemetry payloads."""

    status: str = Field(default="rejected")
    detail: str
    errors: list[ValidationErrorItem]


class PollutionClassificationResponse(BaseModel):
    """Project-defined particulate classification result (NOT official CPCB AQI)."""

    status: str
    classification_type: str
    official_aqi_status: str
    category: str | None
    severity_rank: int | None
    pm2_5: float | None
    pm10: float | None
    unit: str
    basis: str
    evaluated_at: str
    message: str


class OfficialAqiReadinessResponse(BaseModel):
    """Official CPCB AQI data-sufficiency evaluation (no numeric AQI calculated)."""

    status: str
    official_aqi_available: bool
    qualifying_pollutants: list[str]
    insufficient_pollutants: list[str]
    missing_pollutants: list[str]
    required_averaging_periods: dict[str, int]
    data_completeness: dict[str, float]
    reason: str
    evaluated_at: str


class AlertRecordResponse(BaseModel):
    """Serialized immutable pollution alert record (notification_status='not_sent')."""

    alert_id: str
    device_id: str
    source_type: str
    severity: str
    severity_rank: int
    pollution_category: str
    triggering_pollutant_values: dict[str, float | None]
    unit: str
    triggered_at: str
    message: str
    status: str
    acknowledged_at: str | None
    resolved_at: str | None
    rule_id: str
    notification_status: str = Field(default="not_sent")
    last_observed_at: str
    suppression_count: int


class AlertEvaluationApiResponse(BaseModel):
    """Result of evaluating a validated Phase 5 classification against the alert engine."""

    action: str
    alert: AlertRecordResponse | None
    created: bool
    suppressed: bool
    cooldown_active: bool
    message: str
    evaluated_at: str


class AlertListResponse(BaseModel):
    """Open (active and acknowledged) in-memory pollution alerts."""

    alerts: list[AlertRecordResponse]
    count: int
    storage_mode: str = Field(default="in_memory_only")


class AlertHistoryResponse(BaseModel):
    """Bounded in-memory resolved pollution alert history."""

    alerts: list[AlertRecordResponse]
    count: int
    ordering: str = Field(default="oldest_to_newest")
    max_history_entries: int
    storage_mode: str = Field(default="in_memory_only")


class AlertAcknowledgementApiResponse(BaseModel):
    """Result of acknowledging a pollution alert."""

    status: str
    alert: AlertRecordResponse | None
    message: str
    processed_at: str


class TelemetryRecordSnapshot(BaseModel):
    """Snapshot of an accepted telemetry record with ingestion evaluation metadata."""

    data: dict[str, Any]
    received_at: str
    pollution_classification: PollutionClassificationResponse
    official_aqi_readiness: OfficialAqiReadinessResponse


class LatestTelemetryResponse(BaseModel):
    """Response for ``GET /api/v1/readings/latest`` (in-memory only)."""

    found: bool
    storage_mode: str = Field(default="in_memory_only")
    data: TelemetryRecordSnapshot | None


class RecentTelemetryResponse(BaseModel):
    """Response for ``GET /api/v1/readings/recent``."""

    items: list[TelemetryRecordSnapshot]
    count: int
    limit: int
    storage_mode: str = Field(default="sqlite")
    ordering: str = Field(default="oldest_to_newest")


class HistoricalTelemetryResponse(BaseModel):
    """Response for ``GET /api/v1/readings/history`` (bounded offset pagination)."""

    items: list[TelemetryRecordSnapshot]
    count: int
    total: int
    limit: int
    offset: int
    has_more: bool
    storage_mode: str = Field(default="sqlite")
    ordering: str = Field(default="oldest_to_newest")
    time_field: str = Field(default="received_at")
    start_time: str | None = None
    end_time: str | None = None
    device_id: str | None = None


class IngestionAcceptedResponse(BaseModel):
    """Acknowledgement body for validated telemetry (NOT durably persisted yet)."""

    status: str = Field(default="accepted")
    persisted: bool = Field(default=False)
    storage_status: str = Field(default="not_persisted_in_memory_only")
    received_at: str
    data: dict[str, Any]
    pollution_classification: PollutionClassificationResponse
    official_aqi_readiness: OfficialAqiReadinessResponse
    alert_evaluation: AlertEvaluationApiResponse
