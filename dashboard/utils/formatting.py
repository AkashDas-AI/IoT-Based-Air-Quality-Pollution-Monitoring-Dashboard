"""Presentation-only formatting utilities for dashboard display.

Independent of Streamlit and backend application imports.
Never recalculates pollution thresholds, AQI values, or alert severities.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import math
from typing import Any

NOT_AVAILABLE = "N/A"
INVALID_VALUE = "Invalid"


def format_measurement(value: Any, unit: str, precision: int = 1) -> str:
    """Format a finite numeric reading with explicit unit; never turn ``None`` into zero."""
    if value is None:
        return NOT_AVAILABLE
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return INVALID_VALUE
    if not math.isfinite(value):
        return INVALID_VALUE
    return f"{float(value):.{precision}f} {unit}"


def format_pm1_0(value: Any) -> str:
    return format_measurement(value, "µg/m³", precision=1)


def format_pm2_5(value: Any) -> str:
    return format_measurement(value, "µg/m³", precision=1)


def format_pm10(value: Any) -> str:
    return format_measurement(value, "µg/m³", precision=1)


def format_temperature(value: Any) -> str:
    return format_measurement(value, "°C", precision=1)


def format_humidity(value: Any) -> str:
    return format_measurement(value, "%", precision=1)


def format_mq_signal(value: Any) -> str:
    """Format uncalibrated broad-response MQ signal WITHOUT claiming ppm or AQI."""
    if value is None:
        return NOT_AVAILABLE
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return INVALID_VALUE
    if not math.isfinite(value):
        return INVALID_VALUE
    return f"{float(value):.1f} (raw-equiv. signal)"


def format_utc_timestamp(value: Any) -> str:
    """Format a timezone-aware UTC ISO 8601 timestamp explicitly as UTC."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return NOT_AVAILABLE
    if not isinstance(value, str):
        return INVALID_VALUE

    text = value.strip()
    norm = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(norm)
    except ValueError:
        return INVALID_VALUE
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return INVALID_VALUE

    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def format_classification(classification: Mapping[str, Any] | None) -> str:
    """Presentation-only formatter for backend ``pollution_classification`` objects."""
    if not isinstance(classification, Mapping):
        return NOT_AVAILABLE
    status = classification.get("status")
    cls_type = classification.get("classification_type")
    if status == "insufficient_data":
        return "Insufficient Data (no valid PM reading)"
    if status == "invalid_input":
        return "Invalid Data (classification unavailable)"
    if status != "classified":
        return INVALID_VALUE
    category = classification.get("category")
    if not isinstance(category, str) or not category.strip():
        return INVALID_VALUE
    basis = "Project-Defined Educational" if cls_type == "project_defined_educational" else str(cls_type or "Unknown Basis")
    return f"{category} ({basis})"


def format_alert_severity(severity: Any) -> str:
    if not isinstance(severity, str) or not severity.strip():
        return NOT_AVAILABLE
    return severity.strip().capitalize()


def format_alert_status(status: Any) -> str:
    if not isinstance(status, str) or not status.strip():
        return NOT_AVAILABLE
    return status.strip().replace("_", " ").capitalize()


def format_acknowledgement_status(acknowledged_at: Any) -> str:
    if acknowledged_at is None or (isinstance(acknowledged_at, str) and not acknowledged_at.strip()):
        return "Unacknowledged"
    formatted = format_utc_timestamp(acknowledged_at)
    if formatted == INVALID_VALUE:
        return INVALID_VALUE
    return f"Acknowledged ({formatted})"


def format_triggering_pm(values: Mapping[str, Any] | None) -> str:
    if not isinstance(values, Mapping):
        return NOT_AVAILABLE
    pm2_5 = format_pm2_5(values.get("pm2_5"))
    pm10 = format_pm10(values.get("pm10"))
    return f"PM2.5: {pm2_5} | PM10: {pm10}"
