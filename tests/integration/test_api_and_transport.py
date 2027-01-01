"""Integration tests for Phase 4 - Task 4 backend API, HTTPX transport, and E2E flow.

Uses FastAPI/Starlette in-process ASGI transport via HTTPX (no live server required).
Project Author: Akash Das
"""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest

from backend.app.main import create_app
from simulator import SimulatorConfig, TelemetryAssembler
from simulator.runner import ScheduledApiRunner
from simulator.scheduler import SchedulerConfig
from simulator.transport import HttpTelemetryTransport, TransportConfig


def _valid_payload(source_type: str = "simulated") -> dict[str, Any]:
    return {
        "device_id": "esp32-node-alpha" if source_type == "esp32" else "sim-node-alpha",
        "source_type": source_type,
        "timestamp": "2027-01-01T08:00:00Z",
        "pm1_0": 10.0,
        "pm2_5": 15.5,
        "pm10": 24.0,
        "mq135_signal": 130.0,
        "mq2_signal": 95.0,
        "temperature": 25.0,
        "humidity": 50.0,
    }


def _make_asgi_client() -> httpx.Client:
    """Create synchronous FastAPI TestClient (in-process ASGI, no live server)."""
    from fastapi.testclient import TestClient

    return TestClient(create_app(database_path=":memory:"))


# --- Backend API tests ---


def test_health_endpoint_honest_persistence_status() -> None:
    with _make_asgi_client() as client:
        resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["persistence_implemented"] is True
    assert body["database_status"] == "sqlite_telemetry_operational_alerts_in_memory"


@pytest.mark.parametrize("source_type", ["simulated", "esp32"])
def test_ingest_valid_telemetry_both_sources(source_type: str) -> None:
    with _make_asgi_client() as client:
        resp = client.post("/api/v1/readings", json=_valid_payload(source_type))
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "accepted"
    assert body["persisted"] is True
    assert body["storage_status"] == "persisted_sqlite"
    assert body["data"]["source_type"] == source_type


def test_ingest_preserves_null_missing_readings() -> None:
    payload = _valid_payload()
    payload["pm1_0"] = None
    payload["pm2_5"] = None
    payload["mq135_signal"] = None
    with _make_asgi_client() as client:
        resp = client.post("/api/v1/readings", json=payload)
    assert resp.status_code == 202
    data = resp.json()["data"]
    assert data["pm1_0"] is None
    assert data["pm2_5"] is None
    assert data["mq135_signal"] is None


def test_ingest_rejects_missing_metadata_and_unexpected_fields() -> None:
    payload = _valid_payload()
    del payload["device_id"]
    payload["timestamp"] = "2027-01-01T08:00:00"  # naive
    payload["readings"] = {"pm25": 12.0}
    with _make_asgi_client() as client:
        resp = client.post("/api/v1/readings", json=payload)
    assert resp.status_code == 422
    codes = {e["code"] for e in resp.json()["errors"]}
    assert "MISSING_METADATA" in codes
    assert "INVALID_TIMESTAMP" in codes
    assert "UNEXPECTED_FIELD" in codes


def test_ingest_rejects_invalid_types_and_pm_order() -> None:
    payload = _valid_payload()
    payload["temperature"] = True
    payload["pm1_0"] = 50.0
    payload["pm2_5"] = 20.0
    with _make_asgi_client() as client:
        resp = client.post("/api/v1/readings", json=payload)
    assert resp.status_code == 422
    codes = {e["code"] for e in resp.json()["errors"]}
    assert "INVALID_NUMERIC_TYPE" in codes
    assert "PM_ORDER_VIOLATION" in codes


@pytest.mark.parametrize(
    "raw_body",
    [
        b"",
        b"{not-json",
        b"[]",
        b'{"device_id":"a","source_type":"simulated","timestamp":"2027-01-01T08:00:00Z","pm2_5":NaN}',
        b'{"device_id":"a","source_type":"simulated","timestamp":"2027-01-01T08:00:00Z","pm2_5":Infinity}',
    ],
)
def test_ingest_rejects_malformed_or_non_finite_json(raw_body: bytes) -> None:
    with _make_asgi_client() as client:
        resp = client.post(
            "/api/v1/readings",
            content=raw_body,
            headers={"content-type": "application/json"},
        )
    assert resp.status_code == 400
    assert resp.json()["status"] == "rejected"


# --- HTTPX transport tests ---


def test_transport_config_validation() -> None:
    with pytest.raises(ValueError):
        TransportConfig(endpoint_url="ftp://invalid")
    with pytest.raises(ValueError):
        TransportConfig(endpoint_url="http://")
    with pytest.raises(ValueError):
        TransportConfig(timeout_seconds=0.0)
    with pytest.raises(ValueError):
        TransportConfig(max_retries=99)

    # Base URL normalization (never posts to '/' and never duplicates path)
    assert (
        TransportConfig(endpoint_url="http://127.0.0.1:8000").endpoint_url
        == "http://127.0.0.1:8000/api/v1/readings"
    )
    assert (
        TransportConfig(endpoint_url="http://127.0.0.1:8000/").endpoint_url
        == "http://127.0.0.1:8000/api/v1/readings"
    )
    assert (
        TransportConfig(endpoint_url="http://127.0.0.1:8000/api/v1/readings").endpoint_url
        == "http://127.0.0.1:8000/api/v1/readings"
    )
    assert (
        TransportConfig(endpoint_url="http://127.0.0.1:8000/api/v1/readings/").endpoint_url
        == "http://127.0.0.1:8000/api/v1/readings"
    )


