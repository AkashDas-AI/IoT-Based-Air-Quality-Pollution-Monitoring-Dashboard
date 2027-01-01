"""Integration tests for Phase 5 - Task 4 classification & readiness API integration.

Uses FastAPI TestClient in-process (no live network server, no sleeps).
Project Author: Akash Das
"""

from __future__ import annotations

import json
import re
from typing import Any

from fastapi.testclient import TestClient
import pytest

from backend.app.main import create_app
from simulator import SimulatorConfig, TelemetryAssembler

UTC_ISO_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _sample_record(
    scenario: str = "normal",
    seed: int = 42,
    **overrides: Any,
) -> dict[str, Any]:
    rec = TelemetryAssembler(SimulatorConfig(scenario=scenario, seed=seed)).next_record().to_dict()
    rec.update(overrides)
    return rec


@pytest.mark.parametrize(
    "scenario,expected_category",
    [
        ("normal", "Good"),
        ("moderate", "Moderate"),
        ("hazardous", "Hazardous"),
    ],
)
def test_scenarios_return_expected_project_classification(
    scenario: str, expected_category: str
) -> None:
    payload = _sample_record(scenario=scenario, seed=42)
    with TestClient(create_app()) as client:
        resp = client.post("/api/v1/readings", json=payload)

    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "accepted"
    assert body["persisted"] is False
    assert body["storage_status"] == "not_persisted_in_memory_only"

    cls = body["pollution_classification"]
    assert cls["status"] == "classified"
    assert cls["classification_type"] == "project_defined_educational"
    assert cls["official_aqi_status"] == "unavailable"
    assert cls["category"] == expected_category
    assert cls["unit"] == "µg/m³"
    assert UTC_ISO_PATTERN.match(cls["evaluated_at"])

    readiness = body["official_aqi_readiness"]
    assert readiness["official_aqi_available"] is False
    assert readiness["status"] == "insufficient_pollutants"
    assert "mq135_signal" not in readiness["qualifying_pollutants"]
    assert "mq2_signal" not in readiness["qualifying_pollutants"]
    assert UTC_ISO_PATTERN.match(readiness["evaluated_at"])


def test_smoke_event_and_temp_humidity_independence() -> None:
    smoke = _sample_record(
        scenario="smoke_event",
        pm1_0=10.0,
        pm2_5=15.0,
        pm10=25.0,
        mq135_signal=900.0,
        mq2_signal=950.0,
    )
    cool = _sample_record(scenario="temp_humidity_variation", pm1_0=10.0, pm2_5=15.0, pm10=25.0, temperature=18.0, humidity=35.0)
    hot = _sample_record(scenario="temp_humidity_variation", pm1_0=10.0, pm2_5=15.0, pm10=25.0, temperature=38.0, humidity=78.0)

    with TestClient(create_app()) as client:
        r_smoke = client.post("/api/v1/readings", json=smoke).json()
        r_cool = client.post("/api/v1/readings", json=cool).json()
        r_hot = client.post("/api/v1/readings", json=hot).json()

    # High MQ signals do NOT escalate particulate classification or official AQI
    assert r_smoke["pollution_classification"]["category"] == "Good"
    assert r_smoke["official_aqi_readiness"]["official_aqi_available"] is False
    assert r_cool["pollution_classification"]["category"] == r_hot["pollution_classification"]["category"] == "Good"


def test_missing_pm_combinations_and_worst_category() -> None:
    both_missing = _sample_record(pm1_0=None, pm2_5=None, pm10=None)
    only_25 = _sample_record(pm1_0=None, pm2_5=95.0, pm10=None)
    only_10 = _sample_record(pm1_0=None, pm2_5=None, pm10=450.0)
    mixed = _sample_record(pm1_0=10.0, pm2_5=15.0, pm10=260.0)

    with TestClient(create_app()) as client:
        b_both = client.post("/api/v1/readings", json=both_missing).json()
        b_25 = client.post("/api/v1/readings", json=only_25).json()
        b_10 = client.post("/api/v1/readings", json=only_10).json()
        b_mix = client.post("/api/v1/readings", json=mixed).json()

    assert b_both["pollution_classification"]["status"] == "insufficient_data"
    assert b_both["pollution_classification"]["category"] is None
    assert b_both["pollution_classification"]["basis"] == "no_valid_pm_data"
    assert b_both["official_aqi_readiness"]["status"] == "unavailable"

    assert b_25["pollution_classification"]["category"] == "Poor"
    assert b_25["pollution_classification"]["basis"] == "pm2_5_only"
    assert b_25["data"]["pm10"] is None

    assert b_10["pollution_classification"]["category"] == "Hazardous"
    assert b_10["pollution_classification"]["basis"] == "pm10_only"
    assert b_10["data"]["pm2_5"] is None

    assert b_mix["pollution_classification"]["category"] == "Very Poor"
    assert b_mix["pollution_classification"]["basis"] == "worst_of_pm2_5_and_pm10"


def test_invalid_telemetry_returns_422_without_classification() -> None:
    bad = _sample_record(pm2_5=-10.0)
    with TestClient(create_app()) as client:
        resp = client.post("/api/v1/readings", json=bad)
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "rejected"
    assert "pollution_classification" not in body
    assert "official_aqi_readiness" not in body


def test_health_and_json_null_utc_serialization() -> None:
    with TestClient(create_app()) as client:
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["persistence_implemented"] is False

        resp = client.post("/api/v1/readings", json=_sample_record(pm1_0=None))
    assert resp.status_code == 202
    roundtrip = json.loads(resp.text)
    assert roundtrip["data"]["pm1_0"] is None
    assert UTC_ISO_PATTERN.match(roundtrip["received_at"])
    assert UTC_ISO_PATTERN.match(roundtrip["pollution_classification"]["evaluated_at"])
