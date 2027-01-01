"""Standalone official CPCB National AQI data-sufficiency and readiness evaluator.

Determines ONLY whether supplied pollutant averaging windows meet documented
prerequisites for official CPCB AQI calculation. Does **NOT** calculate,
approximate, or return a numeric official AQI value.

Distinct requirements enforced:
    1. Individual pollutant sub-index completeness: >= 16 valid hours for
       24-hour averaged pollutants (PM2.5, PM10, NO2, SO2, NH3, Pb); full
       8-hour averaging period required for CO and O3 (project conservative rule
       documented explicitly alongside CPCB methodology).
    2. Overall AQI count rule: >= 3 qualifying pollutant sub-indices.
    3. Particulate requirement: at least one qualifying pollutant must be
       ``pm2_5`` or ``pm10``.

MQ-135 and MQ-2 generic broad-response signals are NEVER accepted as official
pollutant concentrations.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import math
from typing import Any

REQUIRED_AVERAGING_PERIODS: dict[str, int] = {
    "pm2_5": 24,
    "pm10": 24,
    "no2": 24,
    "so2": 24,
    "nh3": 24,
    "pb": 24,
    "co": 8,
    "o3": 8,
}

MIN_VALID_HOURS_24H = 16.0
MIN_VALID_HOURS_8H = 8.0
MIN_QUALIFYING_POLLUTANTS = 3
PARTICULATE_POLLUTANTS: frozenset[str] = frozenset({"pm2_5", "pm10"})


@dataclass(frozen=True)
class AqiReadinessResult:
    """Immutable result describing official CPCB AQI data readiness only."""

    status: str  # "unavailable" | "insufficient_pollutants" | "insufficient_data_completeness" | "invalid_input" | "eligible_for_calculation"
    official_aqi_available: bool
    qualifying_pollutants: tuple[str, ...]
    insufficient_pollutants: tuple[str, ...]
    missing_pollutants: tuple[str, ...]
    required_averaging_periods: dict[str, int]
    data_completeness: dict[str, float]
    reason: str
    evaluated_at: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a JSON-compatible dictionary (no numeric AQI value)."""
        return {
            "status": self.status,
            "official_aqi_available": self.official_aqi_available,
            "qualifying_pollutants": list(self.qualifying_pollutants),
            "insufficient_pollutants": list(self.insufficient_pollutants),
            "missing_pollutants": list(self.missing_pollutants),
            "required_averaging_periods": dict(self.required_averaging_periods),
            "data_completeness": dict(self.data_completeness),
            "reason": self.reason,
            "evaluated_at": self.evaluated_at,
        }


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _resolve_timestamp(value: Any) -> tuple[str | None, str | None]:
    if value is None:
        return _format_utc(datetime.now(timezone.utc)), None
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() != timedelta(0):
            return None, "Timestamp must be timezone-aware UTC."
        return _format_utc(value), None
    if isinstance(value, str):
        norm = value[:-1] + "+00:00" if value.endswith("Z") else value
        try:
            parsed = datetime.fromisoformat(norm)
        except ValueError:
            return None, "Timestamp is not valid ISO 8601."
        if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
            return None, "Timestamp must be timezone-aware UTC ('Z' or '+00:00')."
        return _format_utc(parsed), None
    return None, "Timestamp must be a UTC datetime or ISO 8601 string."


def _is_non_negative_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return math.isfinite(value) and value >= 0.0


