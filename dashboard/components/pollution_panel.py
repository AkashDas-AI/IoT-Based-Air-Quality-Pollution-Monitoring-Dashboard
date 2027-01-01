"""Pollution classification panel displaying backend results only.

Does NOT recalculate thresholds or present project-defined categories as
official CPCB National AQI.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from ..utils.formatting import (
    NOT_AVAILABLE,
    format_pm10,
    format_pm2_5,
    format_utc_timestamp,
)


@dataclass(frozen=True)
class PollutionSummary:
    category: str
    status: str
    classification_type: str
    severity_rank: str
    pm2_5_text: str
    pm10_text: str
    message: str
    evaluated_at: str
    official_aqi_label: str = "Official CPCB AQI: Unavailable"


def build_pollution_summary(snapshot: Mapping[str, Any] | None) -> PollutionSummary:
    """Build a presentation-only summary from the backend classification object."""
    if not isinstance(snapshot, Mapping) or not isinstance(
        snapshot.get("pollution_classification"), Mapping
    ):
        return PollutionSummary(
            category=NOT_AVAILABLE,
            status="unavailable",
            classification_type="Project-Defined Educational Classification",
            severity_rank=NOT_AVAILABLE,
            pm2_5_text=NOT_AVAILABLE,
            pm10_text=NOT_AVAILABLE,
            message="No classification available from backend yet.",
            evaluated_at=NOT_AVAILABLE,
        )

    cls = snapshot["pollution_classification"]
    raw_status = str(cls.get("status") or "unknown")
    raw_cat = cls.get("category")
    if raw_status == "classified" and isinstance(raw_cat, str) and raw_cat.strip():
        cat = raw_cat
    elif raw_status == "insufficient_data":
        cat = "Insufficient Data"
    elif raw_status == "invalid_input":
        cat = "Invalid Data"
    else:
        cat = NOT_AVAILABLE

    rank_val = cls.get("severity_rank")
    rank_txt = str(rank_val) if isinstance(rank_val, int) and not isinstance(rank_val, bool) else NOT_AVAILABLE
    cls_type_raw = cls.get("classification_type")
    cls_type_label = (
        "Project-Defined Educational Classification"
        if cls_type_raw == "project_defined_educational"
        else str(cls_type_raw or NOT_AVAILABLE)
    )

    return PollutionSummary(
        category=cat,
        status=raw_status,
        classification_type=cls_type_label,
        severity_rank=rank_txt,
        pm2_5_text=format_pm2_5(cls.get("pm2_5")),
        pm10_text=format_pm10(cls.get("pm10")),
        message=str(cls.get("message") or NOT_AVAILABLE),
        evaluated_at=format_utc_timestamp(cls.get("evaluated_at")),
    )


def render_pollution_panel(snapshot: Mapping[str, Any] | None) -> None:
    """Render the project-defined educational pollution classification panel."""
    import streamlit as st

    summary = build_pollution_summary(snapshot)
    st.subheader("Pollution Classification")
    with st.container(border=True):
        c1, c2 = st.columns([2, 1])
        with c1:
            st.markdown(f"#### {summary.category}")
            st.caption(
                f"**{summary.classification_type}** · "
                f"Severity Rank: **{summary.severity_rank}** · "
                f"Status: `{summary.status}`"
            )
            st.write(summary.message)
        with c2:
            st.info(summary.official_aqi_label)
            st.caption(
                f"PM2.5 used: **{summary.pm2_5_text}**  \n"
                f"PM10 used: **{summary.pm10_text}**  \n"
                f"Evaluated: {summary.evaluated_at}"
            )
