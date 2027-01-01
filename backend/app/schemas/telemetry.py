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


class IngestionAcceptedResponse(BaseModel):
    """Acknowledgement body for validated telemetry (NOT durably persisted yet)."""

    status: str = Field(default="accepted")
    persisted: bool = Field(default=False)
    storage_status: str = Field(default="not_persisted_in_memory_only")
    received_at: str
    data: dict[str, Any]
