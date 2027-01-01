"""SQLite repository for persistent alerts and append-only lifecycle events.

Uses parameterized SQL exclusively via ``DatabaseManager``. Preserves exact
``AlertRecord`` semantics and UTC ISO 8601 ('Z') timestamps.

Project Author: Akash Das
"""

from __future__ import annotations

import sqlite3
from typing import Any

from ..schemas.alerts import AlertRecord
from .database import DatabaseManager

STORAGE_MODE_SQLITE = "sqlite"


def _row_to_alert(row: sqlite3.Row) -> AlertRecord:
    return AlertRecord(
        alert_id=row["alert_id"],
        device_id=row["device_id"],
        source_type=row["source_type"],
        severity=row["severity"],
        severity_rank=int(row["severity_rank"]),
        pollution_category=row["pollution_category"],
        triggering_pollutant_values=(
            ("pm2_5", row["trigger_pm2_5"]),
            ("pm10", row["trigger_pm10"]),
        ),
        unit=row["unit"],
        triggered_at=row["triggered_at"],
        message=row["message"],
        status=row["status"],
        acknowledged_at=row["acknowledged_at"],
        resolved_at=row["resolved_at"],
        rule_id=row["rule_id"],
        notification_status=row["notification_status"],
        last_observed_at=row["last_observed_at"],
        suppression_count=int(row["suppression_count"]),
    )


