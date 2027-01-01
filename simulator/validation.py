"""Standalone telemetry record validation matching the approved flat contract.

Validates records independently of sensor generation without mutating, clamping,
or coercing missing/invalid values.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from typing import Any

from .assembler import TelemetryRecord
from .sensors import DHT22Simulator, MQ135Simulator, MQ2Simulator, PMS5003Simulator

REQUIRED_METADATA_FIELDS: tuple[str, ...] = ("device_id", "source_type", "timestamp")
MEASUREMENT_FIELDS: tuple[str, ...] = (
    "pm1_0",
    "pm2_5",
    "pm10",
    "mq135_signal",
    "mq2_signal",
    "temperature",
    "humidity",
)
ALLOWED_KEYS: frozenset[str] = frozenset(REQUIRED_METADATA_FIELDS + MEASUREMENT_FIELDS)
ALLOWED_SOURCE_TYPES: tuple[str, ...] = ("simulated", "esp32")

MEASUREMENT_BOUNDS: dict[str, tuple[float, float]] = {
    "pm1_0": (0.0, PMS5003Simulator.MAX_PM),
    "pm2_5": (0.0, PMS5003Simulator.MAX_PM),
    "pm10": (0.0, PMS5003Simulator.MAX_PM),
    "mq135_signal": (0.0, MQ135Simulator.MAX_SIGNAL),
    "mq2_signal": (0.0, MQ2Simulator.MAX_SIGNAL),
    "temperature": (DHT22Simulator.MIN_TEMP, DHT22Simulator.MAX_TEMP),
    "humidity": (DHT22Simulator.MIN_HUMIDITY, DHT22Simulator.MAX_HUMIDITY),
}


@dataclass(frozen=True)
class ValidationErrorDetail:
    """Structured field-level validation error suitable for future API responses."""

    field: str
    code: str
    category: str  # "metadata" | "type" | "range" | "consistency"
    message: str

    def to_dict(self) -> dict[str, str]:
        return {
            "field": self.field,
            "code": self.code,
            "category": self.category,
            "message": self.message,
        }


@dataclass(frozen=True)
class ValidationResult:
    """Result of validating a single telemetry record."""

    is_valid: bool
    data: dict[str, Any] | None
    errors: tuple[ValidationErrorDetail, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "data": self.data,
            "errors": [err.to_dict() for err in self.errors],
        }


@dataclass(frozen=True)
class BatchValidationResult:
    """Result of validating a batch of telemetry records without dropping valid ones."""

    valid_records: tuple[dict[str, Any], ...]
    invalid_records: tuple[tuple[int, ValidationResult], ...]


def _parse_utc_iso8601(value: str) -> datetime | None:
    """Parse an ISO 8601 UTC timestamp ('Z' or '+00:00'); return None if invalid."""
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return None
    return parsed


def _is_valid_number(value: Any) -> bool:
    """Return True for finite int/float (excluding bool)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value)


