"""Integration tests for FastAPI CSV and TXT report download endpoints (Phase 9 - Task 4).

Uses temporary SQLite databases exclusively; never touches data/runtime/.

Project Author: Akash Das
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from backend.app.main import create_app
from backend.app.services.report_generator import CSV_COLUMNS


def _insert_sample(
    app,
    *,
    device_id: str = "sim-alpha",
    source_type: str = "simulated",
    sensor_timestamp: str = "2027-01-01T08:00:00Z",
    received_at: str = "2027-01-01T08:00:05Z",
    pm2_5: float | None = 18.5,
    pm10: float | None = 30.0,
    temperature: float | None = -2.5,
) -> None:
    app.state.telemetry_repository.insert(
        data={
            "device_id": device_id,
            "source_type": source_type,
            "timestamp": sensor_timestamp,
            "pm1_0": 10.0 if pm2_5 is not None else None,
            "pm2_5": pm2_5,
            "pm10": pm10,
            "mq135_signal": 120.0,
            "mq2_signal": 80.0,
            "temperature": temperature,
            "humidity": 52.0,
        },
        received_at=received_at,
        pollution_classification={
            "status": "classified" if pm2_5 is not None else "insufficient_data",
            "classification_type": "project_defined_educational",
            "category": "Hazardous" if (pm2_5 is not None and pm2_5 >= 250) else ("Good" if pm2_5 is not None else None),
            "severity_rank": 5 if (pm2_5 is not None and pm2_5 >= 250) else (1 if pm2_5 is not None else None),
            "basis": "worst_of_pm2_5_and_pm10" if pm2_5 is not None else "no_valid_pm_data",
            "message": "ok",
        },
        official_aqi_readiness={
            "status": "insufficient_data_completeness",
            "official_aqi_available": False,
            "reason": "instantaneous",
        },
    )


def test_empty_csv_and_txt_responses_and_headers(tmp_path: Path) -> None:
    app = create_app(database_path=tmp_path / "reports_empty.db")
    with TestClient(app) as client:
        csv_resp = client.get("/api/v1/reports/telemetry.csv")
        assert csv_resp.status_code == 200
        assert csv_resp.headers["content-type"] == "text/csv; charset=utf-8"
        assert csv_resp.headers["x-content-type-options"] == "nosniff"
        assert csv_resp.headers["x-report-time-field"] == "received_at"
        assert csv_resp.headers["x-report-record-count"] == "0"
        assert csv_resp.headers["content-disposition"].startswith('attachment; filename="air_quality_telemetry_all_')
        assert csv_resp.headers["content-disposition"].endswith('.csv"')

        rows = list(csv.reader(io.StringIO(csv_resp.text)))
        assert rows == [list(CSV_COLUMNS)]

        txt_resp = client.get("/api/v1/reports/summary.txt")
        assert txt_resp.status_code == 200
        assert txt_resp.headers["content-type"] == "text/plain; charset=utf-8"
        assert txt_resp.headers["x-content-type-options"] == "nosniff"
        assert txt_resp.headers["x-report-time-field"] == "received_at"
        assert txt_resp.headers["x-report-record-count"] == "0"
        assert txt_resp.headers["content-disposition"].endswith('.txt"')
        assert txt_resp.text.endswith("\n")
        assert "Akash Das" in txt_resp.text
        assert "No telemetry records matched the selected filters." in txt_resp.text
        assert "Official CPCB AQI: UNAVAILABLE" in txt_resp.text


def test_csv_and_txt_filtering_formula_protection_and_existing_routes(tmp_path: Path) -> None:
    app = create_app(database_path=tmp_path / "reports_data.db")
    with TestClient(app) as client:
        _insert_sample(app, device_id="dev-a", received_at="2027-01-01T09:00:00Z", pm2_5=15.0, temperature=-2.5)
        _insert_sample(app, device_id="=SUM(1,1)", received_at="2027-01-01T09:05:00Z", pm2_5=320.0, pm10=450.0)
        _insert_sample(app, device_id="dev-a", received_at="2027-01-01T09:10:00Z", pm2_5=None, pm10=None)

        # Also create one real alert via ingestion endpoint
        haz = client.post(
            "/api/v1/readings",
            json={
                "device_id": "dev-alert",
                "source_type": "simulated",
                "timestamp": "2027-01-01T09:15:00Z",
                "pm1_0": 150.0,
                "pm2_5": 320.0,
                "pm10": 450.0,
                "mq135_signal": 300.0,
                "mq2_signal": 200.0,
                "temperature": 25.0,
                "humidity": 50.0,
            },
        )
        assert haz.status_code == 202

        # Inclusive window filter covering first 2 rows
        csv_filt = client.get(
            "/api/v1/reports/telemetry.csv",
            params={"start_time": "2027-01-01T09:00:00+00:00", "end_time": "2027-01-01T09:05:00Z"},
        )
        assert csv_filt.status_code == 200
        assert csv_filt.headers["x-report-record-count"] == "2"
        rows = list(csv.reader(io.StringIO(csv_filt.text)))
        assert len(rows) == 3
        assert rows[1][1] == "dev-a"
        assert rows[1][10] == "-2.5"  # legitimate negative numeric untouched
        assert rows[2][1] == "'=SUM(1,1)"  # formula-injection neutralized over HTTP

        # Device filter + sanitized filename
        csv_dev = client.get("/api/v1/reports/telemetry.csv", params={"device_id": "=SUM(1,1)"})
        assert csv_dev.status_code == 200
        cd = csv_dev.headers["content-disposition"]
        fname = cd.split('filename="', 1)[1].rstrip('"')
        assert ".." not in fname and "/" not in fname and "\\" not in fname and "=" not in fname
        assert fname.startswith("air_quality_telemetry_SUM_1_1_")

        # TXT summary reflects classification & alert totals
        txt_all = client.get("/api/v1/reports/summary.txt")
        assert txt_all.status_code == 200
        assert txt_all.headers["x-report-record-count"] == "4"
        assert "Persisted=3, Derived=0, Unavailable=1" in txt_all.text
        assert "Distinct Alerts Total:     1" in txt_all.text
        assert "active                    1" in txt_all.text

        # Existing endpoints remain healthy & compatible
        assert client.get("/api/v1/health").json()["database_status"] == "sqlite_operational"
        assert client.get("/api/v1/readings/history").json()["total"] == 4
        assert client.get("/api/v1/alerts").json()["count"] == 1


def test_report_validation_422_limit_413_and_safe_500(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = create_app(database_path=tmp_path / "reports_errors.db")
    with TestClient(app) as client:
        for i in range(3):
            _insert_sample(app, received_at=f"2027-01-01T08:0{i}:00Z")

        # 422 validation errors
        for ep in ("/api/v1/reports/telemetry.csv", "/api/v1/reports/summary.txt"):
            assert client.get(ep, params={"start_time": "2027-01-01T08:00:00"}).status_code == 422
            assert client.get(ep, params={"start_time": "2027-01-01T13:30:00+05:30"}).status_code == 422
            assert client.get(ep, params={"start_time": "not-a-timestamp"}).status_code == 422
            assert client.get(ep, params={"device_id": "   "}).status_code == 422
            assert (
                client.get(
                    ep,
                    params={"start_time": "2027-01-01T10:00:00Z", "end_time": "2027-01-01T09:00:00Z"},
                ).status_code
                == 422
            )

        # 413 oversized export rejected before headers/stream begin
        monkeypatch.setenv("MAX_REPORT_ROWS", "2")
        for ep in ("/api/v1/reports/telemetry.csv", "/api/v1/reports/summary.txt"):
            over = client.get(ep)
            assert over.status_code == 413
            body = over.json()
            assert body["row_count"] == 3
            assert body["max_rows"] == 2

        monkeypatch.delenv("MAX_REPORT_ROWS", raising=False)

        # 500 database failure hides SQL details and filesystem paths
        with patch.object(
            app.state.telemetry_repository,
            "count_for_export",
            side_effect=sqlite3.OperationalError("secret C:/db/path SELECT * FROM secret"),
        ):
            r_csv = client.get("/api/v1/reports/telemetry.csv")
            assert r_csv.status_code == 500
            assert "secret" not in r_csv.text
            assert "SELECT" not in r_csv.text

        with patch.object(
            app.state.telemetry_repository,
            "get_summary_stats",
            side_effect=sqlite3.OperationalError("secret C:/db/path SELECT * FROM secret"),
        ):
            r_txt = client.get("/api/v1/reports/summary.txt")
            assert r_txt.status_code == 500
            assert "secret" not in r_txt.text
            assert "SELECT" not in r_txt.text
