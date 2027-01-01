"""Unit tests for SQLite telemetry CSV export (Phase 9 - Task 2).

Uses temporary SQLite databases exclusively; never touches data/runtime/.

Project Author: Akash Das
"""

from __future__ import annotations

import csv
import io
from pathlib import Path
import sqlite3
from unittest.mock import patch

import pytest

from backend.app.core.config import Settings
from backend.app.db.database import DatabaseConfig, DatabaseManager
from backend.app.db.migrations import apply_migrations
from backend.app.db.telemetry_repository import TelemetryRepository
from backend.app.services.report_generator import (
    CSV_COLUMNS,
    ReportSizeLimitExceededError,
    ReportValidationError,
    build_report_filename,
    format_csv_row,
    generate_telemetry_csv_bytes,
    iter_telemetry_csv_chunks,
    sanitize_csv_text,
    sanitize_filename_token,
)

EXPECTED_HEADER = [
    "reading_id",
    "device_id",
    "source_type",
    "sensor_timestamp",
    "received_at",
    "pm1_0_ug_m3",
    "pm2_5_ug_m3",
    "pm10_ug_m3",
    "mq135_raw_signal",
    "mq2_raw_signal",
    "temperature_c",
    "humidity_rh",
    "classification_status",
    "classification_category",
    "classification_severity_rank",
    "official_aqi_available",
    "official_aqi_status",
]


def _make_repo(tmp_path: Path) -> tuple[DatabaseManager, TelemetryRepository]:
    mgr = DatabaseManager(DatabaseConfig(database_path=tmp_path / "csv_test.db"))
    apply_migrations(mgr)
    return mgr, TelemetryRepository(mgr)


def _insert_sample(
    repo: TelemetryRepository,
    *,
    device_id: str = "sim-alpha",
    source_type: str = "simulated",
    sensor_timestamp: str = "2027-01-01T08:00:00.123Z",
    received_at: str = "2027-01-01T08:00:05Z",
    pm1_0: float | None = 10.125,
    pm2_5: float | None = 18.75,
    pm10: float | None = 30.5,
    mq135: float | None = 142.3,
    mq2: float | None = 88.9,
    temperature: float | None = -5.25,
    humidity: float | None = 54.8,
    cls_status: str = "classified",
    cls_category: str | None = "Good",
    cls_rank: int | None = 1,
    aqi_avail: bool = False,
    aqi_status: str = "insufficient_data_completeness",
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
            "status": aqi_status,
            "official_aqi_available": aqi_avail,
            "reason": "instantaneous",
        },
    )


def _parse_csv(raw_bytes: bytes) -> list[list[str]]:
    text = raw_bytes.decode("utf-8")
    return list(csv.reader(io.StringIO(text)))


def test_exact_17_column_header_and_empty_dataset(tmp_path: Path) -> None:
    assert list(CSV_COLUMNS) == EXPECTED_HEADER
    mgr, repo = _make_repo(tmp_path)
    try:
        raw, count, filename = generate_telemetry_csv_bytes(
            repo, generated_at="2027-01-01T12:00:00Z"
        )
        rows = _parse_csv(raw)
        assert count == 0
        assert rows == [EXPECTED_HEADER]
        assert filename == "air_quality_telemetry_all_20270101T120000Z.csv"
    finally:
        mgr.close()


def test_normal_csv_nulls_precision_timestamps_booleans_and_immutability(tmp_path: Path) -> None:
    mgr, repo = _make_repo(tmp_path)
    try:
        _insert_sample(repo)
        _insert_sample(
            repo,
            device_id="esp32-beta",
            source_type="esp32",
            sensor_timestamp="2027-01-01T08:01:00+00:00",
            received_at="2027-01-01T08:01:02Z",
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
            aqi_avail=False,
        )
        before_count = repo.count()
        raw, count, _ = generate_telemetry_csv_bytes(repo)
        assert count == 2
        assert repo.count() == before_count  # DB unchanged after export

        rows = _parse_csv(raw)
        assert rows[0] == EXPECTED_HEADER

        r1, r2 = rows[1], rows[2]
        assert r1[1] == "sim-alpha"
        assert r1[3] == "2027-01-01T08:00:00.123Z"  # sensor_timestamp preserved verbatim
        assert r1[4] == "2027-01-01T08:00:05Z"  # received_at distinct
        assert r1[5] == "10.125"  # precision preserved
        assert r1[6] == "18.75"
        assert r1[10] == "-5.25"  # legitimate negative temperature NOT formula-prefixed
        assert r1[15] == "false"  # lowercase boolean

        # NULL fields serialized strictly as empty strings
        for col_idx in (5, 6, 7, 8, 9, 10, 11, 13, 14):
            assert r2[col_idx] == ""
        assert r2[12] == "insufficient_data"
        assert r2[15] == "false"
    finally:
        mgr.close()


def test_filtering_inclusive_bounds_ordering_and_duplicate_sensor_timestamps(tmp_path: Path) -> None:
    mgr, repo = _make_repo(tmp_path)
    try:
        dup_ts = "2027-01-01T09:00:00Z"
        _insert_sample(repo, device_id="dev-a", sensor_timestamp=dup_ts, received_at="2027-01-01T09:00:00Z", pm2_5=11.0)
        _insert_sample(repo, device_id="dev-b", sensor_timestamp=dup_ts, received_at="2027-01-01T09:00:00Z", pm2_5=22.0)
        _insert_sample(repo, device_id="dev-a", sensor_timestamp=dup_ts, received_at="2027-01-01T09:05:00Z", pm2_5=33.0)
        _insert_sample(repo, device_id="dev-a", sensor_timestamp="2027-01-01T09:10:00Z", received_at="2027-01-01T09:10:00Z", pm2_5=44.0)

        # Inclusive start & end boundaries + deterministic tie-breaking
        raw, count, _ = generate_telemetry_csv_bytes(
            repo,
            start_time="2027-01-01T09:00:00+00:00",
            end_time="2027-01-01T09:05:00Z",
        )
        rows = _parse_csv(raw)[1:]
        assert count == 3
        assert [r[6] for r in rows] == ["11.0", "22.0", "33.0"]

        # Device filter isolates dev-a and preserves duplicate sensor_timestamp
        raw_a, count_a, _ = generate_telemetry_csv_bytes(repo, device_id="dev-a")
        rows_a = _parse_csv(raw_a)[1:]
        assert count_a == 3
        assert [r[6] for r in rows_a] == ["11.0", "33.0", "44.0"]
    finally:
        mgr.close()


