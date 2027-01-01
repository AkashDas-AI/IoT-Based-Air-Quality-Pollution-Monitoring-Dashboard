"""Unit tests for Phase 5 - Task 2 project-defined pollution classification engine.

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import math
import re

import pytest

from backend.app.core.thresholds import PM10_THRESHOLDS, PM2_5_THRESHOLDS
from backend.app.services.pollution_classifier import (
    ClassificationResult,
    classify_pollution,
)
from simulator import SimulatorConfig, TelemetryAssembler

FIXED_TS = datetime(2027, 1, 1, 8, 0, 0, tzinfo=timezone.utc)
UTC_ISO_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


@pytest.mark.parametrize(
    "pm2_5,expected_category,expected_rank",
    [
        (0.0, "Good", 1),
        (30.0, "Good", 1),
        (30.1, "Moderate", 2),
        (90.0, "Moderate", 2),
        (90.1, "Poor", 3),
        (120.0, "Poor", 3),
        (120.1, "Very Poor", 4),
        (250.0, "Very Poor", 4),
        (250.1, "Hazardous", 5),
        (1000.0, "Hazardous", 5),
    ],
)
def test_pm2_5_exact_boundaries(pm2_5: float, expected_category: str, expected_rank: int) -> None:
    res = classify_pollution(pm2_5=pm2_5, pm10=None, evaluated_at=FIXED_TS)
    assert res.status == "classified"
    assert res.category == expected_category
    assert res.severity_rank == expected_rank
    assert res.basis == "pm2_5_only"
    assert res.unit == "µg/m³"
    assert res.official_aqi_status == "unavailable"


@pytest.mark.parametrize(
    "pm10,expected_category,expected_rank",
    [
        (0.0, "Good", 1),
        (50.0, "Good", 1),
        (50.1, "Moderate", 2),
        (150.0, "Moderate", 2),
        (150.1, "Poor", 3),
        (250.0, "Poor", 3),
        (250.1, "Very Poor", 4),
        (430.0, "Very Poor", 4),
        (430.1, "Hazardous", 5),
        (1000.0, "Hazardous", 5),
    ],
)
def test_pm10_exact_boundaries(pm10: float, expected_category: str, expected_rank: int) -> None:
    res = classify_pollution(pm2_5=None, pm10=pm10, evaluated_at=FIXED_TS)
    assert res.status == "classified"
    assert res.category == expected_category
    assert res.severity_rank == expected_rank
    assert res.basis == "pm10_only"
    assert res.unit == "µg/m³"
    assert res.official_aqi_status == "unavailable"


def test_combined_same_and_worst_of_two_selection() -> None:
    same = classify_pollution(pm2_5=20.0, pm10=40.0, evaluated_at=FIXED_TS)
    assert same.category == "Good"
    assert same.basis == "worst_of_pm2_5_and_pm10"

    pm25_worse = classify_pollution(pm2_5=150.0, pm10=40.0, evaluated_at=FIXED_TS)
    assert pm25_worse.category == "Very Poor"
    assert pm25_worse.severity_rank == 4
    assert pm25_worse.basis == "worst_of_pm2_5_and_pm10"

    pm10_worse = classify_pollution(pm2_5=15.0, pm10=450.0, evaluated_at=FIXED_TS)
    assert pm10_worse.category == "Hazardous"
    assert pm10_worse.severity_rank == 5
    assert pm10_worse.basis == "worst_of_pm2_5_and_pm10"


def test_both_missing_returns_insufficient_data() -> None:
    res = classify_pollution(pm2_5=None, pm10=None, evaluated_at=FIXED_TS)
    assert res.status == "insufficient_data"
    assert res.category is None
    assert res.severity_rank is None
    assert res.basis == "no_valid_pm_data"
    assert res.official_aqi_status == "unavailable"


@pytest.mark.parametrize(
    "bad_val",
    [-0.1, -50.0, 1000.1, 5000.0, True, False, "25.0", [10], math.nan, math.inf, -math.inf],
)
def test_invalid_inputs_never_ignored_or_coerced(bad_val: object) -> None:
    res_25 = classify_pollution(pm2_5=bad_val, pm10=20.0, evaluated_at=FIXED_TS)
    assert res_25.status == "invalid_input"
    assert res_25.category is None
    assert res_25.severity_rank is None
    assert res_25.basis == "invalid_input"

    res_10 = classify_pollution(pm2_5=20.0, pm10=bad_val, evaluated_at=FIXED_TS)
    assert res_10.status == "invalid_input"
    assert res_10.category is None
    assert res_10.severity_rank is None


def test_timestamp_generation_serialization_and_naive_rejection() -> None:
    auto = classify_pollution(pm2_5=10.0, pm10=20.0)
    assert UTC_ISO_PATTERN.match(auto.evaluated_at)

    from_str = classify_pollution(pm2_5=10.0, pm10=20.0, evaluated_at="2027-01-01T08:00:00+00:00")
    assert from_str.status == "classified"
    assert from_str.evaluated_at == "2027-01-01T08:00:00Z"

    naive_dt = classify_pollution(pm2_5=10.0, pm10=20.0, evaluated_at=datetime(2027, 1, 1, 8, 0, 0))
    assert naive_dt.status == "invalid_input"

    non_utc_dt = classify_pollution(
        pm2_5=10.0,
        pm10=20.0,
        evaluated_at=datetime(2027, 1, 1, 13, 30, 0, tzinfo=timezone(timedelta(hours=5, minutes=30))),
    )
    assert non_utc_dt.status == "invalid_input"

    naive_str = classify_pollution(pm2_5=10.0, pm10=20.0, evaluated_at="2027-01-01T08:00:00")
    assert naive_str.status == "invalid_input"


def test_deterministic_json_serialization_and_contract_preserved() -> None:
    a = classify_pollution(pm2_5=75.0, pm10=120.0, evaluated_at=FIXED_TS)
    b = classify_pollution(pm2_5=75.0, pm10=120.0, evaluated_at=FIXED_TS)
    assert a == b
    assert isinstance(a, ClassificationResult)

    serialized = json.loads(json.dumps(a.to_dict()))
    assert serialized["status"] == "classified"
    assert serialized["classification_type"] == "project_defined_educational"
    assert serialized["official_aqi_status"] == "unavailable"
    assert serialized["evaluated_at"] == "2027-01-01T08:00:00Z"

    # Existing telemetry contract remains untouched
    sample = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=42)).next_record().to_dict()
    assert len(sample) == 10
    assert len(PM2_5_THRESHOLDS) == 5
    assert len(PM10_THRESHOLDS) == 5
