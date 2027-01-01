"""Unit tests for plain-text TXT summary report generation (Phase 9 - Task 3).

Uses temporary SQLite databases exclusively; never touches data/runtime/.

Project Author: Akash Das
"""

from __future__ import annotations

from pathlib import Path
import sqlite3
from unittest.mock import patch

import pytest

from backend.app.db.alert_repository import AlertRepository
from backend.app.db.database import DatabaseConfig, DatabaseManager
from backend.app.db.migrations import apply_migrations
from backend.app.db.telemetry_repository import TelemetryRepository
from backend.app.schemas.alerts import AlertRecord
from backend.app.services.report_generator import (
    ReportSizeLimitExceededError,
    ReportValidationError,
    generate_telemetry_summary_txt,
)


def _make_repos(tmp_path: Path) -> tuple[DatabaseManager, TelemetryRepository, AlertRepository]:
    mgr = DatabaseManager(DatabaseConfig(database_path=tmp_path / "txt_report.db"))
    apply_migrations(mgr)
    return mgr, TelemetryRepository(mgr), AlertRepository(mgr)


def _insert_telemetry(
    repo: TelemetryRepository,
    *,
    device_id: str = "sim-alpha",
    source_type: str = "simulated",
    sensor_timestamp: str = "2027-01-01T08:00:00Z",
    received_at: str = "2027-01-01T08:00:05Z",
    pm1_0: float | None = 10.0,
    pm2_5: float | None = 20.0,
    pm10: float | None = 30.0,
    mq135: float | None = 100.0,
    mq2: float | None = 50.0,
    temperature: float | None = 20.0,
    humidity: float | None = 40.0,
    cls_status: str = "classified",
    cls_category: str | None = "Good",
    cls_rank: int | None = 1,
) -> None:
    repo.insert(
        data={
            "device_id": device_id,
            "source_type": source_type,
            "timestamp": sensor_timestamp,
            "pm1_0": pm1_0,
            "pm2_5": pm2_5,
            "pm10": pm10,
            "mq135_signal": mq135,
            "mq2_signal": mq2,
            "temperature": temperature,
            "humidity": humidity,
        },
        received_at=received_at,
        pollution_classification={
            "status": cls_status,
            "classification_type": "project_defined_educational",
            "category": cls_category,
            "severity_rank": cls_rank,
            "basis": "worst_of_pm2_5_and_pm10" if cls_status == "classified" else "no_valid_pm_data",
            "message": "ok",
        },
        official_aqi_readiness={
            "status": "insufficient_data_completeness",
            "official_aqi_available": False,
            "reason": "instantaneous",
        },
    )


def _insert_alert_with_events(
    alert_repo: AlertRepository,
    *,
    alert_id: str,
    device_id: str,
    severity: str,
    severity_rank: int,
    category: str,
    status: str,
    triggered_at: str,
    events: list[tuple[str, str | None, str, str]],
    suppression_count: int = 0,
) -> None:
    alert = AlertRecord(
        alert_id=alert_id,
        device_id=device_id,
        source_type="simulated",
        severity=severity,
        severity_rank=severity_rank,
        pollution_category=category,
        triggering_pollutant_values=(("pm2_5", 320.0), ("pm10", 450.0)),
        unit="µg/m³",
        triggered_at=triggered_at,
        message="Alert test",
        status=status,
        acknowledged_at=triggered_at if status in {"acknowledged", "resolved"} else None,
        resolved_at=triggered_at if status == "resolved" else None,
        rule_id="RULE_PM_THRESHOLD",
        notification_status="not_sent",
        last_observed_at=triggered_at,
        suppression_count=suppression_count,
    )
    with alert_repo._db.transaction() as conn:
        alert_repo.upsert_alert_in_tx(conn, alert, triggered_at)
        for ev_type, prev_st, new_st, ev_ts in events:
            ev_alert = AlertRecord(
                **{**alert.__dict__, "status": new_st}
            )
            alert_repo.append_event_in_tx(
                conn,
                alert=ev_alert,
                event_type=ev_type,
                previous_status=prev_st,
                previous_severity=severity if prev_st else None,
                event_timestamp=ev_ts,
                note=ev_type,
            )


