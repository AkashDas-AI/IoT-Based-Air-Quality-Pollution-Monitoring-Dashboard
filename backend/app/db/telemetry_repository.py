"""SQLite repository for persistent telemetry readings (Phase 8 - Task 3/5).

Uses parameterized SQL exclusively via ``DatabaseManager``. Preserves SQL NULL
for missing sensor measurements and never enforces uniqueness on
``(device_id, sensor_timestamp)``.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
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

    def _build_export_where(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> tuple[str, tuple[Any, ...]]:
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
        return where_sql, tuple(params)

    def count_for_export(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> int:
        """Return total row count matching inclusive ``received_at`` export filters."""
        where_sql, params = self._build_export_where(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )
        with self._db.connect() as conn:
            return int(conn.execute(f"SELECT COUNT(*) FROM telemetry_readings{where_sql}", params).fetchone()[0])

    def iter_for_export(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        batch_size: int = 500,
    ) -> Iterator[dict[str, Any]]:
        """Stream raw telemetry rows deterministically without loading full tables in memory.

        Orders by ``received_at ASC, id ASC``, uses parameterized SQL exclusively,
        and preserves SQL ``NULL`` values and exact stored column values.
        """
        if isinstance(batch_size, bool) or not isinstance(batch_size, int) or batch_size <= 0:
            raise ValueError(f"batch_size must be a positive integer (got {batch_size!r}).")

        where_sql, params = self._build_export_where(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )
        sql = (
            "SELECT "
            "  id, device_id, source_type, sensor_timestamp, received_at, "
            "  pm1_0, pm2_5, pm10, mq135_signal, mq2_signal, temperature, humidity, "
            "  classification_status, classification_category, classification_severity_rank, "
            "  official_aqi_available, official_aqi_status "
            f"FROM telemetry_readings{where_sql} "
            "ORDER BY received_at ASC, id ASC"
        )
        with self._db.connect() as conn:
            cursor = conn.execute(sql, params)
            while True:
                batch = cursor.fetchmany(batch_size)
                if not batch:
                    break
                for row in batch:
                    yield {
                        "id": int(row["id"]),
                        "device_id": row["device_id"],
                        "source_type": row["source_type"],
                        "sensor_timestamp": row["sensor_timestamp"],
                        "received_at": row["received_at"],
                        "pm1_0": row["pm1_0"],
                        "pm2_5": row["pm2_5"],
                        "pm10": row["pm10"],
                        "mq135_signal": row["mq135_signal"],
                        "mq2_signal": row["mq2_signal"],
                        "temperature": row["temperature"],
                        "humidity": row["humidity"],
                        "classification_status": row["classification_status"],
                        "classification_category": row["classification_category"],
                        "classification_severity_rank": row["classification_severity_rank"],
                        "official_aqi_available": row["official_aqi_available"],
                        "official_aqi_status": row["official_aqi_status"],
                    }

    def get_summary_stats(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> dict[str, Any]:
        """Aggregate read-only telemetry summary statistics directly in SQLite.

        Uses ``COUNT(col)``, ``MIN(col)``, ``MAX(col)``, and ``AVG(col)`` so SQL
        ``NULL`` readings are excluded from calculations and never treated as zero.
        """
        metrics = (
            "pm1_0",
            "pm2_5",
            "pm10",
            "mq135_signal",
            "mq2_signal",
            "temperature",
            "humidity",
        )
        where_sql, params = self._build_export_where(
            device_id=device_id,
            start_time=start_time,
            end_time=end_time,
        )
        select_parts = [
            "COUNT(*) AS total_rows",
            "COALESCE(SUM(CASE WHEN official_aqi_available = 1 THEN 1 ELSE 0 END), 0) AS aqi_avail_count",
        ]
        for col in metrics:
            select_parts.extend(
                [
                    f"COUNT({col}) AS {col}_valid",
                    f"MIN({col}) AS {col}_min",
                    f"MAX({col}) AS {col}_max",
                    f"AVG({col}) AS {col}_avg",
                ]
            )
        agg_sql = f"SELECT {', '.join(select_parts)} FROM telemetry_readings{where_sql}"
        src_sql = (
            f"SELECT DISTINCT source_type FROM telemetry_readings{where_sql} "
            "ORDER BY source_type ASC"
        )
        cls_sql = (
            "SELECT classification_status, classification_category, COUNT(*) AS cnt "
            f"FROM telemetry_readings{where_sql} "
            "GROUP BY classification_status, classification_category "
            "ORDER BY classification_status ASC, classification_category ASC"
        )
        missing_cls_sql = (
            "SELECT pm2_5, pm10 FROM telemetry_readings"
            + (f"{where_sql} AND " if where_sql else " WHERE ")
            + "(classification_status IS NULL OR trim(classification_status) = '')"
        )

        with self._db.connect() as conn:
            agg = conn.execute(agg_sql, params).fetchone()
            total_rows = int(agg["total_rows"])
            source_types = [str(r["source_type"]) for r in conn.execute(src_sql, params).fetchall()]
            cls_rows = [
                {
                    "status": str(r["classification_status"]) if r["classification_status"] is not None else "",
                    "category": r["classification_category"],
                    "count": int(r["cnt"]),
                }
                for r in conn.execute(cls_sql, params).fetchall()
            ]
            unpersisted_pm_rows = [
                (r["pm2_5"], r["pm10"]) for r in conn.execute(missing_cls_sql, params).fetchall()
            ]

        metric_stats: dict[str, dict[str, Any]] = {}
        for col in metrics:
            valid = int(agg[f"{col}_valid"])
            metric_stats[col] = {
                "valid_count": valid,
                "missing_count": total_rows - valid,
                "min": agg[f"{col}_min"],
                "max": agg[f"{col}_max"],
                "avg": agg[f"{col}_avg"],
            }

        return {
            "total_rows": total_rows,
            "source_types": source_types,
            "metrics": metric_stats,
            "classification_rows": cls_rows,
            "unpersisted_pm_rows": unpersisted_pm_rows,
            "official_aqi_available_count": int(agg["aqi_avail_count"]),
        }
