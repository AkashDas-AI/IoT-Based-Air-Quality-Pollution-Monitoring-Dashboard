"""Integration tests for FastAPI pollution alert engine integration (Phase 6 - Task 3).

Covers application lifecycle ownership, telemetry ingestion alert evaluation,
active/history query endpoints, acknowledgement endpoint, regression checks,
and all five virtual simulator scenarios.

Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient
import pytest

from backend.app.core.alert_config import AlertConfig
from backend.app.main import create_app
from simulator.assembler import TelemetryAssembler
from simulator.config import SimulatorConfig


class FakeClock:
    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2027, 1, 1, 8, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> datetime:
        self.current = self.current + timedelta(seconds=seconds)
        return self.current


def _payload(
    *,
    device_id: str = "sim-esp32-01",
    source_type: str = "simulated",
    timestamp: str = "2027-01-01T08:00:00Z",
    pm1_0: float | None = 10.0,
    pm2_5: float | None = 20.0,
    pm10: float | None = 30.0,
    mq135_signal: float | None = 100.0,
    mq2_signal: float | None = 80.0,
    temperature: float | None = 24.5,
    humidity: float | None = 55.0,
) -> dict[str, Any]:
    return {
        "device_id": device_id,
        "source_type": source_type,
        "timestamp": timestamp,
        "pm1_0": pm1_0,
        "pm2_5": pm2_5,
        "pm10": pm10,
        "mq135_signal": mq135_signal,
        "mq2_signal": mq2_signal,
        "temperature": temperature,
        "humidity": humidity,
    }


def test_app_lifecycle_and_isolated_engine_instances() -> None:
    app_a = create_app(database_path=":memory:")
    app_b = create_app(database_path=":memory:")

    with TestClient(app_a) as client_a, TestClient(app_b) as client_b:
        assert app_a.state.alert_engine is not app_b.state.alert_engine

        r_a = client_a.post("/api/v1/readings", json=_payload(pm2_5=150.0, pm10=180.0))
        assert r_a.status_code == 202
        assert r_a.json()["alert_evaluation"]["action"] == "created"

        assert client_a.get("/api/v1/alerts").json()["count"] == 1
        assert client_b.get("/api/v1/alerts").json()["count"] == 0


def test_missing_engine_on_app_state_fails_visibly() -> None:
    app = create_app()
    # Intentionally NOT entering lifespan context so app.state.alert_engine is absent
    client = TestClient(app, raise_server_exceptions=False)
    r = client.get("/api/v1/alerts")
    assert r.status_code == 500


@pytest.mark.parametrize(
    ("pm2_5", "pm10", "expected_sev", "expected_rule"),
    [
        (45.0, 60.0, "low", "POLL_PM_LOW"),
        (100.0, 120.0, "medium", "POLL_PM_MEDIUM"),
        (150.0, 180.0, "high", "POLL_PM_HIGH"),
        (300.0, 350.0, "critical", "POLL_PM_CRITICAL"),
    ],
)
def test_ingestion_creates_expected_severity_alerts(
    pm2_5: float,
    pm10: float,
    expected_sev: str,
    expected_rule: str,
) -> None:
    with TestClient(create_app(database_path=":memory:")) as client:
        r = client.post("/api/v1/readings", json=_payload(pm2_5=pm2_5, pm10=pm10))
        assert r.status_code == 202
        body = r.json()
        assert body["persisted"] is True
        assert body["official_aqi_readiness"]["official_aqi_available"] is False
        ae = body["alert_evaluation"]
        assert ae["action"] == "created"
        assert ae["created"] is True
        assert ae["alert"]["severity"] == expected_sev
        assert ae["alert"]["rule_id"] == expected_rule
        assert ae["alert"]["notification_status"] == "not_sent"
        assert ae["alert"]["triggered_at"].endswith("Z")


def test_lifecycle_suppression_escalation_deescalation_ack_and_recovery() -> None:
    clock = FakeClock()
    cfg = AlertConfig(default_cooldown_seconds=300, max_history_entries=50)
    app = create_app(alert_config=cfg, alert_clock=clock, database_path=":memory:")

    with TestClient(app) as client:
        # Initially empty
        empty = client.get("/api/v1/alerts")
        assert empty.status_code == 200
        assert empty.json() == {"alerts": [], "count": 0, "storage_mode": "in_memory_only"}

        # 1. Create low alert (Moderate)
        r1 = client.post("/api/v1/readings", json=_payload(pm2_5=45.0, pm10=60.0))
        assert r1.status_code == 202
        alert_id = r1.json()["alert_evaluation"]["alert"]["alert_id"]

        # 2. Repeated Moderate -> suppressed duplicate
        clock.advance(10)
        r2 = client.post("/api/v1/readings", json=_payload(pm2_5=50.0, pm10=65.0))
        ae2 = r2.json()["alert_evaluation"]
        assert ae2["action"] == "suppressed"
        assert ae2["created"] is False
        assert ae2["suppressed"] is True
        assert ae2["alert"]["alert_id"] == alert_id

        # 3. Acknowledge active alert
        clock.advance(10)
        ack1 = client.post(f"/api/v1/alerts/{alert_id}/acknowledge")
        assert ack1.status_code == 200
        assert ack1.json()["status"] == "acknowledged"
        ack_ts = ack1.json()["alert"]["acknowledged_at"]
        assert ack_ts.endswith("Z")

        # 4. Repeated acknowledgement -> already_acknowledged
        clock.advance(5)
        ack2 = client.post(f"/api/v1/alerts/{alert_id}/acknowledge")
        assert ack2.status_code == 200
        assert ack2.json()["status"] == "already_acknowledged"
        assert ack2.json()["alert"]["acknowledged_at"] == ack_ts

        # Acknowledged alert remains visible in open alerts
        open_alerts = client.get("/api/v1/alerts").json()
        assert open_alerts["count"] == 1
        assert open_alerts["alerts"][0]["status"] == "acknowledged"

        # 5. Escalation to Hazardous clears acknowledgement & bypasses cooldown
        clock.advance(10)
        r3 = client.post("/api/v1/readings", json=_payload(pm2_5=300.0, pm10=350.0))
        ae3 = r3.json()["alert_evaluation"]
        assert ae3["action"] == "escalated"
        assert ae3["alert"]["alert_id"] == alert_id
        assert ae3["alert"]["severity"] == "critical"
        assert ae3["alert"]["status"] == "active"
        assert ae3["alert"]["acknowledged_at"] is None

        # 6. De-escalation to Poor keeps alert open
        clock.advance(10)
        r4 = client.post("/api/v1/readings", json=_payload(pm2_5=100.0, pm10=120.0))
        ae4 = r4.json()["alert_evaluation"]
        assert ae4["action"] == "updated_deescalated"
        assert ae4["alert"]["status"] == "active"
        assert ae4["alert"]["severity"] == "medium"

        # 7. Missing PM does NOT resolve open alert
        clock.advance(10)
        r5 = client.post("/api/v1/readings", json=_payload(pm1_0=None, pm2_5=None, pm10=None))
        assert r5.json()["alert_evaluation"]["action"] == "skipped_insufficient_data"
        assert client.get("/api/v1/alerts").json()["count"] == 1

        # 8. Good recovery resolves alert
        clock.advance(10)
        r6 = client.post("/api/v1/readings", json=_payload(pm2_5=10.0, pm10=20.0))
        ae6 = r6.json()["alert_evaluation"]
        assert ae6["action"] == "resolved"
        assert ae6["alert"]["status"] == "resolved"
        assert ae6["alert"]["resolved_at"].endswith("Z")
        assert client.get("/api/v1/alerts").json()["count"] == 0

        # 9. Resolved alert appears in history and cannot be acknowledged as active
        hist = client.get("/api/v1/alerts/history").json()
        assert hist["count"] == 1
        assert hist["ordering"] == "oldest_to_newest"
        assert hist["storage_mode"] == "in_memory_only"
        assert hist["alerts"][0]["alert_id"] == alert_id

        ack_res = client.post(f"/api/v1/alerts/{alert_id}/acknowledge")
        assert ack_res.status_code == 409
        assert ack_res.json()["status"] == "already_resolved"

        # 10. Unknown alert ID returns 404
        ack_404 = client.post("/api/v1/alerts/does-not-exist/acknowledge")
        assert ack_404.status_code == 404
        assert ack_404.json()["status"] == "not_found"


def test_mq_signals_and_invalid_telemetry_do_not_trigger_alerts() -> None:
    with TestClient(create_app(database_path=":memory:")) as client:
        # High MQ-135/MQ-2 with Good PM -> no alert
        r_mq = client.post(
            "/api/v1/readings",
            json=_payload(pm2_5=10.0, pm10=20.0, mq135_signal=950.0, mq2_signal=980.0),
        )
        assert r_mq.status_code == 202
        assert r_mq.json()["alert_evaluation"]["action"] == "no_alert"
        assert r_mq.json()["official_aqi_readiness"]["official_aqi_available"] is False

        # Invalid telemetry -> 422 and no alert created
        r_inv = client.post("/api/v1/readings", json=_payload(pm2_5=-10.0, pm10=20.0))
        assert r_inv.status_code == 422
        assert "alert_evaluation" not in r_inv.json()
        assert client.get("/api/v1/alerts").json()["count"] == 0

        # Health endpoint remains functional and honest
        health = client.get("/api/v1/health")
        assert health.status_code == 200
        assert health.json()["persistence_implemented"] is True
        assert health.json()["database_status"] == "sqlite_telemetry_operational_alerts_in_memory"


def test_resolved_history_ordering_is_oldest_to_newest() -> None:
    clock = FakeClock()
    app = create_app(alert_clock=clock, database_path=":memory:")
    with TestClient(app) as client:
        ids: list[str] = []
        for _ in range(3):
            r = client.post("/api/v1/readings", json=_payload(pm2_5=120.0, pm10=140.0))
            ids.append(r.json()["alert_evaluation"]["alert"]["alert_id"])
            clock.advance(5)
            client.post("/api/v1/readings", json=_payload(pm2_5=10.0, pm10=20.0))
            clock.advance(5)

        hist = client.get("/api/v1/alerts/history").json()
        assert hist["ordering"] == "oldest_to_newest"
        assert [a["alert_id"] for a in hist["alerts"]] == ids


def test_all_five_simulator_scenarios_full_integration() -> None:
    expected_actions = {
        "normal": "no_alert",
        "moderate": "created",
        "hazardous": "created",
        "smoke_event": "no_alert",
        "temp_humidity_variation": "no_alert",
    }
    for scenario in ("normal", "moderate", "hazardous", "smoke_event", "temp_humidity_variation"):
        with TestClient(create_app(database_path=":memory:")) as client:
            cfg = SimulatorConfig(scenario=scenario, seed=42)
            record = TelemetryAssembler(cfg).next_record().to_dict()
            r = client.post("/api/v1/readings", json=record)
            assert r.status_code == 202
            body = r.json()
            assert "pollution_classification" in body
            assert "official_aqi_readiness" in body
            assert "alert_evaluation" in body
            assert body["official_aqi_readiness"]["official_aqi_available"] is False
            if scenario in ("normal", "moderate", "hazardous"):
                assert body["alert_evaluation"]["action"] == expected_actions[scenario]
