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


class IngestionAcceptedResponse(BaseModel):
    """Acknowledgement body for validated telemetry (NOT durably persisted yet)."""

    status: str = Field(default="accepted")
    persisted: bool = Field(default=False)
    storage_status: str = Field(default="not_persisted_in_memory_only")
    received_at: str
    data: dict[str, Any]
    pollution_classification: PollutionClassificationResponse
    official_aqi_readiness: OfficialAqiReadinessResponse
