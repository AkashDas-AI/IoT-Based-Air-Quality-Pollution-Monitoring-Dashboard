"""Deterministic project-defined particulate pollution classifier.

Follows ``docs/POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md``.
Does NOT calculate official CPCB National AQI and does NOT depend on FastAPI,
SQLite, alerts, or simulator internals.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
from typing import Any

from ..core.thresholds import (
    CLASSIFICATION_TYPE,
    MAX_PM_VALUE,
    MIN_PM_VALUE,
    OFFICIAL_AQI_STATUS_UNAVAILABLE,
    PARTICULATE_UNIT,
    PM10_THRESHOLDS,
    PM2_5_THRESHOLDS,
    ThresholdBand,
)


@dataclass(frozen=True)
class ClassificationResult:
    """Immutable result of classifying PM2.5 and/or PM10 measurements."""

    status: str  # "classified" | "insufficient_data" | "invalid_input"
    category: str | None
    severity_rank: int | None
    pm2_5: float | None
    pm10: float | None
    unit: str
    basis: str
    evaluated_at: str
    message: str
    classification_type: str = CLASSIFICATION_TYPE
    official_aqi_status: str = OFFICIAL_AQI_STATUS_UNAVAILABLE

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary."""
        return {
            "status": self.status,
            "classification_type": self.classification_type,
            "official_aqi_status": self.official_aqi_status,
            "category": self.category,
            "severity_rank": self.severity_rank,
            "pm2_5": self.pm2_5,
            "pm10": self.pm10,
            "unit": self.unit,
            "basis": self.basis,
            "evaluated_at": self.evaluated_at,
            "message": self.message,
        }


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _resolve_timestamp(evaluated_at: datetime | str | None) -> tuple[str | None, str | None]:
    """Return ``(utc_iso_string, error_message)`` without reinterpreting naive timestamps."""
    if evaluated_at is None:
        return _format_utc(datetime.now(timezone.utc)), None

    if isinstance(evaluated_at, datetime):
        if evaluated_at.tzinfo is None or evaluated_at.utcoffset() != timedelta(0):
            return None, "evaluated_at must be a timezone-aware UTC datetime."
        return _format_utc(evaluated_at), None

    if isinstance(evaluated_at, str):
        normalized = evaluated_at[:-1] + "+00:00" if evaluated_at.endswith("Z") else evaluated_at
        try:
            parsed = datetime.fromisoformat(normalized)
        except ValueError:
            return None, "evaluated_at string is not valid ISO 8601."
        if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
            return None, "evaluated_at string must be timezone-aware UTC ('Z' or '+00:00')."
        return _format_utc(parsed), None

    return None, "evaluated_at must be a UTC datetime, UTC ISO 8601 string, or None."


def _validate_pm(name: str, value: Any) -> tuple[float | None, str | None]:
    """Validate a single PM reading returning ``(float_value_or_none, error_message)``."""
    if value is None:
        return None, None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, f"{name} must be a finite number or None."
    if not math.isfinite(value):
        return None, f"{name} must be finite (NaN/Infinity rejected)."
    if value < MIN_PM_VALUE or value > MAX_PM_VALUE:
        return None, f"{name} value {value} is outside allowed range [{MIN_PM_VALUE}, {MAX_PM_VALUE}]."
    return float(value), None


def _lookup_band(value: float, bands: tuple[ThresholdBand, ...]) -> ThresholdBand:
    for band in bands:
        if band.matches(value):
            return band
    raise ValueError(f"Value {value} did not match any configured threshold band.")


def classify_pollution(
    pm2_5: Any,
    pm10: Any,
    evaluated_at: datetime | str | None = None,
) -> ClassificationResult:
    """Classify particulate pollution using project-defined PM2.5/PM10 thresholds.

    Never raises for ordinary invalid measurement or timestamp input; returns
    ``status="invalid_input"`` with clear explanatory ``message``.
    """
    ts_str, ts_err = _resolve_timestamp(evaluated_at)
    if ts_err is not None or ts_str is None:
        fallback_ts = _format_utc(datetime.now(timezone.utc))
        return ClassificationResult(
            status="invalid_input",
            category=None,
            severity_rank=None,
            pm2_5=None,
            pm10=None,
            unit=PARTICULATE_UNIT,
            basis="invalid_input",
            evaluated_at=fallback_ts,
            message=ts_err or "Invalid evaluated_at timestamp.",
        )

    pm2_5_val, err_25 = _validate_pm("pm2_5", pm2_5)
    pm10_val, err_10 = _validate_pm("pm10", pm10)

    errors = [e for e in (err_25, err_10) if e is not None]
    if errors:
        return ClassificationResult(
            status="invalid_input",
            category=None,
            severity_rank=None,
            pm2_5=pm2_5_val,
            pm10=pm10_val,
            unit=PARTICULATE_UNIT,
            basis="invalid_input",
            evaluated_at=ts_str,
            message=" ".join(errors),
        )

    if pm2_5_val is None and pm10_val is None:
        return ClassificationResult(
            status="insufficient_data",
            category=None,
            severity_rank=None,
            pm2_5=None,
            pm10=None,
            unit=PARTICULATE_UNIT,
            basis="no_valid_pm_data",
            evaluated_at=ts_str,
            message="No valid PM2.5 or PM10 measurement supplied; classification unavailable.",
        )

    if pm2_5_val is not None and pm10_val is not None:
        band_25 = _lookup_band(pm2_5_val, PM2_5_THRESHOLDS)
        band_10 = _lookup_band(pm10_val, PM10_THRESHOLDS)
        chosen = band_25 if band_25.rank >= band_10.rank else band_10
        basis = "worst_of_pm2_5_and_pm10"
        msg = (
            f"Project-defined category '{chosen.category}' (rank {chosen.rank}) "
            f"selected as worst of PM2.5 ({band_25.category}) and PM10 ({band_10.category})."
        )
    elif pm2_5_val is not None:
        chosen = _lookup_band(pm2_5_val, PM2_5_THRESHOLDS)
        basis = "pm2_5_only"
        msg = f"Project-defined category '{chosen.category}' (rank {chosen.rank}) from PM2.5 only."
    else:
        assert pm10_val is not None
        chosen = _lookup_band(pm10_val, PM10_THRESHOLDS)
        basis = "pm10_only"
        msg = f"Project-defined category '{chosen.category}' (rank {chosen.rank}) from PM10 only."

    return ClassificationResult(
        status="classified",
        category=chosen.category,
        severity_rank=chosen.rank,
        pm2_5=pm2_5_val,
        pm10=pm10_val,
        unit=PARTICULATE_UNIT,
        basis=basis,
        evaluated_at=ts_str,
        message=msg,
    )
