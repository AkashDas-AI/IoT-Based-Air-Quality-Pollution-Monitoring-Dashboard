"""SQLite repository for persistent telemetry readings (Phase 8 - Task 3).

Uses parameterized SQL exclusively via ``DatabaseManager``. Preserves SQL NULL
for missing sensor measurements and never enforces uniqueness on
``(device_id, sensor_timestamp)``.

Note: Alert persistence is NOT implemented yet (deferred to Phase 8 - Task 4).

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
import copy
import sqlite3
from typing import Any

from ..services.aqi_readiness import REQUIRED_AVERAGING_PERIODS
from ..services.telemetry_store import StoredTelemetryRecord
from .database import DatabaseManager

STORAGE_MODE_SQLITE = "sqlite"
STORAGE_STATUS_PERSISTED_SQLITE = "persisted_sqlite"


def _row_to_snapshot(row: sqlite3.Row) -> StoredTelemetryRecord:
    """Reconstruct a ``StoredTelemetryRecord`` preserving exact NULL semantics."""
    pm2_5 = row["pm2_5"]
    pm10 = row["pm10"]
    cls_status = row["classification_status"]
    cls_type = row["classification_type"]
    cls_cat = row["classification_category"]
    cls_rank = row["classification_severity_rank"]
    cls_basis = row["classification_basis"]
    cls_msg = row["classification_message"]

    aqi_avail = bool(row["official_aqi_available"])
    aqi_status = row["official_aqi_status"]
    aqi_reason = row["official_aqi_reason"]

    data: dict[str, Any] = {
        "device_id": row["device_id"],
        "source_type": row["source_type"],
        "timestamp": row["sensor_timestamp"],
        "pm1_0": row["pm1_0"],
        "pm2_5": pm2_5,
        "pm10": pm10,
        "mq135_signal": row["mq135_signal"],
        "mq2_signal": row["mq2_signal"],
        "temperature": row["temperature"],
        "humidity": row["humidity"],
    }

    present_pm = sorted(k for k in ("pm2_5", "pm10") if data[k] is not None)
    pollution_classification: dict[str, Any] = {
        "status": cls_status,
        "classification_type": cls_type,
        "official_aqi_status": "unavailable" if not aqi_avail else "available",
        "category": cls_cat,
        "severity_rank": cls_rank,
        "pm2_5": pm2_5,
        "pm10": pm10,
        "unit": "µg/m³",
        "basis": cls_basis,
        "evaluated_at": row["received_at"],
        "message": cls_msg,
    }

    official_aqi_readiness: dict[str, Any] = {
        "status": aqi_status,
        "official_aqi_available": aqi_avail,
        "qualifying_pollutants": [],
        "insufficient_pollutants": present_pm,
        "missing_pollutants": [p for p in REQUIRED_AVERAGING_PERIODS if p not in present_pm],
        "required_averaging_periods": dict(REQUIRED_AVERAGING_PERIODS),
        "data_completeness": {p: 0.0 for p in present_pm},
        "reason": aqi_reason,
        "evaluated_at": row["received_at"],
    }

    return StoredTelemetryRecord(
        data=data,
        received_at=row["received_at"],
        pollution_classification=pollution_classification,
        official_aqi_readiness=official_aqi_readiness,
    )


class TelemetryRepository:
    """SQLite-backed CRUD repository for accepted telemetry records."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    def ping(self) -> bool:
        """Return True if the SQLite database answers a lightweight query."""
        try:
            with self._db.connect() as conn:
                conn.execute("SELECT 1 FROM telemetry_readings LIMIT 1").fetchall()
            return True
        except Exception:
            return False

    def insert_in_tx(
        self,
        conn: sqlite3.Connection,
        *,
        data: Mapping[str, Any],
        received_at: str,
        pollution_classification: Mapping[str, Any],
        official_aqi_readiness: Mapping[str, Any],
        idempotency_key: str | None = None,
    ) -> StoredTelemetryRecord:
        """Insert one accepted telemetry reading inside an existing transaction."""
        sql = """
            INSERT INTO telemetry_readings (
                device_id,
                source_type,
                sensor_timestamp,
                received_at,
                pm1_0,
                pm2_5,
                pm10,
                mq135_signal,
                mq2_signal,
                temperature,
                humidity,
                classification_status,
                classification_type,
                classification_category,
                classification_severity_rank,
                classification_basis,
                classification_message,
                official_aqi_available,
                official_aqi_status,
                official_aqi_reason,
                idempotency_key
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            data["device_id"],
            data["source_type"],
            data["timestamp"],
            received_at,
            data.get("pm1_0"),
            data.get("pm2_5"),
            data.get("pm10"),
            data.get("mq135_signal"),
            data.get("mq2_signal"),
            data.get("temperature"),
            data.get("humidity"),
            pollution_classification["status"],
            pollution_classification["classification_type"],
            pollution_classification.get("category"),
            pollution_classification.get("severity_rank"),
            pollution_classification["basis"],
            pollution_classification["message"],
            1 if official_aqi_readiness.get("official_aqi_available") else 0,
            official_aqi_readiness["status"],
            official_aqi_readiness["reason"],
            idempotency_key,
        )
        conn.execute(sql, params)
        return StoredTelemetryRecord(
            data=copy.deepcopy(dict(data)),
            received_at=received_at,
            pollution_classification=copy.deepcopy(dict(pollution_classification)),
            official_aqi_readiness=copy.deepcopy(dict(official_aqi_readiness)),
        )

    def insert(
        self,
        *,
        data: Mapping[str, Any],
        received_at: str,
        pollution_classification: Mapping[str, Any],
        official_aqi_readiness: Mapping[str, Any],
        idempotency_key: str | None = None,
    ) -> StoredTelemetryRecord:
        """Atomically insert one accepted telemetry reading into SQLite."""
        with self._db.transaction() as conn:
            return self.insert_in_tx(
                conn,
                data=data,
                received_at=received_at,
                pollution_classification=pollution_classification,
                official_aqi_readiness=official_aqi_readiness,
                idempotency_key=idempotency_key,
            )

    def get_latest(self, device_id: str | None = None) -> StoredTelemetryRecord | None:
        """Return the most recently accepted record (optionally filtered by device)."""
        with self._db.connect() as conn:
            if device_id is None:
                row = conn.execute(
                    "SELECT * FROM telemetry_readings ORDER BY received_at DESC, id DESC LIMIT 1"
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM telemetry_readings WHERE device_id = ? "
                    "ORDER BY received_at DESC, id DESC LIMIT 1",
                    (device_id,),
                ).fetchone()
        return _row_to_snapshot(row) if row is not None else None

    def get_recent(
        self,
        limit: int = 50,
        device_id: str | None = None,
    ) -> list[StoredTelemetryRecord]:
        """Return up to ``limit`` newest records ordered oldest to newest."""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
            raise ValueError(f"limit must be a positive integer (got {limit!r}).")
        with self._db.connect() as conn:
            if device_id is None:
                rows = conn.execute(
                    "SELECT * FROM ("
                    "  SELECT * FROM telemetry_readings ORDER BY received_at DESC, id DESC LIMIT ?"
                    ") ORDER BY received_at ASC, id ASC",
                    (limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM ("
                    "  SELECT * FROM telemetry_readings WHERE device_id = ? "
                    "  ORDER BY received_at DESC, id DESC LIMIT ?"
                    ") ORDER BY received_at ASC, id ASC",
                    (device_id, limit),
                ).fetchall()
        return [_row_to_snapshot(r) for r in rows]

    def count(self, device_id: str | None = None) -> int:
        with self._db.connect() as conn:
            if device_id is None:
                return int(conn.execute("SELECT COUNT(*) FROM telemetry_readings").fetchone()[0])
            return int(
                conn.execute(
                    "SELECT COUNT(*) FROM telemetry_readings WHERE device_id = ?",
                    (device_id,),
                ).fetchone()[0]
            )

    def get_history(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[list[StoredTelemetryRecord], int]:
        """Query bounded chronological telemetry history using ``received_at`` (inclusive)."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not (1 <= limit <= 500):
            raise ValueError(f"limit must be an integer between 1 and 500 (got {limit!r}).")
        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError(f"offset must be a non-negative integer (got {offset!r}).")

        clauses: list[str] = []
        params: list[Any] = []
        if device_id is not None:
            clauses.append("device_id = ?")
            params.append(device_id)
        if start_time is not None:
            clauses.append("received_at >= ?")
            params.append(start_time)
        if end_time is not None:
            clauses.append("received_at <= ?")
            params.append(end_time)

        where_sql = f" WHERE {' AND '.join(clauses)}" if clauses else ""
        count_sql = f"SELECT COUNT(*) FROM telemetry_readings{where_sql}"
        data_sql = (
            f"SELECT * FROM telemetry_readings{where_sql} "
            "ORDER BY received_at ASC, id ASC LIMIT ? OFFSET ?"
        )

        with self._db.connect() as conn:
            total = int(conn.execute(count_sql, tuple(params)).fetchone()[0])
            rows = conn.execute(data_sql, tuple(params) + (limit, offset)).fetchall()
        return [_row_to_snapshot(r) for r in rows], total
