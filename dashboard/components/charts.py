"""Historical Plotly charts built from ``GET /api/v1/readings/recent``.

Displays the bounded recent telemetry window returned by the backend (SQLite-backed).
Missing measurements remain ``None`` (plotted as gaps, never replaced with ``0``).
Does NOT recalculate pollution classifications or invent historical records.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import math
from typing import Any

import plotly.graph_objects as go

CHART_SPECS: tuple[tuple[str, str, str], ...] = (
    ("pm2_5", "PM2.5 Concentration", "µg/m³"),
    ("pm10", "PM10 Concentration", "µg/m³"),
    ("pm1_0", "PM1.0 Concentration", "µg/m³"),
    ("temperature", "Temperature", "°C"),
    ("humidity", "Relative Humidity", "%"),
)


def _parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    norm = text[:-1] + "+00:00" if text.endswith("Z") else text
    try:
        parsed = datetime.fromisoformat(norm)
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        return None
    return parsed.astimezone(timezone.utc)


def _safe_float(value: Any) -> float | None:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    return float(value)


def extract_chart_series(recent_payload: Mapping[str, Any] | None) -> list[dict[str, Any]]:
    """Extract chronologically sorted chart points from a ``/readings/recent`` payload."""
    if not isinstance(recent_payload, Mapping):
        return []
    items = recent_payload.get("items")
    if not isinstance(items, list):
        return []

    points: list[tuple[datetime, int, dict[str, Any]]] = []
    for idx, item in enumerate(items):
        if not isinstance(item, Mapping):
            continue
        data = item.get("data")
        if not isinstance(data, Mapping):
            continue
        ts_raw = data.get("timestamp") or item.get("received_at")
        ts_dt = _parse_utc(ts_raw)
        if ts_dt is None:
            continue

        cls = item.get("pollution_classification")
        cls_cat = (
            cls.get("category")
            if isinstance(cls, Mapping) and cls.get("status") == "classified"
            else None
        )
        cls_rank = (
            cls.get("severity_rank")
            if isinstance(cls, Mapping) and cls.get("status") == "classified"
            else None
        )

        points.append(
            (
                ts_dt,
                idx,
                {
                    "timestamp": ts_dt,
                    "timestamp_iso": ts_dt.strftime("%Y-%m-%d %H:%M:%S UTC"),
                    "device_id": str(data.get("device_id") or "N/A"),
                    "pm2_5": _safe_float(data.get("pm2_5")),
                    "pm10": _safe_float(data.get("pm10")),
                    "pm1_0": _safe_float(data.get("pm1_0")),
                    "temperature": _safe_float(data.get("temperature")),
                    "humidity": _safe_float(data.get("humidity")),
                    "classification_category": cls_cat if isinstance(cls_cat, str) else None,
                    "classification_rank": (
                        cls_rank
                        if isinstance(cls_rank, int) and not isinstance(cls_rank, bool)
                        else None
                    ),
                },
            )
        )

    points.sort(key=lambda pair: (pair[0], pair[1]))
    return [entry for _, _, entry in points]


def build_metric_figure(
    series: list[dict[str, Any]],
    field: str,
    title: str,
    unit: str,
) -> go.Figure | None:
    """Build a Plotly line chart for one metric; return ``None`` if no valid values exist."""
    valid_count = sum(1 for p in series if p.get(field) is not None)
    if valid_count == 0:
        return None

    x_vals = [p["timestamp"] for p in series]
    y_vals = [p.get(field) for p in series]
    devices = [p["device_id"] for p in series]

    fig = go.Figure(
        data=[
            go.Scatter(
                x=x_vals,
                y=y_vals,
                mode="lines+markers" if valid_count > 1 else "markers",
                connectgaps=False,
                name=title,
                line=dict(color="#2DD4BF", width=2.2),
                marker=dict(size=6, color="#2DD4BF"),
                customdata=devices,
                hovertemplate=(
                    "%{x|%Y-%m-%d %H:%M:%S UTC}<br>"
                    f"{title}: %{{y:.1f}} {unit}<br>"
                    "Device: %{customdata}<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        template="plotly_dark",
        title=f"{title} ({unit}) — Persisted Telemetry History",
        xaxis_title="Measurement Timestamp (UTC)",
        yaxis_title=f"{title} ({unit})",
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E6EDF3"),
        margin=dict(l=48, r=24, t=54, b=48),
        height=340,
        xaxis=dict(gridcolor="rgba(255,255,255,0.08)", showline=True, linecolor="rgba(255,255,255,0.16)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.08)", showline=True, linecolor="rgba(255,255,255,0.16)"),
    )
    return fig


def build_classification_figure(series: list[dict[str, Any]]) -> go.Figure | None:
    """Plot backend-provided project-defined classification ranks over time."""
    valid = [p for p in series if p.get("classification_rank") is not None and p.get("classification_category")]
    if not valid:
        return None

    fig = go.Figure(
        data=[
            go.Scatter(
                x=[p["timestamp"] for p in valid],
                y=[p["classification_rank"] for p in valid],
                mode="lines+markers" if len(valid) > 1 else "markers",
                name="Project-Defined Category",
                text=[p["classification_category"] for p in valid],
                hovertemplate=(
                    "%{x|%Y-%m-%d %H:%M:%S UTC}<br>"
                    "Category: %{text} (rank %{y})<extra></extra>"
                ),
            )
        ]
    )
    fig.update_layout(
        template="plotly_dark",
        title="Pollution Classification History (Project-Defined Educational)",
        xaxis_title="Measurement Timestamp (UTC)",
        yaxis_title="Category Rank (1=Good .. 5=Hazardous)",
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E6EDF3"),
        xaxis=dict(gridcolor="rgba(255,255,255,0.08)", showline=True, linecolor="rgba(255,255,255,0.16)"),
        yaxis=dict(
            gridcolor="rgba(255,255,255,0.08)",
            showline=True,
            linecolor="rgba(255,255,255,0.16)",
            tickmode="array",
            tickvals=[1, 2, 3, 4, 5],
            ticktext=["Good", "Moderate", "Poor", "Very Poor", "Hazardous"],
        ),
        margin=dict(l=48, r=24, t=54, b=48),
        height=340,
    )
    return fig


def render_historical_charts(
    recent_payload: Mapping[str, Any] | None,
    recent_error: str | None,
    limit: int,
) -> None:
    """Render tabbed historical Plotly visualizations from persisted backend telemetry."""
    import streamlit as st

    storage_mode = (
        str(recent_payload.get("storage_mode"))
        if isinstance(recent_payload, Mapping) and recent_payload.get("storage_mode")
        else "unknown"
    )
    st.subheader("Historical Telemetry Charts (Persisted Telemetry History)")
    st.caption(
        f"Showing up to `{limit}` most recent accepted records from backend storage "
        f"(`storage_mode: {storage_mode}`). Plotted on sensor measurement timestamps "
        "(`timestamp`, falling back to server `received_at` when absent)."
    )

    if recent_error is not None:
        st.error(f"Unable to load recent telemetry for charts: {recent_error}")
        return

    series = extract_chart_series(recent_payload)
    if not series:
        st.info("No persisted telemetry records with valid UTC timestamps available yet.")
        return

    tab_labels = [title for _, title, _ in CHART_SPECS] + ["Classification History"]
    tabs = st.tabs(tab_labels)

    for tab, (field, title, unit) in zip(tabs[: len(CHART_SPECS)], CHART_SPECS):
        with tab:
            fig = build_metric_figure(series, field, title, unit)
            if fig is None:
                st.info(f"No valid {title} observations in the fetched telemetry window.")
            else:
                st.plotly_chart(fig, width="stretch")

    with tabs[-1]:
        cls_fig = build_classification_figure(series)
        if cls_fig is None:
            st.info("No classified telemetry records available in the fetched window.")
        else:
            st.plotly_chart(cls_fig, width="stretch")
