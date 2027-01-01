"""Forward-only SQLite schema migration runner.

Implements the exact approved Phase 8 - Task 1 DDL documented in
``docs/SQLITE_DATABASE_ARCHITECTURE.md``.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .database import DatabaseManager


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    sql: str


INITIAL_SCHEMA_SQL = """
CREATE TABLE telemetry_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL CHECK (length(trim(device_id)) > 0),
    source_type TEXT NOT NULL CHECK (source_type IN ('simulated', 'esp32')),
    sensor_timestamp TEXT NOT NULL,
    received_at TEXT NOT NULL,
    pm1_0 REAL CHECK (pm1_0 IS NULL OR (pm1_0 >= 0.0 AND pm1_0 <= 1000.0)),
    pm2_5 REAL CHECK (pm2_5 IS NULL OR (pm2_5 >= 0.0 AND pm2_5 <= 1000.0)),
    pm10 REAL CHECK (pm10 IS NULL OR (pm10 >= 0.0 AND pm10 <= 1000.0)),
    mq135_signal REAL CHECK (mq135_signal IS NULL OR mq135_signal >= 0.0),
    mq2_signal REAL CHECK (mq2_signal IS NULL OR mq2_signal >= 0.0),
    temperature REAL CHECK (temperature IS NULL OR (temperature >= -40.0 AND temperature <= 80.0)),
    humidity REAL CHECK (humidity IS NULL OR (humidity >= 0.0 AND humidity <= 100.0)),
    classification_status TEXT NOT NULL,
    classification_type TEXT NOT NULL,
    classification_category TEXT,
    classification_severity_rank INTEGER,
    classification_basis TEXT NOT NULL,
    classification_message TEXT NOT NULL,
    official_aqi_available INTEGER NOT NULL DEFAULT 0 CHECK (official_aqi_available IN (0, 1)),
    official_aqi_status TEXT NOT NULL,
    official_aqi_reason TEXT NOT NULL,
    idempotency_key TEXT UNIQUE
);

CREATE INDEX idx_telemetry_received_id
    ON telemetry_readings(received_at DESC, id DESC);
CREATE INDEX idx_telemetry_device_received_id
    ON telemetry_readings(device_id, received_at DESC, id DESC);
CREATE INDEX idx_telemetry_source_type
    ON telemetry_readings(source_type, received_at DESC);

CREATE TABLE alerts (
    alert_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL CHECK (length(trim(device_id)) > 0),
    source_type TEXT NOT NULL CHECK (source_type IN ('simulated', 'esp32')),
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    severity_rank INTEGER NOT NULL CHECK (severity_rank BETWEEN 1 AND 4),
    pollution_category TEXT NOT NULL CHECK (pollution_category IN ('Moderate', 'Poor', 'Very Poor', 'Hazardous')),
    trigger_pm2_5 REAL CHECK (trigger_pm2_5 IS NULL OR (trigger_pm2_5 >= 0.0 AND trigger_pm2_5 <= 1000.0)),
    trigger_pm10 REAL CHECK (trigger_pm10 IS NULL OR (trigger_pm10 >= 0.0 AND trigger_pm10 <= 1000.0)),
    unit TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'acknowledged', 'resolved')),
    notification_status TEXT NOT NULL DEFAULT 'not_sent' CHECK (notification_status IN ('not_sent', 'sent', 'failed')),
    suppression_count INTEGER NOT NULL DEFAULT 0 CHECK (suppression_count >= 0),
    triggered_at TEXT NOT NULL,
    last_observed_at TEXT NOT NULL,
    acknowledged_at TEXT,
    resolved_at TEXT,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX idx_alerts_one_open_per_device
    ON alerts(device_id) WHERE status IN ('active', 'acknowledged');
CREATE INDEX idx_alerts_status_triggered
    ON alerts(status, triggered_at DESC);
CREATE INDEX idx_alerts_device_status
    ON alerts(device_id, status, triggered_at DESC);
CREATE INDEX idx_alerts_resolved_at
    ON alerts(resolved_at ASC) WHERE status = 'resolved';

CREATE TABLE alert_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id TEXT NOT NULL REFERENCES alerts(alert_id) ON DELETE CASCADE,
    device_id TEXT NOT NULL CHECK (length(trim(device_id)) > 0),
    event_type TEXT NOT NULL CHECK (event_type IN ('created', 'suppressed', 'escalated', 'updated_deescalated', 'acknowledged', 'resolved')),
    previous_status TEXT,
    new_status TEXT NOT NULL CHECK (new_status IN ('active', 'acknowledged', 'resolved')),
    previous_severity TEXT,
    new_severity TEXT NOT NULL CHECK (new_severity IN ('low', 'medium', 'high', 'critical')),
    pm2_5 REAL,
    pm10 REAL,
    event_timestamp TEXT NOT NULL,
    note TEXT
);

CREATE INDEX idx_alert_events_alert_time
    ON alert_events(alert_id, event_timestamp ASC, event_id ASC);
CREATE INDEX idx_alert_events_device_time
    ON alert_events(device_id, event_timestamp DESC, event_id DESC);
"""

MIGRATIONS: tuple[Migration, ...] = (
    Migration(version=1, name="001_initial_schema", sql=INITIAL_SCHEMA_SQL),
)

_CREATE_TRACKING_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);
"""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _execute_statements(conn, sql_script: str) -> None:
    """Execute individual SQL statements inside an active transaction."""
    for chunk in sql_script.split(";"):
        stmt = chunk.strip()
        if stmt:
            conn.execute(stmt)


def apply_migrations(
    manager: DatabaseManager,
    migrations: tuple[Migration, ...] = MIGRATIONS,
) -> list[int]:
    """Ensure tracking table exists and apply pending migrations deterministically."""
    with manager.transaction() as conn:
        conn.execute(_CREATE_TRACKING_TABLE_SQL)
        rows = conn.execute("SELECT version FROM schema_migrations").fetchall()
        applied_versions = {int(r["version"]) for r in rows}

    newly_applied: list[int] = []
    for migration in sorted(migrations, key=lambda m: m.version):
        if migration.version in applied_versions:
            continue
        with manager.transaction() as conn:
            _execute_statements(conn, migration.sql)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (migration.version, migration.name, _utc_now_iso()),
            )
        newly_applied.append(migration.version)
    return newly_applied