def evaluate_aqi_readiness(
    pollutant_data: Mapping[str, Mapping[str, Any]],
    evaluated_at: datetime | str | None = None,
) -> AqiReadinessResult:
    """Evaluate whether supplied pollutant averaging windows satisfy CPCB prerequisites.

    Expected entry structure per pollutant key (keys in ``REQUIRED_AVERAGING_PERIODS``):
        - ``value``: non-negative finite number (concentration)
        - ``averaging_period_hours``: must match required 24 or 8 hours
        - ``valid_hours``: non-negative finite hours of valid observations
        - ``is_averaged``: ``True`` (instantaneous readings are never treated as averages)
        - ``window_end``: timezone-aware UTC ISO 8601 string or UTC datetime
    """
    ts_str, ts_err = _resolve_timestamp(evaluated_at)
    if ts_err is not None or ts_str is None:
        return AqiReadinessResult(
            status="invalid_input",
            official_aqi_available=False,
            qualifying_pollutants=(),
            insufficient_pollutants=(),
            missing_pollutants=tuple(REQUIRED_AVERAGING_PERIODS.keys()),
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness={},
            reason=ts_err or "Invalid evaluated_at timestamp.",
            evaluated_at=_format_utc(datetime.now(timezone.utc)),
        )

    if not isinstance(pollutant_data, Mapping):
        return AqiReadinessResult(
            status="invalid_input",
            official_aqi_available=False,
            qualifying_pollutants=(),
            insufficient_pollutants=(),
            missing_pollutants=tuple(REQUIRED_AVERAGING_PERIODS.keys()),
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness={},
            reason="pollutant_data must be a mapping keyed by supported pollutant identifier.",
            evaluated_at=ts_str,
        )

    if not pollutant_data:
        return AqiReadinessResult(
            status="unavailable",
            official_aqi_available=False,
            qualifying_pollutants=(),
            insufficient_pollutants=(),
            missing_pollutants=tuple(REQUIRED_AVERAGING_PERIODS.keys()),
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness={},
            reason="No pollutant data supplied; official CPCB AQI is unavailable.",
            evaluated_at=ts_str,
        )

    # Reject unsupported identifiers (including generic MQ-135 / MQ-2 signals)
    unsupported = sorted(set(pollutant_data.keys()) - set(REQUIRED_AVERAGING_PERIODS.keys()))
    if unsupported:
        return AqiReadinessResult(
            status="invalid_input",
            official_aqi_available=False,
            qualifying_pollutants=(),
            insufficient_pollutants=(),
            missing_pollutants=tuple(REQUIRED_AVERAGING_PERIODS.keys()),
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness={},
            reason=(
                f"Unsupported pollutant identifier(s): {', '.join(unsupported)}. "
                "Generic MQ-135/MQ-2 signals and unapproved keys cannot be used for official AQI."
            ),
            evaluated_at=ts_str,
        )

    qualifying: list[str] = []
    insufficient: list[str] = []
    completeness: dict[str, float] = {}
    invalid_reasons: list[str] = []

    for pollutant, entry in sorted(pollutant_data.items()):
        required_hours = REQUIRED_AVERAGING_PERIODS[pollutant]
        min_valid_hours = MIN_VALID_HOURS_24H if required_hours == 24 else MIN_VALID_HOURS_8H

        if not isinstance(entry, Mapping):
            invalid_reasons.append(f"{pollutant}: entry must be a mapping.")
            continue

        val = entry.get("value")
        if val is None:
            insufficient.append(pollutant)
            completeness[pollutant] = 0.0
            continue

        if not _is_non_negative_finite_number(val):
            invalid_reasons.append(f"{pollutant}: value must be a non-negative finite number.")
            continue

        win_end = entry.get("window_end")
        if win_end is None:
            invalid_reasons.append(f"{pollutant}: window_end UTC timestamp is required.")
            continue
        _, win_err = _resolve_timestamp(win_end)
        if win_err is not None:
            invalid_reasons.append(f"{pollutant}: invalid window_end ({win_err}).")
            continue

        is_averaged = entry.get("is_averaged")
        if not isinstance(is_averaged, bool):
            invalid_reasons.append(f"{pollutant}: is_averaged must be a boolean.")
            continue

        avg_hours = entry.get("averaging_period_hours")
        if not _is_non_negative_finite_number(avg_hours) or avg_hours != required_hours:
            invalid_reasons.append(
                f"{pollutant}: averaging_period_hours must equal {required_hours}h."
            )
            continue

        valid_hours = entry.get("valid_hours")
        if not _is_non_negative_finite_number(valid_hours) or valid_hours > required_hours:
            invalid_reasons.append(
                f"{pollutant}: valid_hours must be a finite number in [0, {required_hours}]."
            )
            continue

        ratio = round(float(valid_hours) / float(required_hours), 4)
        completeness[pollutant] = ratio

        if not is_averaged or valid_hours < min_valid_hours:
            insufficient.append(pollutant)
            continue

        qualifying.append(pollutant)

    missing = tuple(p for p in REQUIRED_AVERAGING_PERIODS if p not in pollutant_data)

    if invalid_reasons:
        return AqiReadinessResult(
            status="invalid_input",
            official_aqi_available=False,
            qualifying_pollutants=tuple(qualifying),
            insufficient_pollutants=tuple(insufficient),
            missing_pollutants=missing,
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness=completeness,
            reason="; ".join(invalid_reasons),
            evaluated_at=ts_str,
        )

    has_pm = any(p in PARTICULATE_POLLUTANTS for p in qualifying)

    if len(qualifying) >= MIN_QUALIFYING_POLLUTANTS and has_pm:
        return AqiReadinessResult(
            status="eligible_for_calculation",
            official_aqi_available=False,
            qualifying_pollutants=tuple(qualifying),
            insufficient_pollutants=tuple(insufficient),
            missing_pollutants=missing,
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness=completeness,
            reason=(
                "Readiness prerequisites met (>= 3 qualifying pollutants including PM2.5 or PM10). "
                "No official AQI value has been calculated in Phase 5 - Task 3."
            ),
            evaluated_at=ts_str,
        )

    if insufficient and len(qualifying) + len(insufficient) >= MIN_QUALIFYING_POLLUTANTS:
        return AqiReadinessResult(
            status="insufficient_data_completeness",
            official_aqi_available=False,
            qualifying_pollutants=tuple(qualifying),
            insufficient_pollutants=tuple(insufficient),
            missing_pollutants=missing,
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness=completeness,
            reason=(
                "One or more pollutants lack required valid averaging hours or are "
                "instantaneous readings (not averaged)."
            ),
            evaluated_at=ts_str,
        )

    if len(qualifying) >= MIN_QUALIFYING_POLLUTANTS and not has_pm:
        return AqiReadinessResult(
            status="insufficient_pollutants",
            official_aqi_available=False,
            qualifying_pollutants=tuple(qualifying),
            insufficient_pollutants=tuple(insufficient),
            missing_pollutants=missing,
            required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
            data_completeness=completeness,
            reason="At least one qualifying particulate pollutant (pm2_5 or pm10) is required.",
            evaluated_at=ts_str,
        )

    return AqiReadinessResult(
        status="insufficient_pollutants",
        official_aqi_available=False,
        qualifying_pollutants=tuple(qualifying),
        insufficient_pollutants=tuple(insufficient),
        missing_pollutants=missing,
        required_averaging_periods=dict(REQUIRED_AVERAGING_PERIODS),
        data_completeness=completeness,
        reason=(
            f"Only {len(qualifying)} qualifying pollutant(s) available; "
            f"official CPCB AQI requires >= {MIN_QUALIFYING_POLLUTANTS} including pm2_5 or pm10."
        ),
        evaluated_at=ts_str,
    )
