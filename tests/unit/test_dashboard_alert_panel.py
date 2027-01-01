"""Unit tests for dashboard alert panel helpers (Phase 7 - Task 5).

Project Author: Akash Das
"""

from __future__ import annotations

from dashboard.components.alert_panel import build_alert_rows, classify_ack_feedback


def test_build_alert_rows_empty_and_multiple_severities() -> None:
    assert build_alert_rows([]) == []
    assert build_alert_rows(None) == []

    rows = build_alert_rows(
        [
            {
                "alert_id": "a-1",
                "device_id": "sim-1",
                "severity": "critical",
                "severity_rank": 4,
                "pollution_category": "Hazardous",
                "triggering_pollutant_values": {"pm2_5": 300.0, "pm10": None},
                "triggered_at": "2027-01-01T08:00:00Z",
                "last_observed_at": "2027-01-01T08:05:00Z",
                "resolved_at": None,
                "message": "Critical alert.",
                "status": "active",
                "acknowledged_at": None,
                "notification_status": "not_sent",
            },
            {
                "alert_id": "a-2",
                "device_id": "sim-2",
                "severity": "low",
                "severity_rank": 1,
                "pollution_category": "Moderate",
                "triggering_pollutant_values": {"pm2_5": 45.0, "pm10": 60.0},
                "triggered_at": "2027-01-01T07:00:00Z",
                "resolved_at": "2027-01-01T07:10:00Z",
                "message": "Low alert.",
                "status": "resolved",
                "acknowledged_at": "2027-01-01T07:02:00Z",
                "notification_status": "not_sent",
            },
        ]
    )
    assert len(rows) == 2
    assert rows[0]["severity"] == "Critical"
    assert rows[0]["triggering_pm"] == "PM2.5: 300.0 µg/m³ | PM10: N/A"
    assert rows[0]["acknowledgement"] == "Unacknowledged"
    assert rows[0]["notification_status"] == "not_sent"
    assert rows[1]["status"] == "Resolved"
    assert rows[1]["resolved_at"] == "2027-01-01 07:10:00 UTC"


def test_classify_ack_feedback_all_outcomes() -> None:
    assert classify_ack_feedback({"http_status": 200, "status": "acknowledged", "message": "ok"})[0] == "success"
    assert classify_ack_feedback({"http_status": 200, "status": "already_acknowledged", "message": "dup"})[0] == "info"
    assert classify_ack_feedback({"http_status": 404, "status": "not_found", "message": "missing"})[0] == "warning"
    assert classify_ack_feedback({"http_status": 409, "status": "already_resolved", "message": "done"})[0] == "warning"
    assert classify_ack_feedback({"http_status": 400, "status": "invalid_input", "message": "bad"})[0] == "error"
