"""End-to-end Phase 4 - Task 5 scenario, failure, and scheduling validation tests.

Reuses FastAPI TestClient and HTTPX MockTransport for deterministic in-process
testing (no live network server required).

Project Author: Akash Das
"""

from __future__ import annotations

import threading
import time
from typing import Any

from fastapi.testclient import TestClient
import httpx
import pytest

from backend.app.main import create_app
from simulator import SimulatorConfig, TelemetryAssembler, list_scenarios
from simulator.runner import ScheduledApiRunner
from simulator.scheduler import (
    DEFAULT_SAMPLING_INTERVAL_SECONDS,
    MIN_DHT22_INTERVAL_SECONDS,
    SamplingScheduler,
    SchedulerConfig,
)
from simulator.transport import HttpTelemetryTransport, TransportConfig
from simulator.validation import validate_batch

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


def _run_scenario_e2e(
    scenario: str,
    count: int = 8,
    seed: int = 42,
    missing_rate: float = 0.0,
) -> tuple[Any, Any, list[dict[str, Any]]]:
    accepted_bodies: list[dict[str, Any]] = []
    with TestClient(create_app(database_path=":memory:")) as client:
        transport = HttpTelemetryTransport(
            config=TransportConfig(
                endpoint_url="http://testserver/api/v1/readings",
                max_retries=1,
                retry_backoff_seconds=0.0,
            ),
            client=client,
        )
        assembler = TelemetryAssembler(
            SimulatorConfig(
                device_id=f"sim-{scenario}",
                scenario=scenario,
                seed=seed,
                missing_probability=missing_rate,
            )
        )
        runner = ScheduledApiRunner(
            assembler=assembler,
            scheduler_config=SchedulerConfig(
                interval_seconds=0.005,
                enforce_dht22_min_interval=False,
            ),
            transport=transport,
            on_delivery=lambda r: accepted_bodies.append(r.response_data) if r.ok and r.response_data else None,
        )
        sched_stats, deliv_stats = runner.run_sync(max_samples=count)
    return sched_stats, deliv_stats, accepted_bodies


def test_all_five_scenarios_end_to_end_ingestion() -> None:
    means_pm2_5: dict[str, float] = {}
    smoke_bodies: list[dict[str, Any]] = []
    var_bodies: list[dict[str, Any]] = []

    for scenario in list_scenarios():
        sched_stats, deliv_stats, bodies = _run_scenario_e2e(scenario, count=10, seed=17)
        assert sched_stats.records_emitted == 10
        assert deliv_stats.delivered == 10
        assert deliv_stats.failed_http_4xx == 0
        assert deliv_stats.failed_http_5xx == 0
        assert deliv_stats.failed_network == 0

        for body in bodies:
            assert body["status"] == "accepted"
            assert body["persisted"] is True
            assert body["storage_status"] == "persisted_sqlite"
            data = body["data"]
            assert set(data.keys()) == EXPECTED_KEYS
            assert data["source_type"] == "simulated"
            assert data["timestamp"].endswith("Z")
            assert 0.0 <= data["pm1_0"] <= data["pm2_5"] <= data["pm10"] <= 1000.0
            assert 0.0 <= data["mq135_signal"] <= 4095.0
            assert 0.0 <= data["mq2_signal"] <= 4095.0
            assert -40.0 <= data["temperature"] <= 80.0
            assert 0.0 <= data["humidity"] <= 99.9

        means_pm2_5[scenario] = sum(b["data"]["pm2_5"] for b in bodies) / len(bodies)
        if scenario == "smoke_event":
            smoke_bodies = bodies
        if scenario == "temp_humidity_variation":
            var_bodies = bodies

    # Relative scenario progression
    assert means_pm2_5["normal"] < means_pm2_5["moderate"] < means_pm2_5["hazardous"]
    # Smoke spike rises sharply from baseline step 0 to step 3
    assert smoke_bodies[3]["data"]["mq2_signal"] > smoke_bodies[0]["data"]["mq2_signal"] + 250.0
    assert smoke_bodies[3]["data"]["mq135_signal"] > smoke_bodies[0]["data"]["mq135_signal"] + 200.0
    # Temp/humidity variation covers meaningful range
    temps = [b["data"]["temperature"] for b in var_bodies]
    hums = [b["data"]["humidity"] for b in var_bodies]
    assert max(temps) - min(temps) >= 10.0
    assert max(hums) - min(hums) >= 20.0


@pytest.mark.parametrize(
    "missing_fields",
    [
        ("pm2_5",),
        ("pm1_0", "pm2_5", "pm10"),
        ("mq135_signal",),
        ("mq2_signal",),
        ("temperature",),
        ("humidity",),
        ("pm1_0", "pm2_5", "pm10", "mq135_signal", "mq2_signal", "temperature", "humidity"),
    ],
)
def test_missing_measurements_accepted_as_null_end_to_end(missing_fields: tuple[str, ...]) -> None:
    payload = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=1)).next_record().to_dict()
    for field in missing_fields:
        payload[field] = None

    with TestClient(create_app(database_path=":memory:")) as client:
        resp = client.post("/api/v1/readings", json=payload)

    assert resp.status_code == 202
    body = resp.json()
    assert body["persisted"] is True
    for field in missing_fields:
        assert body["data"][field] is None


