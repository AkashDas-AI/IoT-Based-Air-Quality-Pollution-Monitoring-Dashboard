"""Unit and Streamlit AppTest integration tests for report downloads (Phase 9 - Task 5).

Uses httpx.MockTransport and mocked client methods; never imports backend modules
into dashboard code and never touches data/runtime/.

Project Author: Akash Das
"""

from __future__ import annotations

import ast
from datetime import date
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from streamlit.testing.v1 import AppTest

from dashboard.components.report_panel import (
    ALL_DEVICES_LABEL,
    build_utc_range_params,
    extract_available_devices,
    format_report_error,
)
from dashboard.config import DashboardConfig
from dashboard.services.api_client import (
    ApiConnectionError,
    ApiHttpError,
    ApiTimeoutError,
    DashboardApiClient,
    ReportDownload,
    extract_safe_filename,
)


def _mock_client(handler) -> DashboardApiClient:
    return DashboardApiClient(
        config=DashboardConfig(api_base_url="http://127.0.0.1:8000", request_timeout_seconds=2.0),
        transport=httpx.MockTransport(handler),
    )


def test_extract_devices_utc_range_and_safe_filename() -> None:
    recent = {
        "items": [
            {"data": {"device_id": "sim-b"}},
            {"data": {"device_id": "sim-a"}},
            {"data": {"device_id": "sim-a"}},
        ]
    }
    latest = {"found": True, "data": {"data": {"device_id": "esp32-c"}}}
    assert extract_available_devices(recent, latest) == ["esp32-c", "sim-a", "sim-b"]
    assert extract_available_devices(None, None) == []

    assert build_utc_range_params(False, date(2027, 1, 2), date(2027, 1, 1)) == (None, None, None)
    assert build_utc_range_params(True, date(2027, 1, 1), date(2027, 1, 3)) == (
        "2027-01-01T00:00:00Z",
        "2027-01-03T23:59:59Z",
        None,
    )
    _, _, err = build_utc_range_params(True, date(2027, 1, 5), date(2027, 1, 2))
    assert err is not None

    assert extract_safe_filename('attachment; filename="ok_file.csv"', "fb.csv") == "ok_file.csv"
    assert extract_safe_filename('attachment; filename="../bad/path.csv"', "fb.csv") == "fb.csv"
    assert extract_safe_filename('attachment; filename="C:\\evil.csv"', "fb.csv") == "fb.csv"
    assert extract_safe_filename(None, "fb.csv") == "fb.csv"