def test_txt_empty_dataset_metadata_and_author(tmp_path: Path) -> None:
    mgr, tel_repo, alert_repo = _make_repos(tmp_path)
    try:
        text, count, filename = generate_telemetry_summary_txt(
            tel_repo,
            alert_repo,
            generated_at="2027-01-01T12:00:00Z",
        )
        assert count == 0
        assert filename == "air_quality_telemetry_all_20270101T120000Z.txt"
        assert text.endswith("\n")
        assert "Akash Das" in text
        assert "2027-01-01T12:00:00Z" in text
        assert "received_at" in text
        assert "No telemetry records matched the selected filters." in text
        assert "Official CPCB AQI: UNAVAILABLE" in text
        assert "Distinct Alerts Total:     0" in text
        assert "All devices" in text
    finally:
        mgr.close()


def test_txt_statistics_nulls_provenance_and_immutability(tmp_path: Path) -> None:
    mgr, tel_repo, alert_repo = _make_repos(tmp_path)
    try:
        # Row 1: persisted Good
        _insert_telemetry(
            tel_repo,
            received_at="2027-01-01T09:00:00Z",
            pm2_5=10.0,
            pm10=20.0,
            temperature=20.0,
            humidity=40.0,
            cls_status="classified",
            cls_category="Good",
            cls_rank=1,
        )
        # Row 2: partial NULL (PM2.5 NULL, temperature 30 -> avg temp = 25.00, NOT coerced to 0)
        _insert_telemetry(
            tel_repo,
            received_at="2027-01-01T09:01:00Z",
            pm1_0=None,
            pm2_5=None,
            pm10=40.0,
            mq135=None,
            mq2=None,
            temperature=30.0,
            humidity=None,
            cls_status="classified",
            cls_category="Good",
            cls_rank=1,
        )
        # Row 3: all-NULL measurements -> insufficient_data
        _insert_telemetry(
            tel_repo,
            received_at="2027-01-01T09:02:00Z",
            pm1_0=None,
            pm2_5=None,
            pm10=None,
            mq135=None,
            mq2=None,
            temperature=None,
            humidity=None,
            cls_status="insufficient_data",
            cls_category=None,
            cls_rank=None,
        )
        # Row 4: simulate legacy blank classification_status (must derive honestly via Phase 5)
        _insert_telemetry(
            tel_repo,
            received_at="2027-01-01T09:03:00Z",
            pm2_5=320.0,
            pm10=450.0,
            temperature=None,
            humidity=None,
            cls_status="",
            cls_category=None,
            cls_rank=None,
        )

        before = tel_repo.count()
        text, count, _ = generate_telemetry_summary_txt(
            tel_repo,
            alert_repo,
            generated_at="2027-01-01T12:00:00Z",
        )
        assert count == 4
        assert tel_repo.count() == before  # DB unchanged

        # Check exact stats: PM2.5 valid=2 (10, 320 -> avg 165.00), missing=2
        assert "PM2.5" in text
        assert "10.00    320.00    165.00" in text
        # Temperature valid=2 (20, 30 -> avg 25.00), missing=2
        assert "20.00     30.00     25.00" in text
        # Provenance shows Persisted=2, Derived=1, Unavailable=1
        assert "Persisted=2, Derived=1, Unavailable=1" in text
        assert "Hazardous" in text
        assert "Official CPCB AQI: UNAVAILABLE" in text
        assert "NOT calibrated gas concentrations in ppm" in text
        assert "NOT official CPCB National AQI categories" in text
    finally:
        mgr.close()