class AlertRepository:
    """SQLite-backed CRUD repository for ``alerts`` and ``alert_events``."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager

    def ping(self) -> bool:
        try:
            with self._db.connect() as conn:
                conn.execute("SELECT 1 FROM alerts LIMIT 1").fetchall()
                conn.execute("SELECT 1 FROM alert_events LIMIT 1").fetchall()
            return True
        except Exception:
            return False

    def upsert_alert_in_tx(
        self,
        conn: sqlite3.Connection,
        alert: AlertRecord,
        updated_at: str,
    ) -> None:
        pm_map = dict(alert.triggering_pollutant_values)
        conn.execute(
            """
            INSERT INTO alerts (
                alert_id, device_id, source_type, rule_id, severity, severity_rank,
                pollution_category, trigger_pm2_5, trigger_pm10, unit, message,
                status, notification_status, suppression_count, triggered_at,
                last_observed_at, acknowledged_at, resolved_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(alert_id) DO UPDATE SET
                rule_id = excluded.rule_id,
                severity = excluded.severity,
                severity_rank = excluded.severity_rank,
                pollution_category = excluded.pollution_category,
                trigger_pm2_5 = excluded.trigger_pm2_5,
                trigger_pm10 = excluded.trigger_pm10,
                message = excluded.message,
                status = excluded.status,
                notification_status = excluded.notification_status,
                suppression_count = excluded.suppression_count,
                last_observed_at = excluded.last_observed_at,
                acknowledged_at = excluded.acknowledged_at,
                resolved_at = excluded.resolved_at,
                updated_at = excluded.updated_at
            """,
            (
                alert.alert_id,
                alert.device_id,
                alert.source_type,
                alert.rule_id,
                alert.severity,
                alert.severity_rank,
                alert.pollution_category,
                pm_map.get("pm2_5"),
                pm_map.get("pm10"),
                alert.unit,
                alert.message,
                alert.status,
                alert.notification_status,
                alert.suppression_count,
                alert.triggered_at,
                alert.last_observed_at or alert.triggered_at,
                alert.acknowledged_at,
                alert.resolved_at,
                updated_at,
            ),
        )

    def append_event_in_tx(
        self,
        conn: sqlite3.Connection,
        *,
        alert: AlertRecord,
        event_type: str,
        previous_status: str | None,
        previous_severity: str | None,
        event_timestamp: str,
        note: str | None = None,
    ) -> None:
        pm_map = dict(alert.triggering_pollutant_values)
        conn.execute(
            """
            INSERT INTO alert_events (
                alert_id, device_id, event_type, previous_status, new_status,
                previous_severity, new_severity, pm2_5, pm10, event_timestamp, note
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                alert.alert_id,
                alert.device_id,
                event_type,
                previous_status,
                alert.status,
                previous_severity,
                alert.severity,
                pm_map.get("pm2_5"),
                pm_map.get("pm10"),
                event_timestamp,
                note,
            ),
        )

    def save_transition(
        self,
        *,
        alert: AlertRecord,
        event_type: str,
        previous_status: str | None,
        previous_severity: str | None,
        event_timestamp: str,
        note: str | None = None,
    ) -> None:
        with self._db.transaction() as conn:
            self.upsert_alert_in_tx(conn, alert, event_timestamp)
            self.append_event_in_tx(
                conn,
                alert=alert,
                event_type=event_type,
                previous_status=previous_status,
                previous_severity=previous_severity,
                event_timestamp=event_timestamp,
                note=note,
            )

    def get_by_id(self, alert_id: str) -> AlertRecord | None:
        with self._db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM alerts WHERE alert_id = ?",
                (alert_id,),
            ).fetchone()
        return _row_to_alert(row) if row is not None else None

    def get_open_alerts(self, device_id: str | None = None) -> list[AlertRecord]:
        with self._db.connect() as conn:
            if device_id is None:
                rows = conn.execute(
                    "SELECT * FROM alerts WHERE status IN ('active', 'acknowledged') "
                    "ORDER BY triggered_at DESC"
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM alerts WHERE status IN ('active', 'acknowledged') "
                    "AND device_id = ? ORDER BY triggered_at DESC",
                    (device_id,),
                ).fetchall()
        return [_row_to_alert(r) for r in rows]

    def get_resolved_alerts(
        self,
        device_id: str | None = None,
        limit: int = 1000,
    ) -> list[AlertRecord]:
        with self._db.connect() as conn:
            if device_id is None:
                rows = conn.execute(
                    "SELECT * FROM ("
                    "  SELECT *, rowid AS _rid FROM alerts WHERE status = 'resolved' "
                    "  ORDER BY resolved_at DESC, _rid DESC LIMIT ?"
                    ") ORDER BY resolved_at ASC, _rid ASC",
                    (limit,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM ("
                    "  SELECT *, rowid AS _rid FROM alerts WHERE status = 'resolved' AND device_id = ? "
                    "  ORDER BY resolved_at DESC, _rid DESC LIMIT ?"
                    ") ORDER BY resolved_at ASC, _rid ASC",
                    (device_id, limit),
                ).fetchall()
        return [_row_to_alert(r) for r in rows]

    def get_events(
        self,
        alert_id: str | None = None,
        device_id: str | None = None,
    ) -> list[dict[str, Any]]:
        with self._db.connect() as conn:
            if alert_id is not None:
                rows = conn.execute(
                    "SELECT * FROM alert_events WHERE alert_id = ? "
                    "ORDER BY event_timestamp ASC, event_id ASC",
                    (alert_id,),
                ).fetchall()
            elif device_id is not None:
                rows = conn.execute(
                    "SELECT * FROM alert_events WHERE device_id = ? "
                    "ORDER BY event_timestamp ASC, event_id ASC",
                    (device_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM alert_events ORDER BY event_timestamp ASC, event_id ASC"
                ).fetchall()
        return [dict(r) for r in rows]

    def get_summary_for_report(
        self,
        *,
        device_id: str | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> dict[str, Any]:
        """Aggregate distinct alert counts and lifecycle events for TXT reports.

        Distinct alerts are filtered by ``triggered_at`` (inclusive UTC) and optional
        ``device_id`` so multiple lifecycle events never double-count an alert.
        Lifecycle events are filtered independently by ``event_timestamp`` (inclusive
        UTC) and optional ``device_id``.
        """
        alert_clauses: list[str] = []
        alert_params: list[Any] = []
        event_clauses: list[str] = []
        event_params: list[Any] = []

        if device_id is not None:
            alert_clauses.append("device_id = ?")
            alert_params.append(device_id)
            event_clauses.append("device_id = ?")
            event_params.append(device_id)
        if start_time is not None:
            alert_clauses.append("triggered_at >= ?")
            alert_params.append(start_time)
            event_clauses.append("event_timestamp >= ?")
            event_params.append(start_time)
        if end_time is not None:
            alert_clauses.append("triggered_at <= ?")
            alert_params.append(end_time)
            event_clauses.append("event_timestamp <= ?")
            event_params.append(end_time)

        a_where = f" WHERE {' AND '.join(alert_clauses)}" if alert_clauses else ""
        e_where = f" WHERE {' AND '.join(event_clauses)}" if event_clauses else ""

        with self._db.connect() as conn:
            totals = conn.execute(
                f"SELECT COUNT(*) AS total_alerts, "
                f"COALESCE(SUM(suppression_count), 0) AS total_suppressions "
                f"FROM alerts{a_where}",
                tuple(alert_params),
            ).fetchone()
            status_rows = conn.execute(
                f"SELECT status, COUNT(*) AS cnt FROM alerts{a_where} "
                "GROUP BY status ORDER BY status ASC",
                tuple(alert_params),
            ).fetchall()
            severity_rows = conn.execute(
                f"SELECT severity, COUNT(*) AS cnt FROM alerts{a_where} "
                "GROUP BY severity ORDER BY severity ASC",
                tuple(alert_params),
            ).fetchall()
            event_rows = conn.execute(
                f"SELECT event_type, COUNT(*) AS cnt FROM alert_events{e_where} "
                "GROUP BY event_type ORDER BY event_type ASC",
                tuple(event_params),
            ).fetchall()

        return {
            "total_alerts": int(totals["total_alerts"]),
            "total_suppressions": int(totals["total_suppressions"]),
            "by_status": {str(r["status"]): int(r["cnt"]) for r in status_rows},
            "by_severity": {str(r["severity"]): int(r["cnt"]) for r in severity_rows},
            "lifecycle_events": {str(r["event_type"]): int(r["cnt"]) for r in event_rows},
        }
