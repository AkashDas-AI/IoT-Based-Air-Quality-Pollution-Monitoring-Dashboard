"""Mandatory alert restart recovery & atomic rollback tests (Phase 8 - Task 4).

Uses real file-backed SQLite databases in pytest ``tmp_path`` (NOT :memory:).

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app


def _payload(device_id: str, pm2_5: float, pm10: float) -> dict:
    return {
        "device_id": device_id,
        "source_type": "simulated",
        "timestamp": "2027-01-01T09:30:00Z",
        "pm1_0": min(10.0, pm2_5),
        "pm2_5": pm2_5,
        "pm10": pm10,
        "mq135_signal": 200.0,
        "mq2_signal": 150.0,
        "temperature": 26.0,
        "humidity": 55.0,
    }


def test_active_and_acknowledged_alerts_survive_restart_and_recover(tmp_path: Path) -> None:
    db_file = tmp_path / "alert_restart.db"

    # Session 1: create acknowledged alert on dev-ack & active alert on dev-open
    app_1 = create_app(database_path=db_file)
    with TestClient(app_1) as client_1:
        r_ack = client_1.post("/api/v1/readings", json=_payload("dev-ack", 280.0, 320.0))
        assert r_ack.status_code == 202
        aid_ack = r_ack.json()["alert_evaluation"]["alert"]["alert_id"]
        assert client_1.post(f"/api/v1/alerts/{aid_ack}/acknowledge").status_code == 200

        r_open = client_1.post("/api/v1/readings", json=_payload("dev-open", 150.0, 190.0))
        assert r_open.status_code == 202
        aid_open = r_open.json()["alert_evaluation"]["alert"]["alert_id"]

    # Session 2: brand new app on same SQLite file
    app_2 = create_app(database_path=db_file)
    with TestClient(app_2) as client_2:
        h = client_2.get("/api/v1/health").json()
        assert h["persistence_implemented"] is True
        assert h["database_status"] == "sqlite_operational"

        open_list = client_2.get("/api/v1/alerts").json()
        assert open_list["storage_mode"] == "sqlite"
        assert open_list["count"] == 2
        by_id = {a["alert_id"]: a for a in open_list["alerts"]}
        assert by_id[aid_ack]["status"] == "acknowledged"
        assert by_id[aid_open]["status"] == "active"

        # Repeated hazardous reading on dev-open suppresses instead of duplicating
        r_dup = client_2.post("/api/v1/readings", json=_payload("dev-open", 160.0, 200.0))
        assert r_dup.json()["alert_evaluation"]["action"] == "suppressed"
        assert r_dup.json()["alert_evaluation"]["alert"]["alert_id"] == aid_open

        # Good recovery resolves dev-ack alert into persistent history
        r_rec = client_2.post("/api/v1/readings", json=_payload("dev-ack", 12.0, 20.0))
        assert r_rec.json()["alert_evaluation"]["action"] == "resolved"

        hist = client_2.get("/api/v1/alerts/history").json()
        assert hist["storage_mode"] == "sqlite"
        assert hist["count"] == 1
        assert hist["alerts"][0]["alert_id"] == aid_ack

        events = app_2.state.alert_repository.get_events(alert_id=aid_ack)
        assert [e["event_type"] for e in events] == ["created", "acknowledged", "resolved"]


def test_atomic_rollback_keeps_telemetry_and_alerts_consistent(tmp_path: Path) -> None:
    db_file = tmp_path / "rollback.db"
    app = create_app(database_path=db_file)
    with TestClient(app) as client:
        with patch.object(
            app.state.alert_repository,
            "upsert_alert_in_tx",
            side_effect=sqlite3.OperationalError("forced write failure"),
        ):
            r = client.post("/api/v1/readings", json=_payload("dev-rb", 280.0, 320.0))
        assert r.status_code == 500
        assert r.json()["persisted"] is False
        assert "forced write failure" not in r.text

        # Neither telemetry nor alert was persisted, and engine state was resynced
        assert client.get("/api/v1/readings/latest").json()["found"] is False
        assert client.get("/api/v1/alerts").json()["count"] == 0
        assert app.state.alert_engine.get_active_alerts() == []
