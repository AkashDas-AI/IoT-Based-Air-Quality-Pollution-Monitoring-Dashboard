"""Unit tests for Phase 5 - Task 3 official AQI data-sufficiency and readiness evaluator.

All fixtures below are **synthetic test data only** — not real environmental readings.
Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from typing import Any

import pytest

from backend.app.services.aqi_readiness import (
    REQUIRED_AVERAGING_PERIODS,
    AqiReadinessResult,
    evaluate_aqi_readiness,
)

FIXED_TS = datetime(2027, 1, 1, 8, 0, 0, tzinfo=timezone.utc)
WIN_END = "2027-01-01T08:00:00Z"


def _win(
    value: Any,
    hours: int = 24,
    valid_hours: float | None = None,
    is_averaged: bool = True,
    window_end: Any = WIN_END,
) -> dict[str, Any]:
    return {
        "value": value,
        "averaging_period_hours": hours,
        "valid_hours": float(hours) if valid_hours is None else valid_hours,
        "is_averaged": is_averaged,
        "window_end": window_end,
    }


def test_empty_and_current_telemetry_not_eligible() -> None:
    empty = evaluate_aqi_readiness({}, evaluated_at=FIXED_TS)
    assert empty.status == "unavailable"
    assert empty.official_aqi_available is False

    # Passing generic MQ signal from Phase 4 telemetry must be rejected
    raw_mq = evaluate_aqi_readiness({"mq135_signal": _win(140.0)}, evaluated_at=FIXED_TS)
    assert raw_mq.status == "invalid_input"
    assert raw_mq.official_aqi_available is False


def test_only_pm2_5_and_pm10_insufficient_pollutants() -> None:
    res = evaluate_aqi_readiness(
        {"pm2_5": _win(25.0, 24, 18.0), "pm10": _win(45.0, 24, 18.0)},
        evaluated_at=FIXED_TS,
    )
    assert res.status == "insufficient_pollutants"
    assert res.official_aqi_available is False
    assert set(res.qualifying_pollutants) == {"pm2_5", "pm10"}


def test_three_pollutants_without_pm_rejected() -> None:
    res = evaluate_aqi_readiness(
        {
            "no2": _win(30.0, 24, 20.0),
            "so2": _win(15.0, 24, 20.0),
            "co": _win(1.2, 8, 8.0),
        },
        evaluated_at=FIXED_TS,
    )
    assert res.status == "insufficient_pollutants"
    assert "pm2_5 or pm10" in res.reason


@pytest.mark.parametrize("pm_key", ["pm2_5", "pm10"])
def test_three_qualifying_pollutants_with_pm_eligible(pm_key: str) -> None:
    res = evaluate_aqi_readiness(
        {
            pm_key: _win(35.0, 24, 16.0),
            "no2": _win(40.0, 24, 20.0),
            "co": _win(1.0, 8, 8.0),
        },
        evaluated_at=FIXED_TS,
    )
    assert res.status == "eligible_for_calculation"
    assert res.official_aqi_available is False  # NO AQI calculated in Task 3
    assert len(res.qualifying_pollutants) == 3
    assert res.data_completeness[pm_key] == pytest.approx(16.0 / 24.0, rel=1e-3)


def test_inadequate_completeness_and_instantaneous_readings() -> None:
    res = evaluate_aqi_readiness(
        {
            "pm2_5": _win(35.0, 24, 12.0),  # < 16h
            "no2": _win(40.0, 24, 24.0, is_averaged=False),  # instantaneous
            "co": _win(1.0, 8, 8.0),
        },
        evaluated_at=FIXED_TS,
    )
    assert res.status == "insufficient_data_completeness"
    assert res.official_aqi_available is False
    assert set(res.insufficient_pollutants) == {"pm2_5", "no2"}
    assert res.qualifying_pollutants == ("co",)


def test_null_value_marked_insufficient_never_zero() -> None:
    res = evaluate_aqi_readiness(
        {
            "pm2_5": _win(None, 24, 0.0),
            "pm10": _win(40.0, 24, 20.0),
            "no2": _win(25.0, 24, 20.0),
        },
        evaluated_at=FIXED_TS,
    )
    assert res.status == "insufficient_data_completeness"
    assert "pm2_5" in res.insufficient_pollutants
    assert res.data_completeness["pm2_5"] == 0.0


@pytest.mark.parametrize(
    "bad_value",
    [-1.0, True, False, "25", math.nan, math.inf, -math.inf],
)
def test_invalid_numeric_values_rejected(bad_value: Any) -> None:
    res = evaluate_aqi_readiness({"pm2_5": _win(bad_value)}, evaluated_at=FIXED_TS)
    assert res.status == "invalid_input"
    assert res.official_aqi_available is False


def test_invalid_averaging_period_timestamp_and_serialization() -> None:
    bad_avg = evaluate_aqi_readiness({"co": _win(1.0, hours=24, valid_hours=20.0)}, evaluated_at=FIXED_TS)
    assert bad_avg.status == "invalid_input"

    bad_ts = evaluate_aqi_readiness({"pm2_5": _win(20.0, window_end="2027-01-01T08:00:00")}, evaluated_at=FIXED_TS)
    assert bad_ts.status == "invalid_input"

    bad_eval_ts = evaluate_aqi_readiness({}, evaluated_at=datetime(2027, 1, 1, 8, 0, 0))
    assert bad_eval_ts.status == "invalid_input"

    # Deterministic & JSON serializable
    data = {"pm2_5": _win(25.0, 24, 18.0), "pm10": _win(45.0, 24, 18.0), "o3": _win(50.0, 8, 8.0)}
    a = evaluate_aqi_readiness(data, evaluated_at=FIXED_TS)
    b = evaluate_aqi_readiness(data, evaluated_at=FIXED_TS)
    assert a == b
    assert isinstance(a, AqiReadinessResult)
    serialized = json.loads(json.dumps(a.to_dict()))
    assert serialized["status"] == "eligible_for_calculation"
    assert serialized["official_aqi_available"] is False
    assert serialized["required_averaging_periods"] == REQUIRED_AVERAGING_PERIODS
