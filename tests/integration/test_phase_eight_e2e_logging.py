"""Phase 8 - Task 6: End-to-End Persistent Data Logging Verification.

Covers simulator -> FastAPI -> validation -> atomic SQLite transaction ->
telemetry & alert repositories -> query APIs -> backend restart recovery ->
SQLite integrity checks -> dashboard chart helpers.

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
import time
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.db.migrations import apply_migrations
from backend.app.main import create_app
from dashboard.components.charts import (
    build_classification_figure,
    build_metric_figure,
    extract_chart_series,
)
from simulator import SimulatorConfig, TelemetryAssembler


def _make_reading(
    device_id: str,
    timestamp: str,
    pm2_5: float | None,
    pm10: float | None = None,
    pm1_0: float | None = None,
) -> dict:
    return {
        "device_id": device_id,
        "source_type": "simulated",
        "timestamp": timestamp,
        "pm1_0": pm1_0,
        "pm2_5": pm2_5,
        "pm10": pm10,
        "mq135_signal": 140.0,
        "mq2_signal": 95.0,
        "temperature": 25.0,
        "humidity": 52.0,
    }


def _check_sqlite_integrity(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        orphans = conn.execute(
            "SELECT COUNT(*) FROM alert_events e "
            "LEFT JOIN alerts a ON e.alert_id = a.alert_id "
            "WHERE a.alert_id IS NULL"
        ).fetchone()[0]
        assert orphans == 0
    finally:
        conn.close()


def test_e2e_all_scenarios_persistence_and_integrity(tmp_path: Path) -> None:
    db_file = tmp_path / "runtime" / "e2e_scenarios.db"
    app = create_app(database_path=db_file)
    with TestClient(app) as client:
        assert db_file.exists()

        # Verify health, WAL, foreign keys, migration tracking & idempotency
        health = client.get("/api/v1/health").json()
        assert health["status"] == "ok"
        assert health["persistence_implemented"] is True
        assert health["database_status"] == "sqlite_operational"

        db_mgr = app.state.database
        with db_mgr.connect() as conn:
            assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
            assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
            versions = [r[0] for r in conn.execute("SELECT version FROM schema_migrations").fetchall()]
            assert versions == [1]
        assert apply_migrations(db_mgr) == []  # idempotent

        # Run all 5 simulator scenarios through POST /api/v1/readings
        scenarios = ("normal", "moderate", "hazardous", "smoke_event", "temp_humidity_variation")
        total_sent = 0
        for idx, scenario in enumerate(scenarios):
            asm = TelemetryAssembler(
                SimulatorConfig(
                    scenario=scenario,
                    device_id=f"sim-{scenario}",
                    seed=42 + idx,
                )
            )
            for _ in range(3):
                payload = asm.next_record().to_dict()
                resp = client.post("/api/v1/readings", json=payload)
                assert resp.status_code == 202, (scenario, resp.text)
                body = resp.json()
                assert body["persisted"] is True
                assert body["storage_status"] == "persisted_sqlite"
                assert body["received_at"].endswith("Z")
                total_sent += 1

        # Duplicate sensor_timestamp is preserved (not silently dropped)
        dup_ts = "2027-01-01T10:00:00Z"
        r1 = client.post("/api/v1/readings", json=_make_reading("sim-dup", dup_ts, 12.0, 20.0, 6.0))
        r2 = client.post("/api/v1/readings", json=_make_reading("sim-dup", dup_ts, 13.0, 21.0, 7.0))
        assert r1.status_code == 202 and r2.status_code == 202
        total_sent += 2

        # Missing optional sensor fields persist strictly as SQL NULL
        r_null = client.post("/api/v1/readings", json=_make_reading("sim-null", dup_ts, None, None, None))
        assert r_null.status_code == 202
        total_sent += 1

        # Historical query API checks + lightweight timing probe
        t0 = time.perf_counter()
        hist = client.get("/api/v1/readings/history", params={"limit": 100}).json()
        hist_ms = (time.perf_counter() - t0) * 1000.0
        assert hist["total"] == total_sent
        assert hist["storage_mode"] == "sqlite"
        assert hist["time_field"] == "received_at"
        assert hist_ms >= 0.0

        null_hist = client.get("/api/v1/readings/history", params={"device_id": "sim-null"}).json()
        assert null_hist["total"] == 1
        assert null_hist["items"][0]["data"]["pm2_5"] is None

        dup_hist = client.get("/api/v1/readings/history", params={"device_id": "sim-dup"}).json()
        assert dup_hist["total"] == 2

        # Dashboard chart helpers produce updated SQLite terminology & x-axis label
        recent = client.get("/api/v1/readings/recent", params={"limit": 50}).json()
        assert recent["storage_mode"] == "sqlite"
        series = extract_chart_series(recent)
        assert len(series) > 0
        fig = build_metric_figure(series, "pm2_5", "PM2.5 Concentration", "µg/m³")
        assert fig is not None
        assert "Persisted Telemetry History" in fig.layout.title.text
        assert "Measurement Timestamp (UTC)" in fig.layout.xaxis.title.text
        cls_fig = build_classification_figure(series)
        assert cls_fig is not None
        assert "Measurement Timestamp (UTC)" in cls_fig.layout.xaxis.title.text

        # Atomic rollback when alert persistence raises inside ingestion transaction
        before_count = app.state.telemetry_repository.count()
        with patch.object(
            app.state.alert_repository,
            "upsert_alert_in_tx",
            side_effect=sqlite3.OperationalError("simulated alert write failure"),
        ):
            fail_resp = client.post(
                "/api/v1/readings",
                json=_make_reading("sim-rollback", "2027-01-01T11:00:00Z", 350.0, 450.0, 180.0),
            )
        assert fail_resp.status_code == 500
        assert app.state.telemetry_repository.count() == before_count

    _check_sqlite_integrity(db_file)


def test_e2e_restart_recovery_alert_lifecycle_and_no_duplicates(tmp_path: Path) -> None:
    db_file = tmp_path / "restart_e2e.db"

    # Instance 1: ingest normal -> hazardous -> duplicate hazardous -> acknowledge -> second device alert
    app1 = create_app(database_path=db_file)
    with TestClient(app1) as client1:
        assert client1.post(
            "/api/v1/readings", json=_make_reading("node-a", "2027-01-01T12:00:00Z", 10.0, 18.0, 5.0)
        ).status_code == 202
        haz_a = client1.post(
            "/api/v1/readings", json=_make_reading("node-a", "2027-01-01T12:01:00Z", 320.0, 460.0, 190.0)
        )
        assert haz_a.status_code == 202
        alert_a_id = haz_a.json()["alert_evaluation"]["alert"]["alert_id"]

        # Duplicate hazardousreading suppressed (same alert ID, no duplicate open alert)
        haz_a2 = client1.post(
            "/api/v1/readings", json=_make_reading("node-a", "2027-01-01T12:01:30Z", 325.0, 465.0, 195.0)
        )
        assert haz_a2.status_code == 202
        assert haz_a2.json()["alert_evaluation"]["alert"]["alert_id"] == alert_a_id
        assert haz_a2.json()["alert_evaluation"]["action"] == "suppressed"

        # Acknowledge node-a alert
        ack_resp = client1.post(f"/api/v1/alerts/{alert_a_id}/acknowledge")
        assert ack_resp.status_code == 200
        assert ack_resp.json()["alert"]["status"] == "acknowledged"

        # Second device active (unacknowledged) alert
        haz_b = client1.post(
            "/api/v1/readings", json=_make_reading("node-b", "2027-01-01T12:02:00Z", 300.0, 420.0, 170.0)
        )
        assert haz_b.status_code == 202
        alert_b_id = haz_b.json()["alert_evaluation"]["alert"]["alert_id"]

        events_before = app1.state.alert_repository.get_events(alert_a_id)
        assert [e["event_type"] for e in events_before] == ["created", "suppressed", "acknowledged"]

    # Instance 2: restart against exact same SQLite file
    app2 = create_app(database_path=db_file)
    with TestClient(app2) as client2:
        # Telemetry survived restart
        hist = client2.get("/api/v1/readings/history").json()
        assert hist["total"] == 4

        # Open alerts restored with exact status & IDs (no duplicates created on restart)
        active = client2.get("/api/v1/alerts").json()
        assert active["storage_mode"] == "sqlite"
        by_dev = {a["device_id"]: a for a in active["alerts"]}
        assert set(by_dev.keys()) == {"node-a", "node-b"}
        assert by_dev["node-a"]["alert_id"] == alert_a_id
        assert by_dev["node-a"]["status"] == "acknowledged"
        assert by_dev["node-b"]["alert_id"] == alert_b_id
        assert by_dev["node-b"]["status"] == "active"

        # Recovery reading on node-a resolves acknowledged alert cleanly
        rec_a = client2.post(
            "/api/v1/readings", json=_make_reading("node-a", "2027-01-01T12:05:00Z", 12.0, 20.0, 6.0)
        )
        assert rec_a.status_code == 202
        assert rec_a.json()["alert_evaluation"]["action"] == "resolved"

        resolved = client2.get("/api/v1/alerts/history").json()
        assert resolved["storage_mode"] == "sqlite"
        assert resolved["count"] == 1
        assert resolved["alerts"][0]["alert_id"] == alert_a_id

        events_after = app2.state.alert_repository.get_events(alert_a_id)
        assert [e["event_type"] for e in events_after] == [
            "created",
            "suppressed",
            "acknowledged",
            "resolved",
        ]

    _check_sqlite_integrity(db_file)