def test_txt_all_null_metrics_display_na(tmp_path: Path) -> None:
    mgr, tel_repo, alert_repo = _make_repos(tmp_path)
    try:
        _insert_telemetry(
            tel_repo,
            pm1_0=None,
            pm2_5=None,
            pm10=None,
            mq135=None,
            mq2=None,
            temperature=None,
            humidity=None,
            cls_status="insufficient_data",
            cls_category=None,
            cls_rank=None,
        )
        text, count, _ = generate_telemetry_summary_txt(tel_repo, alert_repo)
        assert count == 1
        assert "N/A       N/A       N/A" in text
        assert "Persisted=0, Derived=0, Unavailable=1" in text
    finally:
        mgr.close()


def test_txt_alerts_filtering_no_double_counting_and_device_scope(tmp_path: Path) -> None:
    mgr, tel_repo, alert_repo = _make_repos(tmp_path)
    try:
        _insert_telemetry(tel_repo, device_id="dev-a", received_at="2027-01-01T10:00:00Z", pm2_5=310.0)
        _insert_telemetry(tel_repo, device_id="dev-b", received_at="2027-01-01T10:00:00Z", pm2_5=310.0)
        _insert_telemetry(tel_repo, device_id="dev-a", received_at="2027-01-01T11:00:00Z", pm2_5=12.0)

        # dev-a alert has 4 lifecycle events -> MUST count as 1 distinct alert, 4 events!
        _insert_alert_with_events(
            alert_repo,
            alert_id="alert-a1",
            device_id="dev-a",
            severity="critical",
            severity_rank=4,
            category="Hazardous",
            status="resolved",
            triggered_at="2027-01-01T10:00:00Z",
            suppression_count=1,
            events=[
                ("created", None, "active", "2027-01-01T10:00:00Z"),
                ("suppressed", "active", "active", "2027-01-01T10:01:00Z"),
                ("acknowledged", "active", "acknowledged", "2027-01-01T10:02:00Z"),
                ("resolved", "acknowledged", "resolved", "2027-01-01T10:05:00Z"),
            ],
        )
        # dev-b alert outside dev-a filter
        _insert_alert_with_events(
            alert_repo,
            alert_id="alert-b1",
            device_id="dev-b",
            severity="high",
            severity_rank=3,
            category="Very Poor",
            status="active",
            triggered_at="2027-01-01T10:00:00Z",
            events=[("created", None, "active", "2027-01-01T10:00:00Z")],
        )

        # Filter to dev-a, inclusive window [10:00:00Z, 10:10:00Z]
        text, count, fn = generate_telemetry_summary_txt(
            tel_repo,
            alert_repo,
            device_id="dev-a",
            start_time="2027-01-01T10:00:00+00:00",
            end_time="2027-01-01T10:10:00Z",
            generated_at="2027-01-01T12:00:00Z",
        )
        assert count == 1
        assert fn == "air_quality_telemetry_dev-a_20270101T100000Z_to_20270101T101000Z.txt"
        assert "Distinct Alerts Total:     1" in text
        assert "Total Suppressions:        1" in text
        assert "resolved                  1" in text
        assert "active                    0" in text
        assert "critical                  1" in text
        assert "high                      0" in text
        assert "created                   1" in text
        assert "suppressed                1" in text
        assert "acknowledged              1" in text
    finally:
        mgr.close()


def test_txt_validation_max_rows_and_db_error(tmp_path: Path) -> None:
    mgr, tel_repo, alert_repo = _make_repos(tmp_path)
    try:
        for i in range(3):
            _insert_telemetry(tel_repo, received_at=f"2027-01-01T08:0{i}:00Z")

        with pytest.raises(ReportValidationError):
            generate_telemetry_summary_txt(tel_repo, alert_repo, start_time="2027-01-01T08:00:00")
        with pytest.raises(ReportSizeLimitExceededError) as exc_info:
            generate_telemetry_summary_txt(tel_repo, alert_repo, max_rows=2)
        assert exc_info.value.row_count == 3
        assert exc_info.value.max_rows == 2

        with patch.object(tel_repo, "get_summary_stats", side_effect=sqlite3.OperationalError("boom")):
            with pytest.raises(sqlite3.OperationalError):
                generate_telemetry_summary_txt(tel_repo, alert_repo)
    finally:
        mgr.close()
