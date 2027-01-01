"""Integration & repository tests for GET /api/v1/readings/history (Phase 8 - Task 5).

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from backend.app.db.database import DatabaseConfig, DatabaseManager
from backend.app.db.migrations import apply_migrations
from backend.app.db.telemetry_repository import TelemetryRepository
from backend.app.main import create_app


def _sample(device_id: str, received_at: str, pm2_5: float | None = 15.0) -> dict:
    return {
        "data": {
            "device_id": device_id,
            "source_type": "simulated",
            "timestamp": received_at,
            "pm1_0": 5.0 if pm2_5 is not None else None,
            "pm2_5": pm2_5,
            "pm10": 25.0 if pm2_5 is not None else None,
            "mq135_signal": 110.0,
            "mq2_signal": 80.0,
            "temperature": 24.0,
            "humidity": 52.0,
        },
        "received_at": received_at,
        "pollution_classification": {
            "status": "classified" if pm2_5 is not None else "insufficient_data",
            "classification_type": "project_defined_educational",
            "category": "Good" if pm2_5 is not None else None,
            "severity_rank": 1 if pm2_5 is not None else None,
            "basis": "worst_of_pm2_5_and_pm10" if pm2_5 is not None else "no_valid_pm_data",
            "message": "ok",
        },
        "official_aqi_readiness": {
            "status": "insufficient_data_completeness",
            "official_aqi_available": False,
            "reason": "instantaneous",
        },
    }


def test_repository_history_filtering_pagination_and_validation(tmp_path: Path) -> None:
    mgr = DatabaseManager(DatabaseConfig(database_path=tmp_path / "hist.db"))
    apply_migrations(mgr)
    repo = TelemetryRepository(mgr)
    try:
        items, total = repo.get_history()
        assert items == [] and total == 0

        repo.insert(**_sample("dev-a", "2027-01-01T09:00:00Z", 10.0))
        repo.insert(**_sample("dev-b", "2027-01-01T09:00:00Z", 20.0))  # identical timestamp
        repo.insert(**_sample("dev-a", "2027-01-01T09:01:00Z", None))
        repo.insert(**_sample("dev-a", "2027-01-01T09:02:00Z", 30.0))

        # Inclusive start/end filter + deterministic tie-break
        page1, total_all = repo.get_history(
            start_time="2027-01-01T09:00:00Z",
            end_time="2027-01-01T09:01:00Z",
            limit=2,
            offset=0,
        )
        assert total_all == 3
        assert [r.data["pm2_5"] for r in page1] == [10.0, 20.0]

        page2, _ = repo.get_history(
            start_time="2027-01-01T09:00:00Z",
            end_time="2027-01-01T09:01:00Z",
            limit=2,
            offset=2,
        )
        assert len(page2) == 1 and page2[0].data["pm2_5"] is None

        # Device filter
        dev_a, total_a = repo.get_history(device_id="dev-a")
        assert total_a == 3
        assert [r.data["pm2_5"] for r in dev_a] == [10.0, None, 30.0]

        with pytest.raises(ValueError):
            repo.get_history(limit=0)
        with pytest.raises(ValueError):
            repo.get_history(limit=501)
        with pytest.raises(ValueError):
            repo.get_history(offset=-1)
    finally:
        mgr.close()


def test_history_api_pagination_validation_and_db_error(tmp_path: Path) -> None:
    db_file = tmp_path / "hist_api.db"
    app = create_app(database_path=db_file)
    with TestClient(app) as client:
        # Empty DB
        empty = client.get("/api/v1/readings/history")
        assert empty.status_code == 200
        assert empty.json()["items"] == []
        assert empty.json()["total"] == 0
        assert empty.json()["has_more"] is False
        assert empty.json()["storage_mode"] == "sqlite"

        # Invalid query parameters
        assert client.get("/api/v1/readings/history", params={"limit": 0}).status_code == 422
        assert client.get("/api/v1/readings/history", params={"limit": 501}).status_code == 422
        assert client.get("/api/v1/readings/history", params={"offset": -1}).status_code == 422
        assert client.get("/api/v1/readings/history", params={"start_time": "2027-01-01T09:00:00"}).status_code == 422
        assert client.get("/api/v1/readings/history", params={"start_time": "2027-01-01T14:30:00+05:30"}).status_code == 422
        assert (
            client.get(
                "/api/v1/readings/history",
                params={"start_time": "2027-01-01T10:00:00Z", "end_time": "2027-01-01T09:00:00Z"},
            ).status_code
            == 422
        )

        # Populate via repository with controlled UTC timestamps
        repo = app.state.telemetry_repository
        repo.insert(**_sample("sim-1", "2027-01-01T09:00:00Z", 12.0))
        repo.insert(**_sample("sim-1", "2027-01-01T09:05:00Z", 24.0))
        repo.insert(**_sample("sim-2", "2027-01-01T09:10:00Z", 36.0))

        p1 = client.get("/api/v1/readings/history", params={"limit": 2, "offset": 0}).json()
        assert p1["count"] == 2
        assert p1["total"] == 3
        assert p1["has_more"] is True
        assert p1["ordering"] == "oldest_to_newest"
        assert p1["time_field"] == "received_at"

        p2 = client.get("/api/v1/readings/history", params={"limit": 2, "offset": 2}).json()
        assert p2["count"] == 1
        assert p2["has_more"] is False
        assert p2["items"][0]["data"]["device_id"] == "sim-2"

        # Valid time filter using +00:00 offset normalized to Z
        filt = client.get(
            "/api/v1/readings/history",
            params={"start_time": "2027-01-01T09:05:00+00:00", "end_time": "2027-01-01T09:10:00Z"},
        ).json()
        assert filt["total"] == 2
        assert filt["start_time"] == "2027-01-01T09:05:00Z"

        # Existing latest & recent remain compatible
        assert client.get("/api/v1/readings/latest").json()["found"] is True
        assert client.get("/api/v1/readings/recent", params={"limit": 2}).json()["count"] == 2

        # DB failure returns 500 without leaking SQL details
        with patch.object(repo, "get_history", side_effect=sqlite3.OperationalError("secret sql error")):
            r_err = client.get("/api/v1/readings/history")
        assert r_err.status_code == 500
        assert "secret sql error" not in r_err.text


def test_ingestion_validation_rejects_bad_payloads_without_persisting(tmp_path: Path) -> None:
    """Verify API ingestion rejects invalid/non-finite telemetry before SQLite write."""
    app = create_app(database_path=tmp_path / "val_audit.db")
    with TestClient(app) as client:
        # 1. Non-finite JSON constants rejected with 400 before validation
        for bad_const in ("NaN", "Infinity", "-Infinity"):
            raw = (
                '{"device_id":"sim-v","source_type":"simulated",'
                '"timestamp":"2027-01-01T08:00:00Z","pm2_5":' + bad_const + "}"
            )
            resp = client.post(
                "/api/v1/readings",
                content=raw,
                headers={"Content-Type": "application/json"},
            )
            assert resp.status_code == 400, bad_const

        base = {
            "device_id": "sim-v",
            "source_type": "simulated",
            "timestamp": "2027-01-01T08:00:00Z",
            "pm1_0": 10.0,
            "pm2_5": 15.0,
            "pm10": 25.0,
            "mq135_signal": 120.0,
            "mq2_signal": 80.0,
            "temperature": 24.0,
            "humidity": 50.0,
        }
        invalid_cases = [
            {"pm2_5": "bad-number"},
            {"temperature": True},
            {"pm1_0": -0.1},
            {"pm2_5": -1.0},
            {"pm10": -5.0},
            {"mq135_signal": -1.0},
            {"mq2_signal": -0.5},
            {"temperature": -40.1},
            {"temperature": 80.1},
            {"humidity": -0.1},
            {"humidity": 100.0},
            {"timestamp": "2027-01-01T08:00:00"},
            {"timestamp": "2027-01-01T13:30:00+05:30"},
            {"timestamp": "not-a-timestamp"},
            {"source_type": "mqtt"},
        ]
        for patch_fields in invalid_cases:
            payload = {**base, **patch_fields}
            resp = client.post("/api/v1/readings", json=payload)
            assert resp.status_code == 422, patch_fields

        # Zero rows persisted after all rejected payloads
        assert app.state.telemetry_repository.count() == 0

        # Valid payload with omitted/NULL optional measurements persists cleanly
        nullable_payload = {
            "device_id": "sim-v",
            "source_type": "simulated",
            "timestamp": "2027-01-01T08:00:00Z",
            "pm2_5": None,
            "temperature": None,
        }
        ok = client.post("/api/v1/readings", json=nullable_payload)
        assert ok.status_code == 202
        hist = client.get("/api/v1/readings/history").json()
        assert hist["total"] == 1
        row = hist["items"][0]["data"]
        assert row["pm1_0"] is None
        assert row["pm2_5"] is None
        assert row["pm10"] is None
        assert row["mq135_signal"] is None
        assert row["mq2_signal"] is None
        assert row["temperature"] is None
        assert row["humidity"] is None
