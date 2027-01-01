"""Active alerts, acknowledgement controls, and resolved alert history panel.

Displays backend alert records directly via ``DashboardApiClient`` without
duplicating alert rules, severities, or notification claims.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..services.api_client import DashboardApiClient, DashboardApiError
from ..utils.formatting import (
    NOT_AVAILABLE,
    format_acknowledgement_status,
    format_alert_severity,
    format_alert_status,
    format_triggering_pm,
    format_utc_timestamp,
)


def build_alert_rows(alerts: list[Mapping[str, Any]] | None) -> list[dict[str, Any]]:
    """Normalize backend alert dicts into presentation-ready rows."""
    if not isinstance(alerts, list):
        return []
    rows: list[dict[str, Any]] = []
    for item in alerts:
        if not isinstance(item, Mapping):
            continue
        raw_status = str(item.get("status") or "").strip().lower()
        raw_sev = str(item.get("severity") or "").strip().lower()
        rank = item.get("severity_rank")
        rows.append(
            {
                "alert_id": str(item.get("alert_id") or NOT_AVAILABLE),
                "device_id": str(item.get("device_id") or NOT_AVAILABLE),
                "raw_severity": raw_sev,
                "severity": format_alert_severity(item.get("severity")),
                "severity_rank": str(rank) if isinstance(rank, int) and not isinstance(rank, bool) else NOT_AVAILABLE,
                "pollution_category": str(item.get("pollution_category") or NOT_AVAILABLE),
                "triggering_pm": format_triggering_pm(item.get("triggering_pollutant_values")),
                "triggered_at": format_utc_timestamp(item.get("triggered_at")),
                "last_observed_at": format_utc_timestamp(item.get("last_observed_at")),
                "resolved_at": format_utc_timestamp(item.get("resolved_at")),
                "message": str(item.get("message") or NOT_AVAILABLE),
                "raw_status": raw_status,
                "status": format_alert_status(item.get("status")),
                "acknowledgement": format_acknowledgement_status(item.get("acknowledged_at")),
                "notification_status": str(item.get("notification_status") or "not_sent"),
            }
        )
    return rows


def classify_ack_feedback(result: Mapping[str, Any]) -> tuple[str, str]:
    """Map an acknowledgement API response into ``(level, user_message)``."""
    http_status = result.get("http_status")
    ack_status = result.get("status")
    msg = str(result.get("message") or ack_status or "Acknowledgement processed.")
    if http_status == 200 and ack_status == "acknowledged":
        return "success", f"Alert acknowledged: {msg}"
    if http_status == 200 and ack_status == "already_acknowledged":
        return "info", f"Already acknowledged: {msg}"
    if http_status == 404 or ack_status == "not_found":
        return "warning", f"Alert not found: {msg}"
    if http_status == 409 or ack_status == "already_resolved":
        return "warning", f"Alert already resolved: {msg}"
    return "error", f"Acknowledgement rejected (HTTP {http_status}): {msg}"


def _render_severity_badge(st: Any, row: Mapping[str, Any]) -> None:
    label = (
        f"**{row['severity']}** (rank {row['severity_rank']}) · "
        f"{row['pollution_category']} · `{row['device_id']}`"
    )
    sev = row["raw_severity"]
    if sev == "critical":
        st.error(label)
    elif sev in {"high", "medium"}:
        st.warning(label)
    else:
        st.info(label)


def render_alert_panel(
    client: DashboardApiClient,
    active_payload: Mapping[str, Any] | None,
    active_error: str | None,
    history_payload: Mapping[str, Any] | None,
    history_error: str | None,
) -> None:
    """Render active alerts with acknowledgement controls and resolved history."""
    import streamlit as st

    st.subheader("Active Alerts & Acknowledgement")
    feedback = st.session_state.pop("alert_ack_feedback", None)
    if isinstance(feedback, tuple) and len(feedback) == 2:
        level, text = feedback
        if level == "success":
            st.success(text)
        elif level == "info":
            st.info(text)
        elif level == "warning":
            st.warning(text)
        else:
            st.error(text)

    if active_error is not None:
        st.error(f"Unable to load active alerts: {active_error}")
    elif not isinstance(active_payload, Mapping) or not isinstance(active_payload.get("alerts"), list):
        st.error("Invalid active alerts response from backend.")
    else:
        active_rows = build_alert_rows(active_payload["alerts"])
        if not active_rows:
            st.info("No active pollution alerts. (External notifications: not implemented)")
        else:
            for row in active_rows:
                with st.container(border=True):
                    left, right = st.columns([4, 1])
                    with left:
                        _render_severity_badge(st, row)
                        st.write(row["message"])
                        st.caption(
                            f"Alert ID: `{row['alert_id']}` · Status: **{row['status']}** · "
                            f"{row['acknowledgement']} · Notification: `{row['notification_status']}`"
                        )
                        st.caption(
                            f"Trigger: {row['triggering_pm']} · "
                            f"Triggered: {row['triggered_at']} · "
                            f"Last observed: {row['last_observed_at']}"
                        )
                    with right:
                        if row["raw_status"] == "active" and row["alert_id"] != NOT_AVAILABLE:
                            btn_key = f"ack_btn_{row['alert_id']}"
                            if st.button("Acknowledge", key=btn_key, width="stretch"):
                                try:
                                    res = client.acknowledge_alert(row["alert_id"])
                                    st.session_state["alert_ack_feedback"] = classify_ack_feedback(res)
                                except DashboardApiError as exc:
                                    st.session_state["alert_ack_feedback"] = (
                                        "error",
                                        f"Failed to acknowledge alert: {exc}",
                                    )
                                st.rerun()
                        else:
                            st.caption("Already acknowledged")

    st.divider()
    st.subheader("Alert History (Resolved)")
    if history_error is not None:
        st.error(f"Unable to load alert history: {history_error}")
    elif not isinstance(history_payload, Mapping) or not isinstance(history_payload.get("alerts"), list):
        st.error("Invalid alert history response from backend.")
    else:
        hist_rows = build_alert_rows(history_payload["alerts"])
        storage_mode = str(history_payload.get("storage_mode") or "unknown")
        ordering = str(history_payload.get("ordering") or "oldest_to_newest")
        max_entries = history_payload.get("max_history_entries", NOT_AVAILABLE)
        st.caption(
            f"Storage: `{storage_mode}` · Ordering: `{ordering}` · "
            f"Max entries: `{max_entries}` · External notifications are not sent."
        )
        if not hist_rows:
            st.info("No resolved alerts recorded yet.")
        else:
            table_data = [
                {
                    "ID": f"{r['alert_id'][:8]}…" if len(r["alert_id"]) > 10 else r["alert_id"],
                    "Device": r["device_id"],
                    "Severity": r["severity"],
                    "Category": r["pollution_category"],
                    "Trigger PM": r["triggering_pm"],
                    "Triggered": r["triggered_at"],
                    "Resolved": r["resolved_at"],
                    "Status": r["status"],
                    "Full Alert ID": r["alert_id"],
                    "Notification": r["notification_status"],
                }
                for r in hist_rows
            ]
            st.dataframe(table_data, width="stretch", hide_index=True)
