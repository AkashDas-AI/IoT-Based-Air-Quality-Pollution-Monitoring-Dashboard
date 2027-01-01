"""Telemetry ingestion service reusing shared validation, classification, and readiness.

No SQLite persistence is performed yet. Accepted records are validated,
classified using project-defined particulate thresholds, checked for official
CPCB AQI data readiness (without calculating official AQI), and acknowledged
strictly for the in-memory processing path.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from simulator.validation import ValidationResult, validate_record

from ..schemas.alerts import AlertEvaluationResult
from .alert_engine import PollutionAlertEngine
from .aqi_readiness import REQUIRED_AVERAGING_PERIODS, AqiReadinessResult, evaluate_aqi_readiness
from .pollution_classifier import ClassificationResult, classify_pollution


def current_utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def process_telemetry_payload(payload: Mapping[str, Any]) -> tuple[ValidationResult, str]:
    """Validate an incoming telemetry payload using the shared validator."""
    received_at = current_utc_timestamp()
    result = validate_record(payload)
    return result, received_at


def evaluate_ingested_telemetry(
    validated_data: Mapping[str, Any],
    received_at: str,
) -> tuple[ClassificationResult, AqiReadinessResult]:
    """Evaluate project-defined classification and official AQI readiness.

    Uses only supported particulate fields (``pm2_5``, ``pm10``) — never MQ
    signals — and accurately marks instantaneous readings as non-averaged.
    """
    pm2_5 = validated_data.get("pm2_5")
    pm10 = validated_data.get("pm10")

    classification = classify_pollution(pm2_5=pm2_5, pm10=pm10, evaluated_at=received_at)

    pollutant_windows: dict[str, dict[str, Any]] = {}
    sample_ts = validated_data["timestamp"]
    for key in ("pm2_5", "pm10"):
        val = validated_data.get(key)
        if val is not None:
            pollutant_windows[key] = {
                "value": val,
                "averaging_period_hours": REQUIRED_AVERAGING_PERIODS[key],
                "valid_hours": 0.0,
                "is_averaged": False,
                "window_end": sample_ts,
            }

    readiness = evaluate_aqi_readiness(pollutant_windows, evaluated_at=received_at)
    return classification, readiness


def evaluate_ingested_alerts(
    validated_data: Mapping[str, Any],
    classification: ClassificationResult,
    received_at: str,
    alert_engine: PollutionAlertEngine,
) -> AlertEvaluationResult:
    """Evaluate a validated Phase 5 classification in the app-owned alert engine.

    Uses only project-defined classification output — never official AQI
    readiness or raw MQ-135/MQ-2 signals.
    """
    return alert_engine.process_classification(
        device_id=validated_data["device_id"],
        source_type=validated_data["source_type"],
        classification=classification,
        observed_at=received_at,
    )
