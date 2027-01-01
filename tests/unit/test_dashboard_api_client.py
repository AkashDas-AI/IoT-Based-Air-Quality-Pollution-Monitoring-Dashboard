"""Unit tests for the HTTPX dashboard API client (Phase 7 - Task 3).

Uses httpx.MockTransport only — zero real network calls.

Project Author: Akash Das
"""

from __future__ import annotations

import httpx
import pytest

from dashboard.config import DashboardConfig
from dashboard.services.api_client import (
    ApiConnectionError,
    ApiHttpError,
    ApiInvalidJsonError,
    ApiSchemaError,
    ApiTimeoutError,
    DashboardApiClient,
)


def _client_with_handler(handler) -> DashboardApiClient:
    transport = httpx.MockTransport(handler)
    return DashboardApiClient(
        config=DashboardConfig(api_base_url="http://testserver", request_timeout_seconds=2.0),
        transport=transport,
    )


def test_health_latest_and_recent_endpoints() -> None:
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, str(request.url)))
        if request.url.path == "/api/v1/health":
            return httpx.Response(
                200,
                json={
                    "status": "ok",
                    "service": "api",
                    "version": "0.1.0",
                    "persistence_implemented": False,
                    "database_status": "not_implemented",
                    "timestamp": "2027-01-01T08:00:00Z",
                },
            )
        if request.url.path == "/api/v1/readings/latest":
            if request.url.params.get("device_id") == "dev-a":
                return httpx.Response(200, json={"found": True, "storage_mode": "in_memory_only", "data": {"x": 1}})
            return httpx.Response(200, json={"found": False, "storage_mode": "in_memory_only", "data": None})
        if request.url.path == "/api/v1/readings/recent":
            return httpx.Response(
                200,
                json={
                    "items": [],
                    "count": 0,
                    "limit": int(request.url.params["limit"]),
                    "storage_mode": "in_memory_only",
                    "ordering": "oldest_to_newest",
                },
            )
        return httpx.Response(404, json={"detail": "Not found"})

    with _client_with_handler(handler) as api:
        assert api.get_health()["status"] == "ok"
        assert api.get_latest_reading()["found"] is False
        assert api.get_latest_reading(device_id="dev-a")["found"] is True
        rec = api.get_recent_readings(limit=25, device_id="dev-a")
        assert rec["count"] == 0 and rec["limit"] == 25

    assert any("device_id=dev-a" in url for _, url in seen)


def test_alerts_history_and_ack_no_retry() -> None:
    ack_calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal ack_calls
        if request.url.path == "/api/v1/alerts":
            return httpx.Response(200, json={"alerts": [], "count": 0, "storage_mode": "in_memory_only"})
        if request.url.path == "/api/v1/alerts/history":
            return httpx.Response(
                200,
                json={
                    "alerts": [],
                    "count": 0,
                    "ordering": "oldest_to_newest",
                    "max_history_entries": 1000,
                    "storage_mode": "in_memory_only",
                },
            )
        if request.url.path.endswith("/acknowledge"):
            ack_calls += 1
            aid = request.url.path.split("/")[-2]
            code_map = {"ok": (200, "acknowledged"), "dup": (200, "already_acknowledged"), "missing": (404, "not_found"), "res": (409, "already_resolved")}
            status_code, ack_status = code_map[aid]
            return httpx.Response(
                status_code,
                json={"status": ack_status, "alert": None, "message": ack_status, "processed_at": "2027-01-01T08:00:00Z"},
            )
        return httpx.Response(404)

    with _client_with_handler(handler) as api:
        assert api.get_active_alerts()["alerts"] == []
        assert api.get_alert_history()["ordering"] == "oldest_to_newest"
        assert api.acknowledge_alert("ok")["http_status"] == 200
        assert api.acknowledge_alert("dup")["status"] == "already_acknowledged"
        assert api.acknowledge_alert("missing")["http_status"] == 404
        assert api.acknowledge_alert("res")["http_status"] == 409
        with pytest.raises(ValueError):
            api.acknowledge_alert("   ")

    assert ack_calls == 4  # Exactly 1 request per call, zero automatic retries


def test_error_classification_and_close() -> None:
    def raise_timeout(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    with _client_with_handler(raise_timeout) as api:
        with pytest.raises(ApiTimeoutError):
            api.get_health()

    def raise_conn(_: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with _client_with_handler(raise_conn) as api:
        with pytest.raises(ApiConnectionError):
            api.get_health()

    with _client_with_handler(lambda _: httpx.Response(503, json={"detail": "down"})) as api:
        with pytest.raises(ApiHttpError) as exc_info:
            api.get_health()
        assert exc_info.value.status_code == 503

    with _client_with_handler(lambda _: httpx.Response(422, json={"detail": "bad limit"})) as api:
        with pytest.raises(ApiHttpError) as exc_info:
            api.get_recent_readings(limit=999)
        assert exc_info.value.status_code == 422

    with _client_with_handler(lambda _: httpx.Response(200, content=b"{bad-json")) as api:
        with pytest.raises(ApiInvalidJsonError):
            api.get_health()

    with _client_with_handler(lambda _: httpx.Response(200, json=["not-a-dict"])) as api:
        with pytest.raises(ApiInvalidJsonError):
            api.get_health()

    with _client_with_handler(lambda _: httpx.Response(200, json={"unexpected": True})) as api:
        with pytest.raises(ApiSchemaError):
            api.get_health()
