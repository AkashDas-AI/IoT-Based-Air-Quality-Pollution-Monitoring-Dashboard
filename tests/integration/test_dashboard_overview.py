"""Integration tests for dashboard/app.py via Streamlit AppTest (Phase 7 - Task 4).

Uses mocked DashboardApiClient responses — zero real network calls.

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from dashboard.services.api_client import ApiConnectionError

APP_PATH = str(Path(__file__).resolve().parents[2] / "dashboard" / "app.py")


class _StubClient:
    def __init__(self, health=None, latest=None, health_exc=None, latest_exc=None) -> None:
        self._health = health
        self._latest = latest
        self._health_exc = health_exc
        self._latest_exc = latest_exc

    def get_health(self):
        if self._health_exc:
            raise self._health_exc
        return self._health

    def get_latest_reading(self, device_id=None):
        if self._latest_exc:
            raise self._latest_exc
        return self._latest

    def get_recent_readings(self, limit=50, device_id=None):
        return {"items": [], "count": 0, "limit": limit, "storage_mode": "in_memory_only", "ordering": "oldest_to_newest"}

    def get_active_alerts(self, device_id=None):
        return {"alerts": [], "count": 0, "storage_mode": "in_memory_only"}

    def get_alert_history(self, device_id=None):
        return {"alerts": [], "count": 0, "ordering": "oldest_to_newest", "max_history_entries": 1000, "storage_mode": "in_memory_only"}


def _run_app_with(stub: _StubClient) -> AppTest:
    with (
        patch("dashboard.services.api_client.DashboardApiClient.get_health", side_effect=stub.get_health),
        patch("dashboard.services.api_client.DashboardApiClient.get_latest_reading", side_effect=stub.get_latest_reading),
        patch("dashboard.services.api_client.DashboardApiClient.get_recent_readings", side_effect=stub.get_recent_readings),
        patch("dashboard.services.api_client.DashboardApiClient.get_active_alerts", side_effect=stub.get_active_alerts),
        patch("dashboard.services.api_client.DashboardApiClient.get_alert_history", side_effect=stub.get_alert_history),
    ):
        at = AppTest.from_file(APP_PATH)
        at.run(timeout=10)
    return at


def test_dashboard_renders_live_telemetry() -> None:
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    stub = _StubClient(
        health={
            "status": "ok",
            "service": "api",
            "version": "0.1.0",
            "persistence_implemented": False,
            "database_status": "not_implemented",
            "timestamp": now_iso,
        },
        latest={
            "found": True,
            "storage_mode": "in_memory_only",
            "data": {
                "received_at": now_iso,
                "data": {
                    "device_id": "sim-ui-1",
                    "source_type": "simulated",
                    "timestamp": now_iso,
                    "pm1_0": 15.0,
                    "pm2_5": 42.5,
                    "pm10": 75.0,
                    "temperature": 24.0,
                    "humidity": 52.0,
                },
                "pollution_classification": {
                    "status": "classified",
                    "classification_type": "project_defined_educational",
                    "category": "Moderate",
                    "severity_rank": 2,
                    "pm2_5": 42.5,
                    "pm10": 75.0,
                    "message": "Project-defined Moderate category.",
                    "evaluated_at": now_iso,
                },
                "official_aqi_readiness": {"official_aqi_available": False},
            },
        },
    )
    at = _run_app_with(stub)
    assert not at.exception
    metric_values = {m.label: m.value for m in at.metric}
    assert metric_values["PM2.5"] == "42.5 µg/m³"
    assert metric_values["PM10"] == "75.0 µg/m³"
    assert metric_values["Temperature"] == "24.0 °C"
    assert metric_values["Pollution Classification"] == "Moderate"


def test_dashboard_renders_no_telemetry_and_backend_unavailable() -> None:
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    stub_empty = _StubClient(
        health={
            "status": "ok",
            "service": "api",
            "version": "0.1.0",
            "persistence_implemented": False,
            "database_status": "not_implemented",
            "timestamp": now_iso,
        },
        latest={"found": False, "storage_mode": "in_memory_only", "data": None},
    )
    at_empty = _run_app_with(stub_empty)
    assert not at_empty.exception
    assert all(m.value == "N/A" for m in at_empty.metric)

    stub_down = _StubClient(
        health_exc=ApiConnectionError("Unable to reach backend API"),
        latest_exc=ApiConnectionError("Unable to reach backend API"),
    )
    at_down = _run_app_with(stub_down)
    assert not at_down.exception
    assert any("Backend Unavailable" in e.value for e in at_down.error)
