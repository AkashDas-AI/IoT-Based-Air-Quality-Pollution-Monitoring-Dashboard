"""Mandatory restart persistence & DB failure tests (Phase 8 - Task 3).

Uses a real file-backed SQLite database in pytest ``tmp_path`` (NOT :memory:).

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import create_app


def _payload(device_id: str = "sim-restart-1", pm2_5: float | None = 38.5) -> dict:
    return {
        "device_id": device_id,
        "source_type": "simulated",
        "timestamp": "2027-01-01T09:30:00Z",
        "pm1_0": 12.0 if pm2_5 is not None else None,
        "pm2_5": pm2_5,
        "pm10": 62.0 if pm2_5 is not None else None,
        "mq135_signal": 210.0,
        "mq2_signal": 140.0,
        "temperature": 26.2,
        "humidity": 54.0,
    }


def test_telemetry_survives_full_backend_restart(tmp_path: Path) -> None:
    db_file = tmp_path / "restart_check.db"

    # Session 1: ingest valid readings and shut down app
    app_1 = create_app(database_path=db_file)
    with TestClient(app_1) as client_1:
        r1 = client_1.post("/api/v1/readings", json=_payload("sim-restart-1", 38.5))
        assert r1.status_code == 202
        body_1 = r1.json()
        assert body_1["persisted"] is True
        assert body_1["storage_status"] == "persisted_sqlite"

        r2 = client_1.post("/api/v1/readings", json=_payload("sim-restart-1", None))
        assert r2.status_code == 202
        assert r2.json()["persisted"] is True

    # Session 2: brand new app instance pointing at the SAME SQLite file
    app_2 = create_app(database_path=db_file)
    with TestClient(app_2) as client_2:
        h = client_2.get("/api/v1/health").json()
        assert h["status"] == "ok"
        assert h["persistence_implemented"] is True
        assert h["database_status"] == "sqlite_telemetry_operational_alerts_in_memory"

        rec = client_2.get("/api/v1/readings/recent", params={"limit": 10}).json()
        assert rec["storage_mode"] == "sqlite"
        assert rec["count"] == 2
        assert rec["items"][0]["data"]["pm2_5"] == 38.5
        assert rec["items"][1]["data"]["pm2_5"] is None
        assert rec["items"][0]["data"]["timestamp"] == "2027-01-01T09:30:00Z"


def test_database_write_failure_returns_500_without_claiming_persistence(tmp_path: Path) -> None:
    db_file = tmp_path / "fail_check.db"
    app = create_app(database_path=db_file)
    with TestClient(app) as client:
        with patch.object(
            app.state.telemetry_repository,
            "insert",
            side_effect=sqlite3.OperationalError("database is locked"),
        ):
            r = client.post("/api/v1/readings", json=_payload())
        assert r.status_code == 500
        assert r.json()["persisted"] is False
        assert "database is locked" not in r.text  # Never leak internal DB details