def validate_record(record: TelemetryRecord | Mapping[str, Any]) -> ValidationResult:
    """Validate a single telemetry record against the approved flat 10-field contract.

    Does not mutate, clamp, or silently repair invalid inputs. Missing measurements
    represented as ``None`` are accepted and preserved as ``None``.
    """
    if isinstance(record, TelemetryRecord):
        raw = record.to_dict()
    elif isinstance(record, Mapping):
        raw = dict(record)
    else:
        err = ValidationErrorDetail(
            field="$",
            code="INVALID_RECORD_TYPE",
            category="type",
            message="Telemetry record must be a mapping or TelemetryRecord instance.",
        )
        return ValidationResult(is_valid=False, data=None, errors=(err,))

    errors: list[ValidationErrorDetail] = []

    # Reject unexpected keys (e.g., nested 'readings' or legacy field names)
    unexpected = sorted(set(raw.keys()) - ALLOWED_KEYS)
    for key in unexpected:
        errors.append(
            ValidationErrorDetail(
                field=str(key),
                code="UNEXPECTED_FIELD",
                category="metadata",
                message=f"Unexpected field '{key}' is not part of the approved flat contract.",
            )
        )

    # 1. Metadata validation
    if "device_id" not in raw:
        errors.append(
            ValidationErrorDetail("device_id", "MISSING_METADATA", "metadata", "device_id is required.")
        )
    elif not isinstance(raw["device_id"], str):
        errors.append(
            ValidationErrorDetail("device_id", "INVALID_TYPE", "type", "device_id must be a string.")
        )
    elif not raw["device_id"].strip():
        errors.append(
            ValidationErrorDetail(
                "device_id", "EMPTY_DEVICE_ID", "metadata", "device_id must be a non-empty string."
            )
        )

    if "source_type" not in raw:
        errors.append(
            ValidationErrorDetail("source_type", "MISSING_METADATA", "metadata", "source_type is required.")
        )
    elif not isinstance(raw["source_type"], str):
        errors.append(
            ValidationErrorDetail("source_type", "INVALID_TYPE", "type", "source_type must be a string.")
        )
    elif raw["source_type"] not in ALLOWED_SOURCE_TYPES:
        allowed = ", ".join(ALLOWED_SOURCE_TYPES)
        errors.append(
            ValidationErrorDetail(
                "source_type",
                "INVALID_SOURCE_TYPE",
                "metadata",
                f"source_type must be one of: {allowed}.",
            )
        )

    if "timestamp" not in raw:
        errors.append(
            ValidationErrorDetail("timestamp", "MISSING_METADATA", "metadata", "timestamp is required.")
        )
    elif not isinstance(raw["timestamp"], str):
        errors.append(
            ValidationErrorDetail("timestamp", "INVALID_TYPE", "type", "timestamp must be a string.")
        )
    elif _parse_utc_iso8601(raw["timestamp"]) is None:
        errors.append(
            ValidationErrorDetail(
                "timestamp",
                "INVALID_TIMESTAMP",
                "metadata",
                "timestamp must be a valid timezone-aware UTC ISO 8601 string ('Z' or '+00:00').",
            )
        )

    # 2. Measurement validation
    validated_measurements: dict[str, int | float | None] = {}
    for field in MEASUREMENT_FIELDS:
        if field not in raw or raw[field] is None:
            validated_measurements[field] = None
            continue

        val = raw[field]
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            errors.append(
                ValidationErrorDetail(
                    field, "INVALID_NUMERIC_TYPE", "type", f"{field} must be a finite number or null."
                )
            )
            continue

        if not _is_valid_number(val):
            errors.append(
                ValidationErrorDetail(
                    field, "NON_FINITE_VALUE", "range", f"{field} must be finite (NaN/Infinity rejected)."
                )
            )
            continue

        low, high = MEASUREMENT_BOUNDS[field]
        if val < low or val > high:
            errors.append(
                ValidationErrorDetail(
                    field,
                    "OUT_OF_RANGE",
                    "range",
                    f"{field} value {val} is outside allowed range [{low}, {high}].",
                )
            )
            continue

        validated_measurements[field] = val

    # 3. Cross-field PM ordering consistency (checked across all present pairs)
    pm_pairs = (("pm1_0", "pm2_5"), ("pm2_5", "pm10"), ("pm1_0", "pm10"))
    for smaller, larger in pm_pairs:
        s_val = validated_measurements.get(smaller)
        l_val = validated_measurements.get(larger)
        if s_val is not None and l_val is not None and s_val > l_val:
            errors.append(
                ValidationErrorDetail(
                    f"{smaller},{larger}",
                    "PM_ORDER_VIOLATION",
                    "consistency",
                    f"Expected {smaller} ({s_val}) <= {larger} ({l_val}).",
                )
            )

    if errors:
        return ValidationResult(is_valid=False, data=None, errors=tuple(errors))

    clean_record: dict[str, Any] = {
        "device_id": raw["device_id"],
        "source_type": raw["source_type"],
        "timestamp": raw["timestamp"],
        **validated_measurements,
    }
    return ValidationResult(is_valid=True, data=clean_record, errors=())


def validate_batch(
    records: Iterable[TelemetryRecord | Mapping[str, Any]],
) -> BatchValidationResult:
    """Validate an iterable of telemetry records, preserving valid ones."""
    valid: list[dict[str, Any]] = []
    invalid: list[tuple[int, ValidationResult]] = []

    for index, record in enumerate(records):
        result = validate_record(record)
        if result.is_valid and result.data is not None:
            valid.append(result.data)
        else:
            invalid.append((index, result))

    return BatchValidationResult(
        valid_records=tuple(valid),
        invalid_records=tuple(invalid),
    )
