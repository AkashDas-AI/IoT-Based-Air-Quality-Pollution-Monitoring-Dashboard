"""Streamlit report generation and download panel (Phase 9 - Task 5).

Communicates strictly with FastAPI report endpoints via ``DashboardApiClient``.
Zero backend imports and zero local report fabrication.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime, timezone
from typing import Any

from ..services.api_client import (
    ApiConnectionError,
    ApiHttpError,
    ApiTimeoutError,
    DashboardApiClient,
    DashboardApiError,
    ReportDownload,
)

ALL_DEVICES_LABEL = "All devices"
_CSV_STATE_KEY = "report_panel_last_csv"
_TXT_STATE_KEY = "report_panel_last_txt"


def extract_available_devices(
    recent_payload: Mapping[str, Any] | None,
    latest_payload: Mapping[str, Any] | None = None,
) -> list[str]:
    """Collect sorted unique ``device_id`` values seen in dashboard API payloads."""
    devices: set[str] = set()
    if isinstance(recent_payload, Mapping) and isinstance(recent_payload.get("items"), list):
        for item in recent_payload["items"]:
            if isinstance(item, Mapping) and isinstance(item.get("data"), Mapping):
                dev = item["data"].get("device_id")
                if isinstance(dev, str) and dev.strip():
                    devices.add(dev.strip())
    if isinstance(latest_payload, Mapping) and latest_payload.get("found") is True:
        snap = latest_payload.get("data")
        if isinstance(snap, Mapping) and isinstance(snap.get("data"), Mapping):
            dev = snap["data"].get("device_id")
            if isinstance(dev, str) and dev.strip():
                devices.add(dev.strip())
    return sorted(devices)


def build_utc_range_params(
    use_date_filter: bool,
    start_date: date | None,
    end_date: date | None,
) -> tuple[str | None, str | None, str | None]:
    """Convert optional date pickers into inclusive UTC ISO 8601 query bounds.

    Returns ``(start_time_iso, end_time_iso, validation_error_message)``.
    """
    if not use_date_filter:
        return None, None, None
    if start_date is None or end_date is None:
        return None, None, "Both start date and end date are required when date filtering is enabled."
    if start_date > end_date:
        return None, None, "Start date must not be later than end date."
    start_iso = f"{start_date.isoformat()}T00:00:00Z"
    end_iso = f"{end_date.isoformat()}T23:59:59Z"
    return start_iso, end_iso, None


def format_report_error(exc: DashboardApiError) -> str:
    """Translate API client exceptions into clear, safe user-facing messages."""
    if isinstance(exc, ApiHttpError):
        if exc.status_code == 413:
            return f"Report exceeds maximum allowed row limit (HTTP 413): {exc}"
        if exc.status_code == 422:
            return f"Invalid report filter parameters (HTTP 422): {exc}"
        if exc.status_code >= 500:
            return f"Backend failed to generate report (HTTP {exc.status_code}). Please try again."
        return f"Report request failed (HTTP {exc.status_code}): {exc}"
    if isinstance(exc, ApiTimeoutError):
        return f"Report request timed out: {exc}"
    if isinstance(exc, ApiConnectionError):
        return f"Unable to reach FastAPI backend for reports: {exc}"
    return f"Report request failed: {exc}"


def _render_download_result(
    st: Any,
    entry: tuple[tuple[str | None, str | None, str | None], ReportDownload] | None,
    current_key: tuple[str | None, str | None, str | None],
    *,
    download_label: str,
    mime_type: str,
    widget_key: str,
) -> None:
    if entry is None:
        return
    cached_key, report = entry
    if cached_key != current_key:
        return  # Ignore stale download from previous filter selection

    count_text = str(report.record_count) if report.record_count is not None else "unknown"
    st.caption(
        f"Ready: `{report.filename}` · Records: `{count_text}` · Time field: `{report.time_field}`"
    )
    if report.record_count == 0:
        st.info(
            "Zero telemetry records matched these filters. The download contains a valid "
            "header row or explanatory empty-dataset summary."
        )
    st.download_button(
        label=download_label,
        data=report.content,
        file_name=report.filename,
        mime=mime_type,
        key=widget_key,
        width="stretch",
    )


def render_report_panel(
    client: DashboardApiClient,
    recent_payload: Mapping[str, Any] | None = None,
    latest_payload: Mapping[str, Any] | None = None,
) -> None:
    """Render report filters and on-demand CSV / TXT download controls."""
    import streamlit as st

    st.subheader("Reports & Exports")
    st.caption(
        "Generate downloadable CSV telemetry exports and plain-text summary reports directly "
        "from persisted SQLite storage via the FastAPI backend. Filtering uses server ingestion "
        "time (`received_at`, inclusive UTC), distinct from sensor measurement time (`timestamp`)."
    )

    devices = extract_available_devices(recent_payload, latest_payload)
    device_options = [ALL_DEVICES_LABEL] + devices

    col_dev, col_toggle = st.columns([2, 1])
    with col_dev:
        selected_label = st.selectbox(
            "Device filter",
            options=device_options,
            index=0,
            help="Derived from observed backend telemetry. Select 'All devices' to include every node.",
            key="report_device_filter",
        )
    with col_toggle:
        use_date_filter = st.toggle(
            "Filter by UTC date range",
            value=False,
            help="When enabled, filters received_at inclusively from 00:00:00Z to 23:59:59Z.",
            key="report_use_date_filter",
        )

    today_utc = datetime.now(timezone.utc).date()
    start_date: date | None = None
    end_date: date | None = None
    if use_date_filter:
        c_start, c_end = st.columns(2)
        with c_start:
            start_date = st.date_input("Start date (UTC)", value=today_utc, key="report_start_date")
        with c_end:
            end_date = st.date_input("End date (UTC)", value=today_utc, key="report_end_date")

    start_iso, end_iso, range_error = build_utc_range_params(use_date_filter, start_date, end_date)
    device_param = None if selected_label == ALL_DEVICES_LABEL else selected_label
    current_key = (device_param, start_iso, end_iso)

    if range_error:
        st.error(range_error)
        return

    col_csv, col_txt = st.columns(2)
    with col_csv:
        with st.container(border=True):
            st.markdown("**CSV Telemetry Export**")
            st.caption("17-column UTF-8 table (`text/csv`) with formula-injection protection.")
            if st.button("Generate CSV Report", key="btn_generate_csv", width="stretch"):
                try:
                    with st.spinner("Requesting telemetry CSV from backend..."):
                        csv_report = client.download_telemetry_csv(
                            device_id=device_param,
                            start_time=start_iso,
                            end_time=end_iso,
                        )
                    st.session_state[_CSV_STATE_KEY] = (current_key, csv_report)
                except DashboardApiError as exc:
                    st.session_state.pop(_CSV_STATE_KEY, None)
                    st.error(format_report_error(exc))

            _render_download_result(
                st,
                st.session_state.get(_CSV_STATE_KEY),
                current_key,
                download_label="Download Telemetry CSV",
                mime_type="text/csv",
                widget_key="dl_telemetry_csv",
            )

    with col_txt:
        with st.container(border=True):
            st.markdown("**Plain-Text Summary Report**")
            st.caption("6-section UTF-8 report (`text/plain`) with stats, classification & alerts.")
            if st.button("Generate TXT Report", key="btn_generate_txt", width="stretch"):
                try:
                    with st.spinner("Requesting summary TXT report from backend..."):
                        txt_report = client.download_summary_txt(
                            device_id=device_param,
                            start_time=start_iso,
                            end_time=end_iso,
                        )
                    st.session_state[_TXT_STATE_KEY] = (current_key, txt_report)
                except DashboardApiError as exc:
                    st.session_state.pop(_TXT_STATE_KEY, None)
                    st.error(format_report_error(exc))

            _render_download_result(
                st,
                st.session_state.get(_TXT_STATE_KEY),
                current_key,
                download_label="Download Summary Report",
                mime_type="text/plain",
                widget_key="dl_summary_txt",
            )