def test_formula_injection_protection_and_safe_filenames(tmp_path: Path) -> None:
    for dangerous in ("=CMD|'/C calc'!A0", "+1+1", "-2+3", "@SUM(1,2)", "\tcmd"):
        assert sanitize_csv_text(dangerous).startswith("'")
    assert sanitize_csv_text("normal-device_01") == "normal-device_01"
    assert sanitize_csv_text(None) == ""

    # End-to-end through SQLite row serialization
    mgr, repo = _make_repo(tmp_path)
    try:
        _insert_sample(repo, device_id="=SUM(A1:A2)", temperature=-12.5)
        raw, count, filename = generate_telemetry_csv_bytes(
            repo, device_id="=SUM(A1:A2)", generated_at="2027-01-01T12:00:00Z"
        )
        assert count == 1
        data_row = _parse_csv(raw)[1]
        assert data_row[1] == "'=SUM(A1:A2)"
        assert data_row[10] == "-12.5"  # numeric column untouched
        assert "/" not in filename and "\\" not in filename and ":" not in filename
    finally:
        mgr.close()

    token = sanitize_filename_token("../../etc/passwd:evil*name")
    assert ".." not in token and "/" not in token and "\\" not in token and ":" not in token
    fn = build_report_filename(
        device_id="../bad/node",
        start_time="2027-01-01T08:00:00Z",
        end_time="2027-01-01T09:00:00Z",
    )
    assert fn == "air_quality_telemetry_badnode_20270101T080000Z_to_20270101T090000Z.csv"


def test_validation_errors_and_max_row_limit_behavior(tmp_path: Path) -> None:
    mgr, repo = _make_repo(tmp_path)
    try:
        for i in range(3):
            _insert_sample(repo, received_at=f"2027-01-01T09:0{i}:00Z", pm2_5=10.0 + i)

        # Invalid timestamps & ranges
        with pytest.raises(ReportValidationError):
            generate_telemetry_csv_bytes(repo, start_time="2027-01-01T09:00:00")
        with pytest.raises(ReportValidationError):
            generate_telemetry_csv_bytes(repo, start_time="2027-01-01T14:30:00+05:30")
        with pytest.raises(ReportValidationError):
            generate_telemetry_csv_bytes(repo, start_time="not-a-timestamp")
        with pytest.raises(ReportValidationError):
            generate_telemetry_csv_bytes(
                repo, start_time="2027-01-01T10:00:00Z", end_time="2027-01-01T09:00:00Z"
            )
        with pytest.raises(ReportValidationError):
            generate_telemetry_csv_bytes(repo, device_id="   ")
        with pytest.raises(ReportValidationError):
            generate_telemetry_csv_bytes(repo, max_rows=0)

        # Exactly at limit succeeds
        raw_ok, count_ok, _ = generate_telemetry_csv_bytes(repo, max_rows=3)
        assert count_ok == 3
        assert len(_parse_csv(raw_ok)) == 4

        # Exceeding limit raises ReportSizeLimitExceededError without calling iter_for_export
        with patch.object(repo, "iter_for_export", side_effect=AssertionError("should not iterate")):
            with pytest.raises(ReportSizeLimitExceededError) as exc_info:
                list(iter_telemetry_csv_chunks(repo, max_rows=2))
        assert exc_info.value.row_count == 3
        assert exc_info.value.max_rows == 2

        # Database errors propagate cleanly
        with patch.object(repo, "count_for_export", side_effect=sqlite3.OperationalError("boom")):
            with pytest.raises(sqlite3.OperationalError):
                generate_telemetry_csv_bytes(repo)
    finally:
        mgr.close()


def test_classification_fallback_for_missing_and_valid_measurements() -> None:
    row_missing = {
        "id": 1,
        "device_id": "sim-x",
        "source_type": "simulated",
        "sensor_timestamp": "2027-01-01T08:00:00Z",
        "received_at": "2027-01-01T08:00:01Z",
        "pm1_0": None,
        "pm2_5": None,
        "pm10": None,
        "mq135_signal": 100.0,
        "mq2_signal": 50.0,
        "temperature": 25.0,
        "humidity": 50.0,
        "official_aqi_available": 0,
        "official_aqi_status": "insufficient_data_completeness",
    }
    serialized_missing = format_csv_row(row_missing)
    assert serialized_missing[12] == "insufficient_data"
    assert serialized_missing[13] == ""
    assert serialized_missing[14] == ""
    assert serialized_missing[15] == "false"

    row_valid = {**row_missing, "pm2_5": 15.0, "pm10": 30.0}
    serialized_valid = format_csv_row(row_valid)
    assert serialized_valid[12] == "classified"
    assert serialized_valid[13] == "Good"
    assert serialized_valid[14] == 1


def test_settings_max_report_rows_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAX_REPORT_ROWS", "2500")
    assert Settings.from_env().max_report_rows == 2500
    monkeypatch.setenv("MAX_REPORT_ROWS", "0")
    with pytest.raises(ValueError):
        Settings.from_env()