def test_mixed_batch_preserves_valid_records_during_api_ingestion() -> None:
    valid_a = TelemetryAssembler(SimulatorConfig(scenario="normal", seed=10)).next_record().to_dict()
    valid_b = TelemetryAssembler(SimulatorConfig(scenario="moderate", seed=11)).next_record().to_dict()
    invalid_neg = {**valid_a, "pm2_5": -3.0}
    invalid_ts = {**valid_a, "timestamp": "2027-01-01T13:30:00+05:30"}
    invalid_src = {**valid_a, "source_type": "hardware"}

    batch = validate_batch([valid_a, invalid_neg, valid_b, invalid_ts, invalid_src])
    assert len(batch.valid_records) == 2
    assert len(batch.invalid_records) == 3

    with TestClient(create_app(database_path=":memory:")) as client:
        for rec in batch.valid_records:
            assert client.post("/api/v1/readings", json=rec).status_code == 202
        for _, bad in batch.invalid_records:
            # Confirm invalid raw records would be rejected by API
            assert bad.is_valid is False
        assert client.post("/api/v1/readings", json=invalid_neg).status_code == 422
        assert client.post("/api/v1/readings", json=invalid_ts).status_code == 422
        assert client.post("/api/v1/readings", json=invalid_src).status_code == 422


def test_failure_modes_and_runner_delivery_stats() -> None:
    # 1. HTTP 400 and 422 are never retried
    for status_code in (400, 422):
        calls = [0]

        def handler_4xx(_req: httpx.Request, code: int = status_code) -> httpx.Response:
            calls[0] += 1
            return httpx.Response(code, json={"status": "rejected", "errors": []})

        runner = ScheduledApiRunner(
            assembler=TelemetryAssembler(SimulatorConfig(seed=1)),
            scheduler_config=SchedulerConfig(interval_seconds=0.005, enforce_dht22_min_interval=False),
            transport=HttpTelemetryTransport(
                TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=2, retry_backoff_seconds=0.0),
                transport=httpx.MockTransport(handler_4xx),
            ),
        )
        sched_stats, deliv_stats = runner.run_sync(max_samples=1)
        assert sched_stats.records_emitted == 1
        assert deliv_stats.attempted == 1
        assert deliv_stats.delivered == 0
        assert deliv_stats.failed_http_4xx == 1
        assert calls[0] == 1

    # 2. HTTP 5xx exhausts bounded retries (1 + 2 = 3 attempts)
    calls_5xx = [0]

    def handler_5xx(_req: httpx.Request) -> httpx.Response:
        calls_5xx[0] += 1
        return httpx.Response(503, json={"detail": "unavailable"})

    runner_5xx = ScheduledApiRunner(
        assembler=TelemetryAssembler(SimulatorConfig(seed=2)),
        scheduler_config=SchedulerConfig(interval_seconds=0.005, enforce_dht22_min_interval=False),
        transport=HttpTelemetryTransport(
            TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=2, retry_backoff_seconds=0.0),
            transport=httpx.MockTransport(handler_5xx),
        ),
    )
    _, d_5xx = runner_5xx.run_sync(max_samples=1)
    assert calls_5xx[0] == 3
    assert d_5xx.delivered == 0
    assert d_5xx.failed_http_5xx == 1

    # 3. Connection error & timeout counted in failed_network
    def handler_conn(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=req)

    runner_conn = ScheduledApiRunner(
        assembler=TelemetryAssembler(SimulatorConfig(seed=3)),
        scheduler_config=SchedulerConfig(interval_seconds=0.005, enforce_dht22_min_interval=False),
        transport=HttpTelemetryTransport(
            TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=1, retry_backoff_seconds=0.0),
            transport=httpx.MockTransport(handler_conn),
        ),
    )
    _, d_conn = runner_conn.run_sync(max_samples=1)
    assert d_conn.delivered == 0
    assert d_conn.failed_network == 1

    # 4. Invalid non-JSON 2xx response counted in failed_invalid_response
    runner_inv = ScheduledApiRunner(
        assembler=TelemetryAssembler(SimulatorConfig(seed=4)),
        scheduler_config=SchedulerConfig(interval_seconds=0.005, enforce_dht22_min_interval=False),
        transport=HttpTelemetryTransport(
            TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=0),
            transport=httpx.MockTransport(lambda _r: httpx.Response(202, content=b"<html>oops</html>")),
        ),
    )
    _, d_inv = runner_inv.run_sync(max_samples=1)
    assert d_inv.delivered == 0
    assert d_inv.failed_invalid_response == 1


def test_no_overlapping_http_requests_and_scheduler_defaults() -> None:
    assert DEFAULT_SAMPLING_INTERVAL_SECONDS == 5.0
    assert MIN_DHT22_INTERVAL_SECONDS == 2.0

    in_flight = [0]
    max_in_flight = [0]
    lock = threading.Lock()

    def slow_handler(_req: httpx.Request) -> httpx.Response:
        with lock:
            in_flight[0] += 1
            max_in_flight[0] = max(max_in_flight[0], in_flight[0])
        time.sleep(0.015)
        with lock:
            in_flight[0] -= 1
        return httpx.Response(202, json={"status": "accepted", "persisted": False})

    runner = ScheduledApiRunner(
        assembler=TelemetryAssembler(SimulatorConfig(seed=5)),
        scheduler_config=SchedulerConfig(interval_seconds=0.005, enforce_dht22_min_interval=False),
        transport=HttpTelemetryTransport(
            TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=0),
            transport=httpx.MockTransport(slow_handler),
        ),
    )
    sched_stats, deliv_stats = runner.run_sync(max_samples=3)
    assert deliv_stats.delivered == 3
    assert max_in_flight[0] == 1  # strictly serialized — zero overlap
    assert sched_stats.missed_cycles >= 1  # overrun resynchronization triggered
