"""Unit tests for dashboard status panel evaluation helpers (Phase 7 - Task 4).

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timezone

from dashboard.components.status_panel import (
    evaluate_backend_status,
    evaluate_telemetry_freshness,
)


def _latest_payload(
    *,
    device_id: str = "sim-node-1",
    source_type: str = "simulated",
    sensor_ts: str = "2027-01-01T08:00:00Z",
    received_at: str = "2027-01-01T08:00:10Z",
) -> dict:
    return {
        "found": True,
        "storage_mode": "in_memory_only",
        "data": {
            "received_at": received_at,
            "data": {
                "device_id": device_id,
                "source_type": source_type,
                "timestamp": sensor_ts,
                "pm1_0": 10.0,
                "pm2_5": 20.0,
                "pm10": 30.0,
            },
        },
    }


def test_backend_status_states() -> None:
    ok = evaluate_backend_status({"status": "ok", "version": "0.1.0", "database_status": "not_implemented"})
    assert ok.state == "online"
    assert ok.label == "Backend Online"

    down = evaluate_backend_status(None, health_error="Connection refused")
    assert down.state == "unavailable"
    assert down.label == "Backend Unavailable"

    degraded = evaluate_backend_status({"status": "degraded", "version": "0.1.0"})
    assert degraded.state == "degraded"

    invalid = evaluate_backend_status({"unexpected": True})
    assert invalid.state == "invalid_response"


def test_telemetry_freshness_device_and_source_states() -> None:
    now = datetime(2027, 1, 1, 8, 0, 25, tzinfo=timezone.utc)

    # Fresh (15s <= 30s)
    fresh = evaluate_telemetry_freshness(_latest_payload(source_type="esp32"), stale_after_seconds=30, now_utc=now)
    assert fresh.state == "fresh"
    assert fresh.device_id == "sim-node-1"
    assert "esp32" in fresh.source_type
    assert fresh.age_seconds == 15.0

    # Stale (45s > 30s)
    stale_now = datetime(2027, 1, 1, 8, 0, 55, tzinfo=timezone.utc)
    stale = evaluate_telemetry_freshness(_latest_payload(), stale_after_seconds=30, now_utc=stale_now)
    assert stale.state == "stale"
    assert "simulated" in stale.source_type
    assert stale.age_seconds == 45.0

    # No data
    empty = evaluate_telemetry_freshness({"found": False, "storage_mode": "in_memory_only", "data": None})
    assert empty.state == "no_data"

    # Unavailable
    unavail = evaluate_telemetry_freshness(None, latest_error="Timed out")
    assert unavail.state == "unavailable"

    # Missing or invalid received_at timestamp
    bad_ts = _latest_payload(received_at="2027-01-01T08:00:10")
    assert evaluate_telemetry_freshness(bad_ts, now_utc=now).state == "invalid_response"
    no_ts = _latest_payload()
    no_ts["data"]["received_at"] = None
    assert evaluate_telemetry_freshness(no_ts, now_utc=now).state == "invalid_response"
