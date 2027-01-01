"""Live measurement and status KPI cards (no charts or full alert widgets).

Uses existing formatters from ``dashboard.utils.formatting``.
Missing readings always display ``N/A`` — never ``0``.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..utils.formatting import (
    NOT_AVAILABLE,
    format_humidity,
    format_pm10,
    format_pm1_0,
    format_pm2_5,
    format_temperature,
)


@dataclass(frozen=True)
class MetricCard:
    label: str
    value: str
    help_text: str


def build_metric_cards(snapshot: Mapping[str, Any] | None) -> list[MetricCard]:
    """Build the seven required KPI card descriptors from a latest snapshot."""
    if not isinstance(snapshot, Mapping) or not isinstance(snapshot.get("data"), Mapping):
        return [
            MetricCard("PM2.5", NOT_AVAILABLE, "Particulate matter ≤ 2.5 µm (µg/m³)"),
            MetricCard("PM10", NOT_AVAILABLE, "Particulate matter ≤ 10 µm (µg/m³)"),
            MetricCard("PM1.0", NOT_AVAILABLE, "Particulate matter ≤ 1.0 µm (µg/m³)"),
            MetricCard("Temperature", NOT_AVAILABLE, "Ambient temperature (°C)"),
            MetricCard("Relative Humidity", NOT_AVAILABLE, "Relative humidity (%)"),
            MetricCard("Pollution Classification", NOT_AVAILABLE, "Project-defined educational classification (not official CPCB AQI)"),
            MetricCard("Alert Status", NOT_AVAILABLE, "Summary status from latest classification; see Active Alerts below"),
        ]

    data = snapshot["data"]
    classification = snapshot.get("pollution_classification")
    cls_status = classification.get("status") if isinstance(classification, Mapping) else None
    cls_cat = classification.get("category") if isinstance(classification, Mapping) else None

    if cls_status == "classified" and isinstance(cls_cat, str) and cls_cat.strip():
        cls_display = cls_cat
        alert_summary = "No Alert" if cls_cat == "Good" else f"Review ({cls_cat})"
    elif cls_status == "insufficient_data":
        cls_display = "Insufficient Data"
        alert_summary = NOT_AVAILABLE
    elif cls_status == "invalid_input":
        cls_display = "Invalid Data"
        alert_summary = NOT_AVAILABLE
    else:
        cls_display = NOT_AVAILABLE
        alert_summary = NOT_AVAILABLE

    return [
        MetricCard("PM2.5", format_pm2_5(data.get("pm2_5")), "Particulate matter ≤ 2.5 µm (µg/m³)"),
        MetricCard("PM10", format_pm10(data.get("pm10")), "Particulate matter ≤ 10 µm (µg/m³)"),
        MetricCard("PM1.0", format_pm1_0(data.get("pm1_0")), "Particulate matter ≤ 1.0 µm (µg/m³)"),
        MetricCard("Temperature", format_temperature(data.get("temperature")), "Ambient temperature (°C)"),
        MetricCard("Relative Humidity", format_humidity(data.get("humidity")), "Relative humidity (%)"),
        MetricCard("Pollution Classification", cls_display, "Project-defined educational classification (not official CPCB AQI)"),
        MetricCard("Alert Status", alert_summary, "Summary status from latest classification; see Active Alerts below"),
    ]


def render_metric_cards(snapshot: Mapping[str, Any] | None) -> None:
    """Render the seven measurement/status cards in two clean rows."""
    import streamlit as st

    cards = build_metric_cards(snapshot)
    st.subheader("Live Measurements")
    row_1 = st.columns(5)
    for col, card in zip(row_1, cards[:5]):
        with col:
            with st.container(border=True):
                st.metric(label=card.label, value=card.value, help=card.help_text)

    row_2 = st.columns(2)
    for col, card in zip(row_2, cards[5:]):
        with col:
            with st.container(border=True):
                st.metric(label=card.label, value=card.value, help=card.help_text)
