"""Phase 9 - Task 6: End-to-End Reporting Workflow Verification.

Exercises: Simulator -> FastAPI ingestion -> SQLite persistence -> CSV/TXT report
generation -> Report API endpoints -> DashboardApiClient -> SQLite 1:1 accuracy
and integrity checks using temporary SQLite databases exclusively.

Project Author: Akash Das
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
import sqlite3
import time

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.services.report_generator import CSV_COLUMNS, iter_telemetry_csv_chunks
from dashboard.config import DashboardConfig
from dashboard.services.api_client import DashboardApiClient
from simulator import SimulatorConfig, TelemetryAssembler


def _sqlite_integrity_check(db_path: Path) -> None:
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


def test_e2e_simulator_sqlite_csv_txt_and_dashboard_client(tmp_path: Path) -> None:
    db_file = tmp_path / "phase9_e2e.db"
    app = create_app(database_path=db_file)
    with TestClient(app) as test_client:
        # 1. Verify WAL & FK active on isolated test DB
        with app.state.database.connect() as conn:
            assert conn.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
            assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

        # 2. Ingest simulator scenarios (normal, moderate, hazardous)
        submitted = 0
        for idx, scenario in enumerate(("normal", "moderate", "hazardous")):
            asm = TelemetryAssembler(
                SimulatorConfig(
                    scenario=scenario,
                    device_id=f"sim-{scenario}",
                    seed=100 + idx,
                )
            )
            for _ in range(3):
                payload = asm.next_record().to_dict()
                resp = test_client.post("/api/v1/readings", json=payload)
                assert resp.status_code == 202, resp.text
                submitted += 1

        # 3. Duplicate sensor_timestamp + partial NULL + formula-like device_id
        dup_ts = "2027-01-01T10:00:00.250Z"
        for payload in (
            {
                "device_id": "sim-dup",
                "source_type": "simulated",
                "timestamp": dup_ts,
                "pm1_0": 5.0,
                "pm2_5": 10.0,
                "pm10": 20.0,
                "mq135_signal": 110.0,
                "mq2_signal": 75.0,
                "temperature": 22.5,
                "humidity": 48.0,
            },
            {
                "device_id": "sim-dup",
                "source_type": "simulated",
                "timestamp": dup_ts,
                "pm1_0": None,
                "pm2_5": None,
                "pm10": None,
                "mq135_signal": None,
                "mq2_signal": None,
                "temperature": 24.5,
                "humidity": None,
            },
            {
                "device_id": "=SUM(1,2)",
                "source_type": "simulated",
                "timestamp": "2027-01-01T10:01:00Z",
                "pm1_0": 150.0,
                "pm2_5": 320.0,
                "pm10": 450.0,
                "mq135_signal": 350.0,
                "mq2_signal": 210.0,
                "temperature": -3.5,
                "humidity": 55.0,
            },
        ):
            r = test_client.post("/api/v1/readings", json=payload)
            assert r.status_code == 202, r.text
            submitted += 1

        # Acknowledge hazardous alert for sim-hazardous so lifecycle events span created/suppressed/acknowledged
        active_alerts = test_client.get("/api/v1/alerts", params={"device_id": "sim-hazardous"}).json()["alerts"]
        assert len(active_alerts) == 1
        ack_id = active_alerts[0]["alert_id"]
        assert test_client.post(f"/api/v1/alerts/{ack_id}/acknowledge").status_code == 200

        # 4. Query SQLite directly as independent ground truth
        conn = sqlite3.connect(str(db_file))
        conn.row_factory = sqlite3.Row
        try:
            db_rows = conn.execute(
                "SELECT * FROM telemetry_readings ORDER BY received_at ASC, id ASC"
            ).fetchall()
            db_alerts = conn.execute("SELECT * FROM alerts").fetchall()
            db_events = conn.execute("SELECT * FROM alert_events").fetchall()
        finally:
            conn.close()

        assert len(db_rows) == submitted
        expected_alert_count = len(db_alerts)
        assert expected_alert_count >= 2  # at least sim-hazardous + =SUM(1,2)

        # 5. Verify CSV 1:1 against SQLite via real DashboardApiClient (using TestClient as httpx client)
        dash_client = DashboardApiClient(
            config=DashboardConfig(api_base_url="http://testserver"),
            client=test_client,
        )
        t0 = time.perf_counter()
        csv_dl = dash_client.download_telemetry_csv()
        csv_ms = (time.perf_counter() - t0) * 1000.0
        assert csv_ms >= 0.0
        assert csv_dl.media_type == "text/csv"
        assert csv_dl.record_count == submitted
        assert csv_dl.time_field == "received_at"

        parsed = list(csv.reader(io.StringIO(csv_dl.content.decode("utf-8"))))
        assert parsed[0] == list(CSV_COLUMNS)
        assert len(parsed) == submitted + 1

        for csv_row, db_row in zip(parsed[1:], db_rows):
            assert int(csv_row[0]) == int(db_row["id"])
            expected_dev = f"'{db_row['device_id']}" if db_row["device_id"].startswith("=") else db_row["device_id"]
            assert csv_row[1] == expected_dev
            assert csv_row[3] == db_row["sensor_timestamp"]
            assert csv_row[4] == db_row["received_at"]
            # Check NULL preserved as empty string
            for csv_idx, col in ((5, "pm1_0"), (6, "pm2_5"), (7, "pm10"), (10, "temperature"), (11, "humidity")):
                if db_row[col] is None:
                    assert csv_row[csv_idx] == ""
                else:
                    assert float(csv_row[csv_idx]) == float(db_row[col])
            assert csv_row[15] == "false"

        # 6. Verify TXT statistics independently recalculated from SQLite
        t1 = time.perf_counter()
        txt_dl = dash_client.download_summary_txt()
        txt_ms = (time.perf_counter() - t1) * 1000.0
        assert txt_ms >= 0.0
        assert txt_dl.media_type == "text/plain"
        assert txt_dl.record_count == submitted
        txt = txt_dl.content.decode("utf-8")

        valid_pm25 = [float(r["pm2_5"]) for r in db_rows if r["pm2_5"] is not None]
        pm25_min = f"{min(valid_pm25):.2f}"
        pm25_max = f"{max(valid_pm25):.2f}"
        pm25_avg = f"{(sum(valid_pm25) / len(valid_pm25)):.2f}"
        assert f"Telemetry Records:         {submitted}" in txt
        assert pm25_min in txt and pm25_max in txt and pm25_avg in txt
        assert "Official CPCB AQI: UNAVAILABLE" in txt
        assert f"Distinct Alerts Total:     {expected_alert_count}" in txt
        assert "acknowledged              1" in txt
        assert len(db_events) > expected_alert_count  # proves events > distinct alerts (no double-count)

        # 7. Verify early iterator closure (simulated client disconnect) releases SQLite cleanly
        stream = iter_telemetry_csv_chunks(app.state.telemetry_repository)
        first_chunk = next(stream)
        assert b"reading_id,device_id" in first_chunk
        stream.close()  # closes generator & SQLite read connection in finally

        # DB remains writable immediately after early stream close
        post_close = test_client.post(
            "/api/v1/readings",
            json={
                "device_id": "sim-post-close",
                "source_type": "simulated",
                "timestamp": "2027-01-01T10:10:00Z",
                "pm1_0": 5.0,
                "pm2_5": 10.0,
                "pm10": 15.0,
                "mq135_signal": 90.0,
                "mq2_signal": 60.0,
                "temperature": 23.0,
                "humidity": 50.0,
            },
        )
        assert post_close.status_code == 202

        # 8. Filter by individual device & empty device
        dup_csv = dash_client.download_telemetry_csv(device_id="sim-dup")
        assert dup_csv.record_count == 2
        empty_csv = dash_client.download_telemetry_csv(device_id="does-not-exist")
        assert empty_csv.record_count == 0
        assert len(list(csv.reader(io.StringIO(empty_csv.content.decode("utf-8"))))) == 1

    _sqlite_integrity_check(db_file)
