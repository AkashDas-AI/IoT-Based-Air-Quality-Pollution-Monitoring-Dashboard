"""Unit tests for SQLite AlertRepository (Phase 8 - Task 4).

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3

import pytest

from backend.app.db.alert_repository import AlertRepository
from backend.app.db.database import DatabaseConfig, DatabaseManager
from backend.app.db.migrations import apply_migrations
from backend.app.schemas.alerts import AlertRecord


def _alert(
    alert_id: str = "a-1",
    device_id: str = "sim-1",
    severity: str = "high",
    severity_rank: int = 3,
    category: str = "Very Poor",
    status: str = "active",
    ack_at: str | None = None,
    res_at: str | None = None,
) -> AlertRecord:
    return AlertRecord(
        alert_id=alert_id,
        device_id=device_id,
        source_type="simulated",
        severity=severity,
        severity_rank=severity_rank,
        pollution_category=category,
        triggering_pollutant_values=(("pm2_5", 150.0), ("pm10", 190.0)),
        unit="µg/m³",
        triggered_at="2027-01-01T09:00:00Z",
        message="Test alert message",
        status=status,
        acknowledged_at=ack_at,
        resolved_at=res_at,
        rule_id="POLL_PM_HIGH",
        notification_status="not_sent",
        last_observed_at="2027-01-01T09:00:00Z",
        suppression_count=0,
    )


def test_alert_crud_lifecycle_events_and_device_filter(tmp_path: Path) -> None:
    mgr = DatabaseManager(DatabaseConfig(database_path=tmp_path / "alerts.db"))
    apply_migrations(mgr)
    repo = AlertRepository(mgr)
    try:
        assert repo.ping() is True
        assert repo.get_open_alerts() == []
        assert repo.get_resolved_alerts() == []
        assert repo.get_by_id("missing") is None

        a1 = _alert("a-1", "dev-1")
        repo.save_transition(
            alert=a1,
            event_type="created",
            previous_status=None,
            previous_severity=None,
            event_timestamp="2027-01-01T09:00:00Z",
            note="Initial breach",
        )
        a2 = _alert("a-2", "dev-2", severity="low", severity_rank=1, category="Moderate")
        repo.save_transition(
            alert=a2,
            event_type="created",
            previous_status=None,
            previous_severity=None,
            event_timestamp="2027-01-01T09:00:05Z",
        )

        assert len(repo.get_open_alerts()) == 2
        assert [a.alert_id for a in repo.get_open_alerts("dev-1")] == ["a-1"]

        # Acknowledge a-1
        a1_ack = _alert("a-1", "dev-1", status="acknowledged", ack_at="2027-01-01T09:00:10Z")
        repo.save_transition(
            alert=a1_ack,
            event_type="acknowledged",
            previous_status="active",
            previous_severity="high",
            event_timestamp="2027-01-01T09:00:10Z",
        )
        assert repo.get_by_id("a-1").status == "acknowledged"  # type: ignore[union-attr]
        assert len(repo.get_open_alerts("dev-1")) == 1  # Still open

        # Resolve a-1
        a1_res = _alert("a-1", "dev-1", status="resolved", ack_at="2027-01-01T09:00:10Z", res_at="2027-01-01T09:01:00Z")
        repo.save_transition(
            alert=a1_res,
            event_type="resolved",
            previous_status="acknowledged",
            previous_severity="high",
            event_timestamp="2027-01-01T09:01:00Z",
        )
        assert repo.get_open_alerts("dev-1") == []
        assert [a.alert_id for a in repo.get_resolved_alerts("dev-1")] == ["a-1"]

        events = repo.get_events(alert_id="a-1")
        assert [e["event_type"] for e in events] == ["created", "acknowledged", "resolved"]
    finally:
        mgr.close()


def test_fk_and_one_open_per_device_constraints(tmp_path: Path) -> None:
    mgr = DatabaseManager(DatabaseConfig(database_path=tmp_path / "constraints.db"))
    apply_migrations(mgr)
    repo = AlertRepository(mgr)
    try:
        repo.save_transition(
            alert=_alert("a-1", "dev-1"),
            event_type="created",
            previous_status=None,
            previous_severity=None,
            event_timestamp="2027-01-01T09:00:00Z",
        )
        with pytest.raises(sqlite3.IntegrityError):
            repo.save_transition(
                alert=_alert("a-2", "dev-1"),
                event_type="created",
                previous_status=None,
                previous_severity=None,
                event_timestamp="2027-01-01T09:00:05Z",
            )
        with pytest.raises(sqlite3.IntegrityError):
            with mgr.transaction() as conn:
                repo.append_event_in_tx(
                    conn,
                    alert=_alert("orphan", "dev-x"),
                    event_type="created",
                    previous_status=None,
                    previous_severity=None,
                    event_timestamp="2027-01-01T09:00:05Z",
                )
    finally:
        mgr.close()
