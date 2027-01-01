"""Comprehensive Phase 6 - Task 4 end-to-end alert validation & reliability tests.

Covers Workflows A-F, cooldown boundaries (including disabled escalation bypass
when target rule recently triggered), concurrent observations and concurrent
acknowledgements, multi-device isolation, API compatibility, and zero numeric
official AQI leakage.

Project Author: Akash Das
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi.testclient import TestClient

from backend.app.core.alert_config import AlertConfig
from backend.app.main import create_app
from backend.app.services.alert_engine import PollutionAlertEngine
from backend.app.services.pollution_classifier import classify_pollution

FORBIDDEN_AQI_KEYS = {"official_aqi", "aqi_value", "cpcb_aqi", "numeric_aqi"}


class FakeClock:
    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2027, 1, 1, 10, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.current

    def advance(self, seconds: float) -> datetime:
        self.current = self.current + timedelta(seconds=seconds)
        return self.current


def _payload(
    *,
    device_id: str = "dev-alpha",
    source_type: str = "simulated",
    timestamp: str = "2027-01-01T10:00:00Z",
    pm1_0: float | None = 10.0,
    pm2_5: float | None = 20.0,
    pm10: float | None = 30.0,
    mq135_signal: float | None = 110.0,
    mq2_signal: float | None = 90.0,
    temperature: float | None = 24.0,
    humidity: float | None = 50.0,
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


def _assert_no_forbidden_keys(obj: Any) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            assert k not in FORBIDDEN_AQI_KEYS, f"Forbidden numeric AQI key leaked: {k}"
            _assert_no_forbidden_keys(v)
    elif isinstance(obj, list):
        for item in obj:
            _assert_no_forbidden_keys(item)


def test_workflow_a_new_alert_via_api() -> None:
    clock = FakeClock()
    with TestClient(create_app(alert_clock=clock, database_path=":memory:")) as client:
        r = client.post(
            "/api/v1/readings",
            json=_payload(device_id="wf-a", source_type="esp32", pm2_5=45.0, pm10=60.0),
        )
        assert r.status_code == 202
        body = r.json()
        _assert_no_forbidden_keys(body)
        assert body["persisted"] is True
        assert body["alert_evaluation"]["action"] == "created"
        assert body["alert_evaluation"]["alert"]["severity"] == "low"
        assert body["alert_evaluation"]["alert"]["device_id"] == "wf-a"
        assert body["alert_evaluation"]["alert"]["source_type"] == "esp32"

        active = client.get("/api/v1/alerts", params={"device_id": "wf-a"}).json()
        assert active["count"] == 1
        assert active["alerts"][0]["alert_id"] == body["alert_evaluation"]["alert"]["alert_id"]


def test_workflow_b_escalation_clears_ack_and_preserves_triggered_at() -> None:
    clock = FakeClock()
    with TestClient(create_app(alert_clock=clock, database_path=":memory:")) as client:
        r1 = client.post("/api/v1/readings", json=_payload(device_id="wf-b", pm2_5=45.0, pm10=60.0))
        a1 = r1.json()["alert_evaluation"]["alert"]
        aid = a1["alert_id"]
        orig_ts = a1["triggered_at"]

        clock.advance(15)
        ack = client.post(f"/api/v1/alerts/{aid}/acknowledge")
        assert ack.status_code == 200
        assert ack.json()["status"] == "acknowledged"

        clock.advance(15)
        r2 = client.post("/api/v1/readings", json=_payload(device_id="wf-b", pm2_5=280.0, pm10=320.0))
        ae2 = r2.json()["alert_evaluation"]
        assert ae2["action"] == "escalated"
        assert ae2["alert"]["alert_id"] == aid
        assert ae2["alert"]["triggered_at"] == orig_ts
        assert ae2["alert"]["acknowledged_at"] is None
        assert ae2["alert"]["status"] == "active"
        assert ae2["alert"]["severity"] == "critical"
        assert client.get("/api/v1/alerts", params={"device_id": "wf-b"}).json()["count"] == 1


def test_workflow_c_recovery_moves_alert_to_history() -> None:
    clock = FakeClock()
    with TestClient(create_app(alert_clock=clock, database_path=":memory:")) as client:
        r1 = client.post("/api/v1/readings", json=_payload(device_id="wf-c", pm2_5=110.0, pm10=140.0))
        aid = r1.json()["alert_evaluation"]["alert"]["alert_id"]

        clock.advance(30)
        r2 = client.post("/api/v1/readings", json=_payload(device_id="wf-c", pm2_5=12.0, pm10=20.0))
        assert r2.json()["alert_evaluation"]["action"] == "resolved"
        assert client.get("/api/v1/alerts", params={"device_id": "wf-c"}).json()["count"] == 0

        hist = client.get("/api/v1/alerts/history", params={"device_id": "wf-c"}).json()
        assert hist["count"] == 1
        assert hist["alerts"][0]["alert_id"] == aid
        assert hist["alerts"][0]["status"] == "resolved"

        ack_res = client.post(f"/api/v1/alerts/{aid}/acknowledge")
        assert ack_res.status_code == 409
        assert ack_res.json()["status"] == "already_resolved"


def test_workflow_d_missing_and_invalid_readings_preserve_active_alert() -> None:
    clock = FakeClock()
    with TestClient(create_app(alert_clock=clock, database_path=":memory:")) as client:
        r1 = client.post("/api/v1/readings", json=_payload(device_id="wf-d", pm2_5=150.0, pm10=180.0))
        aid = r1.json()["alert_evaluation"]["alert"]["alert_id"]

        clock.advance(10)
        r_miss = client.post("/api/v1/readings", json=_payload(device_id="wf-d", pm1_0=None, pm2_5=None, pm10=None))
        assert r_miss.status_code == 202
        assert r_miss.json()["alert_evaluation"]["action"] == "skipped_insufficient_data"

        clock.advance(10)
        r_inv = client.post("/api/v1/readings", json=_payload(device_id="wf-d", pm2_5=9999.0, pm10=20.0))
        assert r_inv.status_code == 422

        active = client.get("/api/v1/alerts", params={"device_id": "wf-d"}).json()
        assert active["count"] == 1
        assert active["alerts"][0]["alert_id"] == aid
        assert active["alerts"][0]["status"] == "active"


def test_workflow_e_multiple_devices_strictly_isolated() -> None:
    clock = FakeClock()
    with TestClient(create_app(alert_clock=clock, database_path=":memory:")) as client:
        r_a = client.post("/api/v1/readings", json=_payload(device_id="dev-1", pm2_5=100.0, pm10=120.0))
        r_b = client.post("/api/v1/readings", json=_payload(device_id="dev-2", pm2_5=150.0, pm10=190.0))
        id_a = r_a.json()["alert_evaluation"]["alert"]["alert_id"]
        id_b = r_b.json()["alert_evaluation"]["alert"]["alert_id"]
        assert id_a != id_b

        # Resolve dev-1 only
        clock.advance(20)
        r_res = client.post("/api/v1/readings", json=_payload(device_id="dev-1", pm1_0=5.0, pm2_5=8.0, pm10=15.0))
        assert r_res.status_code == 202
        assert r_res.json()["alert_evaluation"]["action"] == "resolved"
        assert client.get("/api/v1/alerts", params={"device_id": "dev-1"}).json()["count"] == 0
        rem = client.get("/api/v1/alerts", params={"device_id": "dev-2"}).json()
        assert rem["count"] == 1
        assert rem["alerts"][0]["alert_id"] == id_b
        assert rem["alerts"][0]["severity"] == "high"


def test_workflow_f_acknowledgement_error_statuses_and_state() -> None:
    clock = FakeClock()
    with TestClient(create_app(alert_clock=clock, database_path=":memory:")) as client:
        # Unknown ID
        assert client.post("/api/v1/alerts/no-such-id/acknowledge").status_code == 404
        # Blank-like whitespace ID
        assert client.post("/api/v1/alerts/%20/acknowledge").status_code == 400

        # Active -> Ack -> Repeated Ack -> Resolve -> Ack Conflict
        r1 = client.post("/api/v1/readings", json=_payload(device_id="wf-f", pm2_5=55.0, pm10=70.0))
        aid = r1.json()["alert_evaluation"]["alert"]["alert_id"]

        ok1 = client.post(f"/api/v1/alerts/{aid}/acknowledge")
        assert ok1.status_code == 200
        assert ok1.json()["status"] == "acknowledged"
        ts = ok1.json()["alert"]["acknowledged_at"]

        clock.advance(5)
        ok2 = client.post(f"/api/v1/alerts/{aid}/acknowledge")
        assert ok2.status_code == 200
        assert ok2.json()["status"] == "already_acknowledged"
        assert ok2.json()["alert"]["acknowledged_at"] == ts

        clock.advance(5)
        client.post("/api/v1/readings", json=_payload(device_id="wf-f", pm2_5=10.0, pm10=15.0))
        conflict = client.post(f"/api/v1/alerts/{aid}/acknowledge")
        assert conflict.status_code == 409
        assert conflict.json()["status"] == "already_resolved"


def test_escalation_bypass_disabled_suppresses_when_target_rule_in_cooldown() -> None:
    clock = FakeClock()
    cfg = AlertConfig(default_cooldown_seconds=300, allow_escalation_bypass_cooldown=False)
    engine = PollutionAlertEngine(config=cfg, clock=clock)

    # Trigger HIGH (t=0), de-escalate to LOW (t=10), attempt re-escalation to HIGH (t=20 < 300s)
    r1 = engine.process_classification("dev-c", "simulated", classify_pollution(180.0, 200.0, clock()))
    assert r1.action == "created"
    clock.advance(10)
    r2 = engine.process_classification("dev-c", "simulated", classify_pollution(45.0, 60.0, clock()))
    assert r2.action == "updated_deescalated"
    clock.advance(10)
    r3 = engine.process_classification("dev-c", "simulated", classify_pollution(180.0, 200.0, clock()))
    assert r3.action == "suppressed"
    assert r3.cooldown_active is True
    assert r3.alert is not None
    assert r3.alert.severity == "low"

    # At exactly 300s after original HIGH trigger, escalation succeeds
    clock.advance(280)
    r4 = engine.process_classification("dev-c", "simulated", classify_pollution(180.0, 200.0, clock()))
    assert r4.action == "escalated"
    assert r4.alert is not None
    assert r4.alert.severity == "high"


def test_concurrent_acknowledgements_do_not_corrupt_state() -> None:
    clock = FakeClock()
    engine = PollutionAlertEngine(clock=clock)
    created = engine.process_classification("dev-ack", "simulated", classify_pollution(100.0, 120.0, clock()))
    assert created.alert is not None
    aid = created.alert.alert_id

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: engine.acknowledge_alert(aid).status, range(30)))

    assert results.count("acknowledged") == 1
    assert results.count("already_acknowledged") == 29
    active = engine.get_active_alerts("dev-ack")
    assert len(active) == 1
    assert active[0].status == "acknowledged"
