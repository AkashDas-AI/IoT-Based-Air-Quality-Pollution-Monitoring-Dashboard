"""Unit tests for Phase 4 - Task 2 sensor reading validation and error handling.

Project Author: Akash Das
"""

from __future__ import annotations

import math

import pytest

from simulator import SimulatorConfig, TelemetryAssembler
from simulator.validation import (
    BatchValidationResult,
    validate_batch,
    validate_record,
)


def _valid_simulated_record() -> dict:
    return {
        "device_id": "sim-node-alpha",
        "source_type": "simulated",
        "timestamp": "2027-01-01T08:00:00Z",
        "pm1_0": 10.0,
        "pm2_5": 16.5,
        "pm10": 28.0,
        "mq135_signal": 135.0,
        "mq2_signal": 92.0,
        "temperature": 24.5,
        "humidity": 50.0,
    }


def test_valid_simulated_and_assembler_records() -> None:
    res = validate_record(_valid_simulated_record())
    assert res.is_valid is True
    assert res.errors == ()
    assert res.data == _valid_simulated_record()

    asm_rec = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=42)).next_record()
    assert validate_record(asm_rec).is_valid is True


def test_valid_esp32_source_telemetry() -> None:
    rec = _valid_simulated_record()
    rec["device_id"] = "esp32-node-alpha"
    rec["source_type"] = "esp32"
    res = validate_record(rec)
    assert res.is_valid is True
    assert res.data["source_type"] == "esp32"


def test_missing_required_metadata() -> None:
    rec = _valid_simulated_record()
    del rec["device_id"]
    del rec["source_type"]
    del rec["timestamp"]
    res = validate_record(rec)
    assert res.is_valid is False
    codes = {(e.field, e.code, e.category) for e in res.errors}
    assert ("device_id", "MISSING_METADATA", "metadata") in codes
    assert ("source_type", "MISSING_METADATA", "metadata") in codes
    assert ("timestamp", "MISSING_METADATA", "metadata") in codes


def test_invalid_source_type_and_unexpected_nested_readings() -> None:
    rec = _valid_simulated_record()
    rec["source_type"] = "hardware"
    rec["readings"] = {"pm25": 12.0}
    res = validate_record(rec)
    assert res.is_valid is False
    codes = {(e.field, e.code) for e in res.errors}
    assert ("source_type", "INVALID_SOURCE_TYPE") in codes
    assert ("readings", "UNEXPECTED_FIELD") in codes


@pytest.mark.parametrize(
    "bad_ts",
    [
        "2027-01-01T08:00:00",  # naive (no tz)
        "2027-01-01T13:30:00+05:30",  # non-UTC offset
        "not-a-timestamp",
        "",
    ],
)
def test_invalid_and_naive_timestamps(bad_ts: str) -> None:
    rec = _valid_simulated_record()
    rec["timestamp"] = bad_ts
    res = validate_record(rec)
    assert res.is_valid is False
    assert any(e.field == "timestamp" and e.code == "INVALID_TIMESTAMP" for e in res.errors)


@pytest.mark.parametrize("good_ts", ["2027-01-01T08:00:00Z", "2027-01-01T08:00:00+00:00"])
def test_valid_utc_timestamp_representations(good_ts: str) -> None:
    rec = _valid_simulated_record()
    rec["timestamp"] = good_ts
    res = validate_record(rec)
    assert res.is_valid is True
    assert res.data["timestamp"] == good_ts


def test_missing_measurements_preserved_as_none_not_zero() -> None:
    rec = _valid_simulated_record()
    for field in ("pm1_0", "pm2_5", "pm10", "mq135_signal", "mq2_signal", "temperature", "humidity"):
        rec[field] = None
    res = validate_record(rec)
    assert res.is_valid is True
    assert res.data["pm2_5"] is None
    assert res.data["mq135_signal"] is None
    assert res.data["temperature"] is None


def test_invalid_numeric_types_and_booleans() -> None:
    rec = _valid_simulated_record()
    rec["pm2_5"] = "16.5"
    rec["temperature"] = True
    rec["humidity"] = False
    res = validate_record(rec)
    assert res.is_valid is False
    codes = {(e.field, e.code, e.category) for e in res.errors}
    assert ("pm2_5", "INVALID_NUMERIC_TYPE", "type") in codes
    assert ("temperature", "INVALID_NUMERIC_TYPE", "type") in codes
    assert ("humidity", "INVALID_NUMERIC_TYPE", "type") in codes


@pytest.mark.parametrize("bad_val", [math.nan, math.inf, -math.inf])
def test_nan_and_infinity_rejected(bad_val: float) -> None:
    rec = _valid_simulated_record()
    rec["pm2_5"] = bad_val
    res = validate_record(rec)
    assert res.is_valid is False
    assert any(e.field == "pm2_5" and e.code == "NON_FINITE_VALUE" for e in res.errors)


def test_range_violations_pm_mq_temp_humidity() -> None:
    rec = _valid_simulated_record()
    rec["pm1_0"] = -1.0
    rec["pm10"] = 1200.0
    rec["mq135_signal"] = -5.0
    rec["mq2_signal"] = 5000.0
    rec["temperature"] = 95.0
    rec["humidity"] = 100.0
    res = validate_record(rec)
    assert res.is_valid is False
    fields = {e.field for e in res.errors}
    assert {"pm1_0", "pm10", "mq135_signal", "mq2_signal", "temperature", "humidity"} <= fields
    assert all(e.category == "range" for e in res.errors)


def test_pm_ordering_violation_and_partial_missing_pm() -> None:
    bad = _valid_simulated_record()
    bad["pm1_0"] = 40.0
    bad["pm2_5"] = 20.0
    bad["pm10"] = 15.0
    res_bad = validate_record(bad)
    assert res_bad.is_valid is False
    assert any(e.code == "PM_ORDER_VIOLATION" and e.category == "consistency" for e in res_bad.errors)

    # Partially missing PM with valid present pair passes
    partial_ok = _valid_simulated_record()
    partial_ok["pm1_0"] = None
    partial_ok["pm2_5"] = 22.0
    partial_ok["pm10"] = 35.0
    assert validate_record(partial_ok).is_valid is True

    # Partially missing PM with invalid present pair fails
    partial_bad = _valid_simulated_record()
    partial_bad["pm1_0"] = 50.0
    partial_bad["pm2_5"] = None
    partial_bad["pm10"] = 30.0
    res_pb = validate_record(partial_bad)
    assert res_pb.is_valid is False
    assert any(e.field == "pm1_0,pm10" and e.code == "PM_ORDER_VIOLATION" for e in res_pb.errors)


def test_multiple_errors_and_no_input_mutation() -> None:
    rec = _valid_simulated_record()
    rec["source_type"] = "unknown"
    rec["temperature"] = -99.0
    rec["pm2_5"] = True
    snapshot = dict(rec)

    res = validate_record(rec)
    assert res.is_valid is False
    assert len(res.errors) >= 3
    assert rec == snapshot  # original input untouched


def test_batch_validation_preserves_valid_records() -> None:
    valid_a = _valid_simulated_record()
    bad = _valid_simulated_record()
    bad["pm2_5"] = -10.0
    valid_b = _valid_simulated_record()
    valid_b["device_id"] = "esp32-node-alpha"
    valid_b["source_type"] = "esp32"

    batch = validate_batch([valid_a, bad, valid_b])
    assert isinstance(batch, BatchValidationResult)
    assert len(batch.valid_records) == 2
    assert len(batch.invalid_records) == 1
    assert batch.invalid_records[0][0] == 1
    assert batch.invalid_records[0][1].is_valid is False