def test_transport_posts_base_url_to_readings_and_no_retry_on_404() -> None:
    seen_paths: list[str] = []

    def handler_ok(req: httpx.Request) -> httpx.Response:
        seen_paths.append(req.url.path)
        return httpx.Response(202, json={"status": "accepted", "persisted": False})

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://127.0.0.1:8000", max_retries=2, retry_backoff_seconds=0.0),
        transport=httpx.MockTransport(handler_ok),
    ) as tr:
        res_ok = tr.send(_valid_payload())
    assert res_ok.ok is True
    assert res_ok.status_code == 202
    assert seen_paths == ["/api/v1/readings"]

    calls_404 = [0]

    def handler_404(req: httpx.Request) -> httpx.Response:
        calls_404[0] += 1
        return httpx.Response(404, json={"detail": "Not Found"})

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://127.0.0.1:8000", max_retries=2, retry_backoff_seconds=0.0),
        transport=httpx.MockTransport(handler_404),
    ) as tr:
        res_404 = tr.send(_valid_payload())
    assert res_404.ok is False
    assert res_404.error_type == "http_4xx"
    assert res_404.status_code == 404
    assert res_404.attempts == 1
    assert calls_404[0] == 1


def test_transport_success_4xx_no_retry_and_5xx_retry() -> None:
    # 4xx must NOT retry
    calls_4xx = [0]

    def handler_4xx(_req: httpx.Request) -> httpx.Response:
        calls_4xx[0] += 1
        return httpx.Response(422, json={"status": "rejected", "errors": []})

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=2, retry_backoff_seconds=0.0),
        transport=httpx.MockTransport(handler_4xx),
    ) as tr:
        res_4xx = tr.send(_valid_payload())
    assert res_4xx.ok is False
    assert res_4xx.error_type == "http_4xx"
    assert res_4xx.attempts == 1
    assert calls_4xx[0] == 1

    # 5xx retries and succeeds on 2nd attempt
    calls_5xx = [0]

    def handler_5xx(_req: httpx.Request) -> httpx.Response:
        calls_5xx[0] += 1
        if calls_5xx[0] == 1:
            return httpx.Response(503, json={"detail": "busy"})
        return httpx.Response(202, json={"status": "accepted"})

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=2, retry_backoff_seconds=0.0),
        transport=httpx.MockTransport(handler_5xx),
    ) as tr:
        res_5xx = tr.send(_valid_payload())
    assert res_5xx.ok is True
    assert res_5xx.status_code == 202
    assert res_5xx.attempts == 2


def test_transport_timeout_connection_and_invalid_body() -> None:
    def handler_timeout(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=req)

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=1, retry_backoff_seconds=0.0),
        transport=httpx.MockTransport(handler_timeout),
    ) as tr:
        res_to = tr.send(_valid_payload())
    assert res_to.ok is False
    assert res_to.error_type == "timeout"
    assert res_to.attempts == 2

    def handler_conn(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=req)

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=1, retry_backoff_seconds=0.0),
        transport=httpx.MockTransport(handler_conn),
    ) as tr:
        res_ce = tr.send(_valid_payload())
    assert res_ce.ok is False
    assert res_ce.error_type == "connection_error"
    assert res_ce.attempts == 2

    def handler_bad_body(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(202, content=b"not-json")

    with HttpTelemetryTransport(
        TransportConfig(endpoint_url="http://test/api/v1/readings", max_retries=0),
        transport=httpx.MockTransport(handler_bad_body),
    ) as tr:
        res_bad = tr.send(_valid_payload())
    assert res_bad.ok is False
    assert res_bad.error_type == "invalid_response"


# --- End-to-End Integration ---


def test_end_to_end_simulator_scheduler_httpx_fastapi() -> None:
    deliveries = []
    with _make_asgi_client() as client:
        transport = HttpTelemetryTransport(
            config=TransportConfig(endpoint_url="http://testserver/api/v1/readings", max_retries=1, retry_backoff_seconds=0.0),
            client=client,
        )
        assembler = TelemetryAssembler(SimulatorConfig(scenario="smoke_event", seed=42))
        runner = ScheduledApiRunner(
            assembler=assembler,
            scheduler_config=SchedulerConfig(interval_seconds=0.01, enforce_dht22_min_interval=False),
            transport=transport,
            on_delivery=deliveries.append,
        )
        sched_stats, deliv_stats = runner.run_sync(max_samples=3)

    assert sched_stats.records_emitted == 3
    assert deliv_stats.attempted == 3
    assert deliv_stats.delivered == 3
    assert deliv_stats.failed_http_4xx == 0
    assert deliv_stats.failed_http_5xx == 0
    assert deliv_stats.failed_network == 0
    assert all(d.ok and d.status_code == 202 and d.response_data["persisted"] is True for d in deliveries)
