"""Integration tests for alert panel, acknowledgement & charts via AppTest (Phase 7 - Task 5).

Zero real network calls.

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from dashboard.services.api_client import ApiConnectionError

APP_PATH = str(Path(__file__).resolve().parents[2] / "dashboard" / "app.py")


def test_dashboard_renders_alerts_history_charts_and_acknowledges() -> None:
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    ack_calls: list[str] = []

    def fake_ack(_self, alert_id: str):
        ack_calls.append(alert_id)
        return {
            "http_status": 200,
            "status": "acknowledged",
            "alert": {"alert_id": alert_id},
            "message": "Alert acknowledged successfully.",
            "processed_at": now_iso,
        }

    with (
        patch("dashboard.services.api_client.DashboardApiClient.get_health", return_value={
            "status": "ok", "service": "api", "version": "0.1.0",
            "persistence_implemented": False, "database_status": "not_implemented", "timestamp": now_iso,
        }),
        patch("dashboard.services.api_client.DashboardApiClient.get_latest_reading", return_value={
            "found": True, "storage_mode": "in_memory_only",
            "data": {
                "received_at": now_iso,
                "data": {"device_id": "sim-1", "source_type": "simulated", "timestamp": now_iso, "pm1_0": 20.0, "pm2_5": 110.0, "pm10": 140.0, "temperature": 25.0, "humidity": 55.0},
                "pollution_classification": {"status": "classified", "classification_type": "project_defined_educational", "category": "Poor", "severity_rank": 3, "pm2_5": 110.0, "pm10": 140.0, "message": "Poor band.", "evaluated_at": now_iso},
                "official_aqi_readiness": {"official_aqi_available": False},
            },
        }),
        patch("dashboard.services.api_client.DashboardApiClient.get_recent_readings", return_value={
            "items": [
                {"received_at": now_iso, "data": {"device_id": "sim-1", "timestamp": now_iso, "pm1_0": 20.0, "pm2_5": 110.0, "pm10": 140.0, "temperature": 25.0, "humidity": 55.0}, "pollution_classification": {"status": "classified", "category": "Poor", "severity_rank": 3}},
            ],
            "count": 1, "limit": 50, "storage_mode": "in_memory_only", "ordering": "oldest_to_newest",
        }),
        patch("dashboard.services.api_client.DashboardApiClient.get_active_alerts", return_value={
            "alerts": [
                {"alert_id": "alert-active-1", "device_id": "sim-1", "severity": "medium", "severity_rank": 2, "pollution_category": "Poor", "triggering_pollutant_values": {"pm2_5": 110.0, "pm10": 140.0}, "triggered_at": now_iso, "last_observed_at": now_iso, "resolved_at": None, "message": "Medium alert", "status": "active", "acknowledged_at": None, "notification_status": "not_sent"},
            ],
            "count": 1, "storage_mode": "in_memory_only",
        }),
        patch("dashboard.services.api_client.DashboardApiClient.get_alert_history", return_value={
            "alerts": [
                {"alert_id": "alert-res-1", "device_id": "sim-1", "severity": "low", "severity_rank": 1, "pollution_category": "Moderate", "triggering_pollutant_values": {"pm2_5": 45.0, "pm10": 60.0}, "triggered_at": now_iso, "resolved_at": now_iso, "message": "Resolved alert", "status": "resolved", "acknowledged_at": None, "notification_status": "not_sent"},
            ],
            "count": 1, "ordering": "oldest_to_newest", "max_history_entries": 1000, "storage_mode": "in_memory_only",
        }),
        patch("dashboard.services.api_client.DashboardApiClient.acknowledge_alert", new=fake_ack),
    ):
        at = AppTest.from_file(APP_PATH)
        at.run(timeout=10)
        assert not at.exception
        ack_buttons = [b for b in at.button if b.label == "Acknowledge"]
        assert len(ack_buttons) == 1  # Only for active alert, NOT resolved
        ack_buttons[0].click().run(timeout=10)
        assert not at.exception
        assert ack_calls == ["alert-active-1"]
        assert any("Alert acknowledged" in s.value for s in at.success)


def test_dashboard_handles_all_api_errors_gracefully() -> None:
    err = ApiConnectionError("Connection refused")
    with (
        patch("dashboard.services.api_client.DashboardApiClient.get_health", side_effect=err),
        patch("dashboard.services.api_client.DashboardApiClient.get_latest_reading", side_effect=err),
        patch("dashboard.services.api_client.DashboardApiClient.get_recent_readings", side_effect=err),
        patch("dashboard.services.api_client.DashboardApiClient.get_active_alerts", side_effect=err),
        patch("dashboard.services.api_client.DashboardApiClient.get_alert_history", side_effect=err),
    ):
        at = AppTest.from_file(APP_PATH)
        at.run(timeout=10)
        assert not at.exception
        assert len(at.error) >= 4
