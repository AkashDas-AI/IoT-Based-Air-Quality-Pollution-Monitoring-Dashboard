"""Streamlit dashboard entry point (Phase 7 - Task 4).

Run locally with:
    .\\.venv\\Scripts\\python.exe -m streamlit run dashboard/app.py

Communicates strictly with the FastAPI backend over HTTP REST via
``DashboardApiClient`` — zero backend module imports.

Project Author: Akash Das
"""

from __future__ import annotations

import atexit
from datetime import datetime, timezone
from typing import Any

import streamlit as st

from dashboard.components.metric_cards import render_metric_cards
from dashboard.components.pollution_panel import render_pollution_panel
from dashboard.components.status_panel import (
    evaluate_backend_status,
    evaluate_telemetry_freshness,
    render_status_panel,
)
from dashboard.config import DashboardConfig
from dashboard.services.api_client import DashboardApiClient, DashboardApiError


@st.cache_resource
def _get_api_client(base_url: str, timeout_seconds: float) -> DashboardApiClient:
    cfg = DashboardConfig(api_base_url=base_url, request_timeout_seconds=timeout_seconds)
    client = DashboardApiClient(config=cfg)
    atexit.register(client.close)
    return client


def _fetch_overview_data(
    client: DashboardApiClient,
) -> tuple[dict[str, Any] | None, str | None, dict[str, Any] | None, str | None]:
    health_data: dict[str, Any] | None = None
    health_error: str | None = None
    latest_data: dict[str, Any] | None = None
    latest_error: str | None = None

    try:
        health_data = client.get_health()
    except DashboardApiError as exc:
        health_error = str(exc)

    try:
        latest_data = client.get_latest_reading()
    except DashboardApiError as exc:
        latest_error = str(exc)

    return health_data, health_error, latest_data, latest_error


def _render_overview_body(client: DashboardApiClient, config: DashboardConfig) -> None:
    health_data, health_error, latest_data, latest_error = _fetch_overview_data(client)
    now_utc = datetime.now(timezone.utc)

    backend_status = evaluate_backend_status(health_data, health_error)
    telemetry_status = evaluate_telemetry_freshness(
        latest_data,
        latest_error,
        stale_after_seconds=config.stale_after_seconds,
        now_utc=now_utc,
    )

    render_status_panel(backend_status, telemetry_status)
    st.divider()

    snapshot = (
        latest_data.get("data")
        if isinstance(latest_data, dict) and latest_data.get("found") is True
        else None
    )
    render_metric_cards(snapshot)
    st.divider()
    render_pollution_panel(snapshot)


def main() -> None:
    st.set_page_config(
        page_title="IoT Air Quality & Pollution Monitoring Dashboard",
        layout="wide",
    )

    st.title("IoT Air Quality & Pollution Monitoring Dashboard")
    st.caption(
        "Simulation-first local monitoring dashboard · Author: Akash Das · "
        "In-memory backend storage (SQLite persistence planned for Phase 8)"
    )

    try:
        config = DashboardConfig.from_env()
    except ValueError as exc:
        st.error(f"Dashboard configuration error: {exc}")
        st.stop()
        return

    with st.sidebar:
        st.header("Controls")
        auto_refresh = st.toggle(
            "Auto-refresh",
            value=False,
            help=f"Queries FastAPI every {config.refresh_interval_seconds}s using Streamlit fragments.",
        )
        if st.button("Refresh Now", use_container_width=True):
            st.rerun()
        st.divider()
        st.caption(f"API: `{config.api_base_url}`")
        st.caption(f"Timeout: `{config.request_timeout_seconds}s`")
        st.caption(f"Stale after: `{config.stale_after_seconds}s`")

    client = _get_api_client(config.api_base_url, config.request_timeout_seconds)

    if auto_refresh and hasattr(st, "fragment"):
        @st.fragment(run_every=config.refresh_interval_seconds)
        def _live_fragment() -> None:
            _render_overview_body(client, config)

        _live_fragment()
    else:
        _render_overview_body(client, config)

    st.divider()
    st.caption(
        "Phase 7 Task 4 foundation view · Full alert widgets and Plotly charts "
        "are planned for Task 5 · External notifications and physical ESP32 hardware "
        "are not implemented."
    )


if __name__ == "__main__":
    main()