def test_api_client_csv_and_txt_downloads_and_errors() -> None:
    seen_requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append(request)
        if request.url.path == "/api/v1/reports/telemetry.csv":
            return httpx.Response(
                200,
                content=b"reading_id,device_id\n1,sim-a\n",
                headers={
                    "content-type": "text/csv; charset=utf-8",
                    "content-disposition": 'attachment; filename="telemetry_sim-a.csv"',
                    "x-report-record-count": "1",
                    "x-report-time-field": "received_at",
                },
            )
        if request.url.path == "/api/v1/reports/summary.txt":
            return httpx.Response(
                200,
                content=b"Summary OK\n",
                headers={
                    "content-type": "text/plain; charset=utf-8",
                    "content-disposition": 'attachment; filename="summary_sim-a.txt"',
                    "x-report-record-count": "1",
                    "x-report-time-field": "received_at",
                },
            )
        return httpx.Response(404, json={"detail": "not found"})

    with _mock_client(handler) as client:
        csv_dl = client.download_telemetry_csv(
            device_id="sim-a",
            start_time="2027-01-01T00:00:00Z",
            end_time="2027-01-01T23:59:59Z",
        )
        txt_dl = client.download_summary_txt(device_id="sim-a")

    assert csv_dl.filename == "telemetry_sim-a.csv"
    assert csv_dl.media_type == "text/csv"
    assert csv_dl.record_count == 1
    assert csv_dl.time_field == "received_at"
    assert csv_dl.content.startswith(b"reading_id,device_id\n")

    assert txt_dl.filename == "summary_sim-a.txt"
    assert txt_dl.media_type == "text/plain"
    assert txt_dl.content == b"Summary OK\n"

    assert seen_requests[0].url.params["device_id"] == "sim-a"
    assert seen_requests[0].url.params["start_time"] == "2027-01-01T00:00:00Z"
    assert seen_requests[0].url.params["end_time"] == "2027-01-01T23:59:59Z"

    # Error status formatting & exception propagation
    for code in (413, 422, 500):
        err_client = _mock_client(lambda req, c=code: httpx.Response(c, json={"detail": f"err {c}"}))
        with pytest.raises(ApiHttpError) as exc_info:
            err_client.download_telemetry_csv()
        assert exc_info.value.status_code == code
        assert str(code) in format_report_error(exc_info.value)

    def raise_conn(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=req)

    with pytest.raises(ApiConnectionError) as c_exc:
        _mock_client(raise_conn).download_summary_txt()
    assert "Unable to reach" in format_report_error(c_exc.value)

    def raise_timeout(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow", request=req)

    with pytest.raises(ApiTimeoutError) as t_exc:
        _mock_client(raise_timeout).download_summary_txt()
    assert "timed out" in format_report_error(t_exc.value)


def test_dashboard_report_panel_apptest_flow_and_stale_guard() -> None:
    app_path = Path("dashboard/app.py").resolve()
    empty_recent = {
        "items": [
            {
                "received_at": "2027-01-01T09:00:00Z",
                "data": {"device_id": "sim-1", "source_type": "simulated", "timestamp": "2027-01-01T09:00:00Z"},
                "pollution_classification": {"status": "insufficient_data"},
            }
        ],
        "count": 1,
        "limit": 50,
        "storage_mode": "sqlite",
        "ordering": "oldest_to_newest",
    }
    health = {
        "status": "ok",
        "service": "api",
        "version": "0.1.0",
        "persistence_implemented": True,
        "database_status": "sqlite_operational",
        "timestamp": "2027-01-01T09:00:00Z",
    }
    latest = {"found": False, "storage_mode": "sqlite", "data": None}
    alerts = {"alerts": [], "count": 0, "storage_mode": "sqlite"}
    alert_hist = {"alerts": [], "count": 0, "ordering": "oldest_to_newest", "max_history_entries": 1000, "storage_mode": "sqlite"}

    csv_dl = ReportDownload(
        content=b"reading_id,device_id\n",
        filename="air_quality_telemetry_all_20270101T090000Z.csv",
        media_type="text/csv",
        record_count=0,
        time_field="received_at",
    )
    txt_dl = ReportDownload(
        content=b"Official CPCB AQI: UNAVAILABLE\n",
        filename="air_quality_telemetry_all_20270101T090000Z.txt",
        media_type="text/plain",
        record_count=0,
        time_field="received_at",
    )

    with (
        patch.object(DashboardApiClient, "get_health", return_value=health),
        patch.object(DashboardApiClient, "get_latest_reading", return_value=latest),
        patch.object(DashboardApiClient, "get_recent_readings", return_value=empty_recent),
        patch.object(DashboardApiClient, "get_active_alerts", return_value=alerts),
        patch.object(DashboardApiClient, "get_alert_history", return_value=alert_hist),
        patch.object(DashboardApiClient, "download_telemetry_csv", return_value=csv_dl) as mock_csv,
        patch.object(DashboardApiClient, "download_summary_txt", return_value=txt_dl) as mock_txt,
    ):
        at = AppTest.from_file(str(app_path)).run(timeout=15)
        assert not at.exception
        # Device selectbox contains All devices + observed sim-1
        dev_box = at.selectbox(key="report_device_filter")
        assert dev_box.options == [ALL_DEVICES_LABEL, "sim-1"]
        # Generate buttons did not auto-call backend before clicking
        assert mock_csv.call_count == 0
        assert mock_txt.call_count == 0

        # Click Generate CSV
        at.button(key="btn_generate_csv").click().run(timeout=15)
        assert mock_csv.call_count == 1
        assert any("Zero telemetry records matched" in info.value for info in at.info)

        # Click Generate TXT
        at.button(key="btn_generate_txt").click().run(timeout=15)
        assert mock_txt.call_count == 1

        # Changing device filter hides stale cached download caption
        at.selectbox(key="report_device_filter").select("sim-1").run(timeout=15)
        assert not any("air_quality_telemetry_all_20270101T090000Z.csv" in c.value for c in at.caption)


def test_dashboard_has_zero_backend_imports() -> None:
    bad: list[str] = []
    for py_file in Path("dashboard").rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "backend" or alias.name.startswith("backend."):
                        bad.append(f"{py_file}: import {alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module == "backend" or node.module.startswith("backend."):
                    bad.append(f"{py_file}: from {node.module}")
    assert bad == []
