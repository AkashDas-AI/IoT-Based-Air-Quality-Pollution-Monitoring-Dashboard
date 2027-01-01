"""Unit tests for SQLite connection, PRAGMAs, and migrations (Phase 8 - Task 2).

Uses temporary paths and :memory: only — never writes to data/runtime/.

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
import pytest

from backend.app.core.config import REPO_ROOT, resolve_database_path
from backend.app.db.database import DatabaseConfig, DatabaseManager
from backend.app.db.migrations import MIGRATIONS, Migration, apply_migrations
from backend.app.main import create_app


def test_database_path_configuration_and_validation() -> None:
    assert resolve_database_path(":memory:") == ":memory:"
    rel = resolve_database_path("data/runtime/air_quality.db")
    assert isinstance(rel, Path)
    assert rel == (REPO_ROOT / "data/runtime/air_quality.db").resolve()

    abs_p = Path("C:/temp/test_air.db")
    assert resolve_database_path(abs_p) == abs_p

    with pytest.raises(ValueError):
        DatabaseConfig(database_path="   ")
    with pytest.raises(ValueError):
        DatabaseConfig(busy_timeout_ms=0)
    with pytest.raises(ValueError):
        DatabaseConfig(busy_timeout_ms=True)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        DatabaseConfig(wal_enabled="yes")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        DatabaseConfig(foreign_keys=1)  # type: ignore[arg-type]


def test_directory_creation_pragmas_and_connection_closure(tmp_path: Path) -> None:
    db_file = tmp_path / "nested" / "sub" / "air.db"
    cfg = DatabaseConfig(database_path=db_file, busy_timeout_ms=4321, wal_enabled=True, foreign_keys=True)
    mgr = DatabaseManager(cfg)

    with mgr.connect() as conn:
        assert db_file.exists()
        assert conn.execute("PRAGMA foreign_keys;").fetchone()[0] == 1
        assert conn.execute("PRAGMA busy_timeout;").fetchone()[0] == 4321
        journal = str(conn.execute("PRAGMA journal_mode;").fetchone()[0]).lower()
        assert journal == "wal"
        sync_val = conn.execute("PRAGMA synchronous;").fetchone()[0]
        assert sync_val == 1  # NORMAL

    mgr.close()
    with pytest.raises(RuntimeError):
        with mgr.connect():
            pass


def test_initial_schema_idempotent_migrations_and_constraints(tmp_path: Path) -> None:
    db_file = tmp_path / "schema_test.db"
    mgr = DatabaseManager(DatabaseConfig(database_path=db_file))
    try:
        first = apply_migrations(mgr)
        assert first == [1]

        # Re-running is idempotent
        second = apply_migrations(mgr)
        assert second == []

        with mgr.connect() as conn:
            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            assert tables == {"schema_migrations", "telemetry_readings", "alerts", "alert_events"}

            applied = conn.execute("SELECT version, name FROM schema_migrations").fetchall()
            assert len(applied) == 1
            assert applied[0]["version"] == 1
            assert applied[0]["name"] == "001_initial_schema"

        # Foreign-key enforcement on alert_events
        with pytest.raises(sqlite3.IntegrityError):
            with mgr.transaction() as conn:
                conn.execute(
                    "INSERT INTO alert_events (alert_id, device_id, event_type, previous_status, new_status, previous_severity, new_severity, pm2_5, pm10, event_timestamp, note) "
                    "VALUES ('missing', 'd1', 'created', NULL, 'active', NULL, 'low', 40.0, 60.0, '2027-01-01T09:00:00Z', 'bad')"
                )

        # Partial unique index allows only one open alert per device
        with mgr.transaction() as conn:
            conn.execute(
                "INSERT INTO alerts VALUES ('a1','d1','simulated','POLL_PM_LOW','low',1,'Moderate',45.0,60.0,'µg/m³','m','active','not_sent',0,'2027-01-01T09:00:00Z','2027-01-01T09:00:00Z',NULL,NULL,'2027-01-01T09:00:00Z')"
            )
        with pytest.raises(sqlite3.IntegrityError):
            with mgr.transaction() as conn:
                conn.execute(
                    "INSERT INTO alerts VALUES ('a2','d1','simulated','POLL_PM_HIGH','high',3,'Very Poor',150.0,180.0,'µg/m³','m','active','not_sent',0,'2027-01-01T09:00:05Z','2027-01-01T09:00:05Z',NULL,NULL,'2027-01-01T09:00:05Z')"
                )
    finally:
        mgr.close()


def test_migration_failure_rolls_back_and_surfaces_error(tmp_path: Path) -> None:
    db_file = tmp_path / "fail_mig.db"
    mgr = DatabaseManager(DatabaseConfig(database_path=db_file))
    try:
        bad_migs = MIGRATIONS + (
            Migration(
                version=2,
                name="002_broken",
                sql="CREATE TABLE should_rollback (id INTEGER PRIMARY KEY); THIS IS INVALID SQL;",
            ),
        )
        with pytest.raises(sqlite3.OperationalError):
            apply_migrations(mgr, migrations=bad_migs)

        with mgr.connect() as conn:
            versions = [r[0] for r in conn.execute("SELECT version FROM schema_migrations")]
            assert versions == [1]
            tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='should_rollback'")]
            assert tables == []
    finally:
        mgr.close()


def test_fastapi_lifespan_initializes_db_and_keeps_honest_health(tmp_path: Path) -> None:
    db_file = tmp_path / "api_life.db"
    app = create_app(database_path=db_file)
    with TestClient(app) as client:
        assert db_file.exists()
        assert isinstance(app.state.database, DatabaseManager)
        h = client.get("/api/v1/health")
        assert h.status_code == 200
        # Health MUST remain honest: CRUD persistence is NOT implemented yet
        assert h.json()["persistence_implemented"] is True
        assert h.json()["database_status"] == "sqlite_telemetry_operational_alerts_in_memory"
