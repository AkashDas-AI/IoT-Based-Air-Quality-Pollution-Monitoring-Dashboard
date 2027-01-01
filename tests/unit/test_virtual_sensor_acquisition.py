"""Unit tests for Phase 4 - Task 1 virtual sensor data acquisition.

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import re

import pytest

from simulator import (
    SimulatorConfig,
    TelemetryAssembler,
    get_scenario,
    list_scenarios,
)
from simulator.cli import main as cli_main

EXPECTED_KEYS = {
    "device_id",
    "source_type",
    "timestamp",
    "pm1_0",
    "pm2_5",
    "pm10",
    "mq135_signal",
    "mq2_signal",
    "temperature",
    "humidity",
}

UTC_ISO_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
FIXED_START = datetime(2027, 1, 1, 8, 0, 0, tzinfo=timezone.utc)


def test_record_contract_structure_and_metadata() -> None:
    assembler = TelemetryAssembler(SimulatorConfig(device_id="sim-test-01", scenario="normal", seed=42))
    payload = assembler.next_record(timestamp=FIXED_START).to_dict()

    assert set(payload.keys()) == EXPECTED_KEYS
    assert "readings" not in payload
    assert payload["device_id"] == "sim-test-01"
    assert payload["source_type"] == "simulated"
    assert UTC_ISO_PATTERN.match(payload["timestamp"])
    assert payload["timestamp"] == "2027-01-01T08:00:00Z"


def test_numeric_bounds_and_pm_ordering_all_scenarios() -> None:
    for scenario_name in list_scenarios():
        assembler = TelemetryAssembler(SimulatorConfig(scenario=scenario_name, seed=123))
        records = assembler.generate_batch(count=15, start_time=FIXED_START)
        for rec in records:
            assert 0.0 <= rec.pm1_0 <= rec.pm2_5 <= rec.pm10 <= 1000.0
            assert 0.0 <= rec.mq135_signal <= 4095.0
            assert 0.0 <= rec.mq2_signal <= 4095.0
            assert -40.0 <= rec.temperature <= 80.0
            assert 0.0 <= rec.humidity <= 99.9


def test_scenario_expected_behavior() -> None:
    normal = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=7)).generate_batch(6, FIXED_START)
    moderate = TelemetryAssembler(SimulatorConfig(scenario="moderate", seed=7)).generate_batch(6, FIXED_START)
    hazardous = TelemetryAssembler(SimulatorConfig(scenario="hazardous", seed=7)).generate_batch(6, FIXED_START)
    smoke = TelemetryAssembler(SimulatorConfig(scenario="smoke_event", seed=7)).generate_batch(6, FIXED_START)
    variation = TelemetryAssembler(
        SimulatorConfig(scenario="temp_humidity_variation", seed=7)
    ).generate_batch(12, FIXED_START)

    avg_pm = lambda rows: sum(r.pm2_5 for r in rows) / len(rows)
    assert avg_pm(normal) < avg_pm(moderate) < avg_pm(hazardous)

    # Smoke event spikes significantly from step 0 baseline to steps 2..5
    assert smoke[3].mq2_signal > smoke[0].mq2_signal + 250.0
    assert smoke[3].mq135_signal > smoke[0].mq135_signal + 200.0
    assert smoke[3].pm2_5 > smoke[0].pm2_5 + 80.0

    # Temp/humidity variation covers meaningful swing
    temps = [r.temperature for r in variation]
    hums = [r.humidity for r in variation]
    assert max(temps) - min(temps) >= 10.0
    assert max(hums) - min(hums) >= 20.0


def test_deterministic_seed_output() -> None:
    cfg = SimulatorConfig(device_id="sim-det", scenario="smoke_event", seed=99)
    batch_a = [r.to_dict() for r in TelemetryAssembler(cfg).generate_batch(5, FIXED_START)]
    batch_b = [r.to_dict() for r in TelemetryAssembler(cfg).generate_batch(5, FIXED_START)]
    assert batch_a == batch_b


def test_missing_readings_are_none_not_zero() -> None:
    cfg = SimulatorConfig(scenario="normal", seed=1, missing_probability=1.0)
    payload = TelemetryAssembler(cfg).next_record(timestamp=FIXED_START).to_dict()

    for field in ("pm1_0", "pm2_5", "pm10", "mq135_signal", "mq2_signal", "temperature", "humidity"):
        assert payload[field] is None

    serialized = json.loads(json.dumps(payload))
    assert serialized["pm2_5"] is None
    assert serialized["mq135_signal"] is None
    assert serialized["temperature"] is None


def test_invalid_scenario_and_config_errors() -> None:
    with pytest.raises(ValueError, match="Unknown scenario"):
        get_scenario("nonexistent_scenario")
    with pytest.raises(ValueError, match="Unknown scenario"):
        TelemetryAssembler(SimulatorConfig(scenario="invalid"))
    with pytest.raises(ValueError):
        SimulatorConfig(device_id="   ")
    with pytest.raises(ValueError):
        SimulatorConfig(missing_probability=1.5)
    with pytest.raises(ValueError):
        SimulatorConfig(seed=True)  # type: ignore[arg-type]


def test_cli_json_output_and_error_exit(capsys: pytest.CaptureFixture[str]) -> None:
    exit_ok = cli_main(["--scenario", "normal", "--count", "2", "--seed", "42"])
    out_ok = capsys.readouterr().out.strip().splitlines()
    assert exit_ok == 0
    assert len(out_ok) == 2
    parsed = json.loads(out_ok[0])
    assert set(parsed.keys()) == EXPECTED_KEYS
    assert parsed["source_type"] == "simulated"

    exit_bad = cli_main(["--scenario", "bogus"])
    err_bad = capsys.readouterr().err
    assert exit_bad == 2
    assert "Unknown scenario" in err_bad
