"""Backend connection, telemetry freshness, and device/source status panel.

Pure evaluation helpers are separated from Streamlit rendering for clean unit
testing. Freshness is always computed from backend-provided ``received_at``
using timezone-aware UTC comparisons.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from ..utils.formatting import NOT_AVAILABLE, format_utc_timestamp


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


@dataclass(frozen=True)
class BackendStatus:
    state: str  # "online" | "degraded" | "unavailable" | "invalid_response"
    label: str
    detail: str
    version: str = NOT_AVAILABLE
    database_status: str = NOT_AVAILABLE


@dataclass(frozen=True)
class TelemetryStatus:
    state: str  # "fresh" | "stale" | "no_data" | "invalid_response" | "unavailable"
    label: str
    detail: str
    device_id: str = NOT_AVAILABLE
    source_type: str = NOT_AVAILABLE
    sensor_timestamp: str = NOT_AVAILABLE
    received_at: str = NOT_AVAILABLE
    age_seconds: float | None = None


def evaluate_backend_status(
    health_payload: Mapping[str, Any] | None,
    health_error: str | None = None,
) -> BackendStatus:
    """Derive backend connection status strictly from the actual health response."""
    if health_error is not None:
        return BackendStatus(
            state="unavailable",
            label="Backend Unavailable",
            detail=health_error,
        )
    if not isinstance(health_payload, Mapping):
        return BackendStatus(
            state="invalid_response",
            label="Invalid Backend Response",
            detail="Health response was missing or malformed.",
        )
    raw_status = health_payload.get("status")
    version = str(health_payload.get("version") or NOT_AVAILABLE)
    db_status = str(health_payload.get("database_status") or NOT_AVAILABLE)
    if raw_status == "ok":
        return BackendStatus(
            state="online",
            label="Backend Online",
            detail=f"FastAPI service responding (v{version}).",
            version=version,
            database_status=db_status,
        )
    if isinstance(raw_status, str) and raw_status.strip():
        return BackendStatus(
            state="degraded",
            label=f"Backend Status: {raw_status}",
            detail=f"Health endpoint reported non-ok status '{raw_status}'.",
            version=version,
            database_status=db_status,
        )
    return BackendStatus(
        state="invalid_response",
        label="Invalid Backend Response",
        detail="Health payload missing valid 'status' field.",
        version=version,
        database_status=db_status,
    )


def evaluate_telemetry_freshness(
    latest_payload: Mapping[str, Any] | None,
    latest_error: str | None = None,
    *,
    stale_after_seconds: int = 30,
    now_utc: datetime | None = None,
) -> TelemetryStatus:
    """Compute telemetry availability and freshness strictly from ``received_at``."""
    if latest_error is not None:
        return TelemetryStatus(
            state="unavailable",
            label="Telemetry Unavailable",
            detail=latest_error,
        )
    if not isinstance(latest_payload, Mapping) or "found" not in latest_payload:
        return TelemetryStatus(
            state="invalid_response",
            label="Invalid Telemetry Response",
            detail="Latest telemetry response did not match the expected contract.",
        )
    if latest_payload.get("found") is not True:
        return TelemetryStatus(
            state="no_data",
            label="No Telemetry Received",
            detail="Waiting for the simulator or ESP32 device to send a reading.",
        )

    snapshot = latest_payload.get("data")
    if not isinstance(snapshot, Mapping) or not isinstance(snapshot.get("data"), Mapping):
        return TelemetryStatus(
            state="invalid_response",
            label="Invalid Telemetry Response",
            detail="Latest telemetry snapshot is missing valid record data.",
        )

    record = snapshot["data"]
    device_id = str(record.get("device_id") or NOT_AVAILABLE)
    raw_source = record.get("source_type")
    if raw_source == "simulated":
        source_label = "simulated (Virtual Simulator)"
    elif raw_source == "esp32":
        source_label = "esp32 (Physical Hardware)"
    else:
        source_label = NOT_AVAILABLE

    sensor_ts_fmt = format_utc_timestamp(record.get("timestamp"))
    received_raw = snapshot.get("received_at")
    received_fmt = format_utc_timestamp(received_raw)
    received_dt = _parse_utc(received_raw)

    if received_dt is None:
        return TelemetryStatus(
            state="invalid_response",
            label="Invalid Telemetry Timestamp",
            detail="Backend receipt timestamp ('received_at') is missing or not valid UTC.",
            device_id=device_id,
            source_type=source_label,
            sensor_timestamp=sensor_ts_fmt,
            received_at=received_fmt,
        )

    ref_now = now_utc if now_utc is not None else datetime.now(timezone.utc)
    if ref_now.tzinfo is None or ref_now.utcoffset() != timedelta(0):
        ref_now = ref_now.astimezone(timezone.utc)
    age = max(0.0, (ref_now - received_dt).total_seconds())

    if age > stale_after_seconds:
        return TelemetryStatus(
            state="stale",
            label="Telemetry Stale",
            detail=f"Last reading received {int(age)}s ago (threshold: {stale_after_seconds}s).",
            device_id=device_id,
            source_type=source_label,
            sensor_timestamp=sensor_ts_fmt,
            received_at=received_fmt,
            age_seconds=age,
        )

    return TelemetryStatus(
        state="fresh",
        label="Telemetry Live",
        detail=f"Last reading received {int(age)}s ago.",
        device_id=device_id,
        source_type=source_label,
        sensor_timestamp=sensor_ts_fmt,
        received_at=received_fmt,
        age_seconds=age,
    )


def render_status_panel(
    backend_status: BackendStatus,
    telemetry_status: TelemetryStatus,
) -> None:
    """Render backend health, telemetry freshness, and device/source information."""
    import streamlit as st

    col_api, col_tel, col_dev = st.columns(3)

    with col_api:
        with st.container(border=True):
            st.markdown("**Backend Connection**")
            if backend_status.state == "online":
                st.success(f"{backend_status.label} (v{backend_status.version})")
            elif backend_status.state == "degraded":
                st.warning(backend_status.label)
            else:
                st.error(backend_status.label)
            db_note = (
                f" · DB: `{backend_status.database_status}`"
                if backend_status.database_status != NOT_AVAILABLE
                else ""
            )
            st.caption(f"{backend_status.detail}{db_note}")

    with col_tel:
        with st.container(border=True):
            st.markdown("**Telemetry Freshness**")
            if telemetry_status.state == "fresh":
                st.success(telemetry_status.label)
            elif telemetry_status.state == "stale":
                st.warning(telemetry_status.label)
            elif telemetry_status.state == "no_data":
                st.info(telemetry_status.label)
            else:
                st.error(telemetry_status.label)
            st.caption(telemetry_status.detail)

    with col_dev:
        with st.container(border=True):
            st.markdown("**Device & Source**")
            st.write(f"**Device ID:** `{telemetry_status.device_id}`")
            st.write(f"**Source:** {telemetry_status.source_type}")
            st.caption(
                f"Sensor: {telemetry_status.sensor_timestamp} | "
                f"Received: {telemetry_status.received_at}"
            )
