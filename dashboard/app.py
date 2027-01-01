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

from dashboard.components.alert_panel import render_alert_panel
from dashboard.components.charts import render_historical_charts
from dashboard.components.metric_cards import render_metric_cards
from dashboard.components.pollution_panel import render_pollution_panel
from dashboard.components.report_panel import render_report_panel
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
    recent_limit: int,
) -> dict[str, Any]:
    results: dict[str, Any] = {
        "health": None,
        "health_error": None,
        "latest": None,
        "latest_error": None,
        "recent": None,
        "recent_error": None,
        "active_alerts": None,
        "active_alerts_error": None,
        "alert_history": None,
        "alert_history_error": None,
    }

    for key, err_key, fn in (
        ("health", "health_error", client.get_health),
        ("latest", "latest_error", client.get_latest_reading),
        ("recent", "recent_error", lambda: client.get_recent_readings(limit=recent_limit)),
        ("active_alerts", "active_alerts_error", client.get_active_alerts),
        ("alert_history", "alert_history_error", client.get_alert_history),
    ):
        try:
            results[key] = fn()
        except DashboardApiError as exc:
            results[err_key] = str(exc)

    return results


def _render_overview_body(
    client: DashboardApiClient,
    config: DashboardConfig,
    recent_limit: int,
) -> None:
    data = _fetch_overview_data(client, recent_limit=recent_limit)
    now_utc = datetime.now(timezone.utc)

    backend_status = evaluate_backend_status(data["health"], data["health_error"])
    telemetry_status = evaluate_telemetry_freshness(
        data["latest"],
        data["latest_error"],
        stale_after_seconds=config.stale_after_seconds,
        now_utc=now_utc,
    )

    render_status_panel(backend_status, telemetry_status)
    st.divider()

    latest_payload = data["latest"]
    snapshot = (
        latest_payload.get("data")
        if isinstance(latest_payload, dict) and latest_payload.get("found") is True
        else None
    )
    render_metric_cards(snapshot)
    st.divider()
    render_pollution_panel(snapshot)
    st.divider()
    render_alert_panel(
        client=client,
        active_payload=data["active_alerts"],
        active_error=data["active_alerts_error"],
        history_payload=data["alert_history"],
        history_error=data["alert_history_error"],
    )
    st.divider()
    render_historical_charts(
        recent_payload=data["recent"],
        recent_error=data["recent_error"],
        limit=recent_limit,
    )
    st.divider()
    render_report_panel(
        client=client,
        recent_payload=data["recent"],
        latest_payload=data["latest"],
    )


def main() -> None:
    st.set_page_config(
        page_title="IoT Air Quality & Pollution Monitoring Dashboard",
        layout="wide",
    )
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.5rem;
            padding-bottom: 2rem;
            max-width: 1400px;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.65rem;
            font-weight: 600;
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.85rem;
            opacity: 0.85;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("IoT Air Quality & Pollution Monitoring Dashboard")
    st.caption(
        "Simulation-first local monitoring dashboard · Author: Akash Das · "
        "SQLite-backed FastAPI persistence"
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
        recent_limit = st.slider(
            "Recent telemetry window",
            min_value=10,
            max_value=100,
            value=50,
            step=10,
            help="Bounded recent records requested from GET /api/v1/readings/recent (max 100).",
        )
        if st.button("Refresh Now", width="stretch"):
            st.rerun()
        st.divider()
        st.caption(f"API: `{config.api_base_url}`")
        st.caption(f"Timeout: `{config.request_timeout_seconds}s`")
        st.caption(f"Stale after: `{config.stale_after_seconds}s`")

    client = _get_api_client(config.api_base_url, config.request_timeout_seconds)

    if auto_refresh and hasattr(st, "fragment"):
        @st.fragment(run_every=config.refresh_interval_seconds)
        def _live_fragment() -> None:
            _render_overview_body(client, config, recent_limit=recent_limit)

        _live_fragment()
    else:
        _render_overview_body(client, config, recent_limit=recent_limit)

    st.divider()
    st.caption(
        "Phase 9 dashboard · SQLite-backed FastAPI persistence & CSV/TXT reports · "
        "External notifications and physical ESP32 hardware are not implemented."
    )


if __name__ == "__main__":
    main()
