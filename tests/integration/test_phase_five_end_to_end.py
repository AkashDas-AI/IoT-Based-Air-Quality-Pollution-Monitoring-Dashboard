"""Comprehensive Phase 5 - Task 5 end-to-end classification & readiness tests.

Exercises:
    Virtual Sensors -> TelemetryAssembler -> Validation -> SamplingScheduler
    -> HttpTelemetryTransport (HTTPX) -> FastAPI POST /api/v1/readings
    -> Pollution Classification -> Official AQI Readiness

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from typing import Any

from fastapi.testclient import TestClient
import pytest

from backend.app.core.thresholds import PM10_THRESHOLDS, PM2_5_THRESHOLDS
from backend.app.main import create_app
from backend.app.services.pollution_classifier import classify_pollution
from simulator import SimulatorConfig, TelemetryAssembler, list_scenarios
from simulator.runner import ScheduledApiRunner
from simulator.scheduler import SchedulerConfig
from simulator.transport import HttpTelemetryTransport, TransportConfig

FORBIDDEN_AQI_KEYS = {"official_aqi", "aqi_value", "cpcb_aqi", "numeric_aqi"}


def _stream_scenario(scenario: str, count: int = 5, seed: int = 42) -> tuple[Any, Any, list[dict[str, Any]]]:
    responses: list[dict[str, Any]] = []
    with TestClient(create_app(database_path=":memory:")) as client:
        transport = HttpTelemetryTransport(
            config=TransportConfig(
                endpoint_url="http://testserver/api/v1/readings",
                max_retries=1,
                retry_backoff_seconds=0.0,
            ),
            client=client,
        )
        runner = ScheduledApiRunner(
            assembler=TelemetryAssembler(
                SimulatorConfig(device_id=f"sim-p5-{scenario}", scenario=scenario, seed=seed)
            ),
            scheduler_config=SchedulerConfig(interval_seconds=0.005, enforce_dht22_min_interval=False),
            transport=transport,
            on_delivery=lambda r: responses.append(r.response_data) if r.ok and r.response_data else None,
        )
        sched_stats, deliv_stats = runner.run_sync(max_samples=count)
    return sched_stats, deliv_stats, responses


def test_all_scenarios_full_pipeline_classification_and_readiness() -> None:
    expected_by_scenario = {
        "normal": "Good",
        "moderate": "Moderate",
        "hazardous": "Hazardous",
        "temp_humidity_variation": "Good",
    }
    for scenario in list_scenarios():
        sched_stats, deliv_stats, bodies = _stream_scenario(scenario, count=6, seed=42)
        assert sched_stats.records_emitted == 6
        assert deliv_stats.attempted == 6
        assert deliv_stats.delivered == 6
        assert deliv_stats.failed_http_4xx == 0
        assert deliv_stats.failed_http_5xx == 0
        assert deliv_stats.failed_network == 0

        for body in bodies:
            # Top-level contract & persistence honesty
            assert body["status"] == "accepted"
            assert body["persisted"] is True
            assert body["storage_status"] == "persisted_sqlite"
            assert FORBIDDEN_AQI_KEYS.isdisjoint(body.keys())
            assert FORBIDDEN_AQI_KEYS.isdisjoint(body["pollution_classification"].keys())
            assert FORBIDDEN_AQI_KEYS.isdisjoint(body["official_aqi_readiness"].keys())

            # Classification & readiness separation
            cls = body["pollution_classification"]
            rd = body["official_aqi_readiness"]
            assert cls["status"] == "classified"
            assert cls["classification_type"] == "project_defined_educational"
            assert cls["official_aqi_status"] == "unavailable"
            assert cls["unit"] == "µg/m³"

            assert rd["official_aqi_available"] is False
            assert rd["status"] == "insufficient_pollutants"
            assert rd["qualifying_pollutants"] == []
            assert "mq135_signal" not in rd["insufficient_pollutants"]
            assert "mq2_signal" not in rd["insufficient_pollutants"]

            if scenario in expected_by_scenario:
                assert cls["category"] == expected_by_scenario[scenario]


def test_thresholds_and_results_are_immutable() -> None:
    with pytest.raises(FrozenInstanceError):
        PM2_5_THRESHOLDS[0].upper = 99.0  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        PM10_THRESHOLDS[0].category = "Mutated"  # type: ignore[misc]

    res = classify_pollution(pm2_5=15.0, pm10=25.0)
    with pytest.raises(FrozenInstanceError):
        res.category = "Hazardous"  # type: ignore[misc]


@pytest.mark.parametrize(
    "pm2_5,pm10,expected_cat",
    [
        (125.0, 40.0, "Very Poor"),  # PM2.5 worse
        (15.0, 440.0, "Hazardous"),  # PM10 worse
        (95.0, 160.0, "Poor"),       # equal severity
    ],
)
def test_api_worst_category_selection_regression(
    pm2_5: float, pm10: float, expected_cat: str
) -> None:
    payload = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=1)).next_record().to_dict()
    payload["pm1_0"] = min(pm2_5, pm10) * 0.5
    payload["pm2_5"] = pm2_5
    payload["pm10"] = pm10
    if pm2_5 > pm10:
        # Respect validation PM ordering when testing PM2.5-driven case
        payload["pm10"] = pm2_5

    with TestClient(create_app(database_path=":memory:")) as client:
        resp = client.post("/api/v1/readings", json=payload)

    assert resp.status_code == 202
    assert resp.json()["pollution_classification"]["category"] == expected_cat
    assert resp.json()["pollution_classification"]["basis"] == "worst_of_pm2_5_and_pm10"


@pytest.mark.parametrize(
    "override",
    [
        {"pm2_5": -1.0},
        {"pm10": 1500.0},
        {"pm2_5": True},
        {"pm10": "20.0"},
        {"source_type": "hardware"},
        {"timestamp": "2027-01-01T08:00:00"},
        {"pm1_0": 50.0, "pm2_5": 10.0},
        {"readings": {"pm25": 10.0}},
    ],
)
def test_invalid_telemetry_never_produces_classification_via_api(override: dict[str, Any]) -> None:
    payload = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=3)).next_record().to_dict()
    payload.update(override)
    with TestClient(create_app(database_path=":memory:")) as client:
        resp = client.post("/api/v1/readings", json=payload)
    assert resp.status_code == 422
    body = resp.json()
    assert body["status"] == "rejected"
    assert "pollution_classification" not in body
    assert "official_aqi_readiness" not in body
