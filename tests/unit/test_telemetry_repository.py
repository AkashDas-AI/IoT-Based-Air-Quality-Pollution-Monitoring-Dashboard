"""Unit tests for SQLite TelemetryRepository (Phase 8 - Task 3).

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
from typing import Any

import pytest

from backend.app.db.database import DatabaseConfig, DatabaseManager
from backend.app.db.migrations import apply_migrations
from backend.app.db.telemetry_repository import TelemetryRepository


def _sample(
    device_id: str = "sim-1",
    source_type: str = "simulated",
    sensor_ts: str = "2027-01-01T09:00:00Z",
    received_at: str = "2027-01-01T09:00:00Z",
    pm2_5: float | None = 15.0,
) -> dict[str, Any]:
    return {
        "data": {
            "device_id": device_id,
            "source_type": source_type,
            "timestamp": sensor_ts,
            "pm1_0": 8.0 if pm2_5 is not None else None,
            "pm2_5": pm2_5,
            "pm10": 25.0 if pm2_5 is not None else None,
            "mq135_signal": 120.0,
            "mq2_signal": 90.0,
            "temperature": 25.0,
            "humidity": 55.0,
        },
        "received_at": received_at,
        "pollution_classification": {
            "status": "classified" if pm2_5 is not None else "insufficient_data",
            "classification_type": "project_defined_educational",
            "category": "Good" if pm2_5 is not None else None,
            "severity_rank": 1 if pm2_5 is not None else None,
            "basis": "worst_of_pm2_5_and_pm10" if pm2_5 is not None else "no_valid_pm_data",
            "message": "Test classification message.",
        },
        "official_aqi_readiness": {
            "status": "insufficient_data_completeness",
            "official_aqi_available": False,
            "reason": "Instantaneous reading.",
        },
    }


def _repo(tmp_path: Path, name: str = "repo.db") -> tuple[DatabaseManager, TelemetryRepository]:
    mgr = DatabaseManager(DatabaseConfig(database_path=tmp_path / name))
    apply_migrations(mgr)
    return mgr, TelemetryRepository(mgr)


def test_empty_db_insert_latest_recent_and_device_separation(tmp_path: Path) -> None:
    mgr, repo = _repo(tmp_path)
    try:
        assert repo.get_latest() is None
        assert repo.get_recent() == []
        assert repo.count() == 0

        repo.insert(**_sample("dev-a", received_at="2027-01-01T09:00:01Z", pm2_5=10.0))
        repo.insert(**_sample("dev-b", source_type="esp32", received_at="2027-01-01T09:00:02Z", pm2_5=42.0))
        repo.insert(**_sample("dev-a", received_at="2027-01-01T09:00:03Z", pm2_5=20.0))

        assert repo.count() == 3
        assert repo.count("dev-a") == 2
        assert repo.count("dev-b") == 1

        lat = repo.get_latest()
        assert lat is not None and lat.data["device_id"] == "dev-a" and lat.data["pm2_5"] == 20.0

        lat_b = repo.get_latest("dev-b")
        assert lat_b is not None and lat_b.data["source_type"] == "esp32" and lat_b.data["pm2_5"] == 42.0

        rec = repo.get_recent(limit=2)
        assert [r.received_at for r in rec] == ["2027-01-01T09:00:02Z", "2027-01-01T09:00:03Z"]
    finally:
        mgr.close()


def test_null_preservation_duplicate_timestamps_and_parameterized_safety(tmp_path: Path) -> None:
    mgr, repo = _repo(tmp_path)
    try:
        # Same (device_id, sensor_timestamp) is allowed and both preserved
        repo.insert(**_sample("sim-1", sensor_ts="2027-01-01T09:00:00Z", received_at="2027-01-01T09:00:00Z", pm2_5=11.0))
        repo.insert(**_sample("sim-1", sensor_ts="2027-01-01T09:00:00Z", received_at="2027-01-01T09:00:00Z", pm2_5=None))
        assert repo.count("sim-1") == 2

        latest = repo.get_latest("sim-1")
        assert latest is not None
        assert latest.data["pm1_0"] is None
        assert latest.data["pm2_5"] is None
        assert latest.data["pm10"] is None

        # Parameterized query handles hostile device_id string safely
        evil_id = "sim-1' OR '1'='1"
        assert repo.get_latest(evil_id) is None
        assert repo.count() == 2
    finally:
        mgr.close()


def test_invalid_insert_rolls_back_atomically(tmp_path: Path) -> None:
    mgr, repo = _repo(tmp_path)
    try:
        bad = _sample("sim-1", pm2_5=-99.0)  # Violates SQL CHECK constraint
        with pytest.raises(sqlite3.IntegrityError):
            repo.insert(**bad)
        assert repo.count() == 0
    finally:
        mgr.close()
