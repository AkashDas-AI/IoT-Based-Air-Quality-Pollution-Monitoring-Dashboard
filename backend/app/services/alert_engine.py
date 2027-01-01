"""Standalone, deterministic, thread-safe in-memory pollution alert engine.

Consumes Phase 5 ``ClassificationResult`` objects (or equivalent validated
mappings) produced by ``pollution_classifier.py``. Never triggers alerts from
official AQI readiness or raw MQ-135/MQ-2 signals.

Note on scope & durability:
    - In-memory deduplication and history apply within ONE running Python
      process only. All state is lost on process restart.
    - Multi-process coordination and SQLite persistence are deferred to the
      database phase.
    - External notifications (email, SMS, push, webhook) are NOT sent; every
      alert sets ``notification_status = "not_sent"``.

Project Author: Akash Das
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta, timezone
import math
import threading
from typing import Any
from uuid import uuid4

from ..core.alert_config import (
    ALLOWED_SOURCE_TYPES,
    CATEGORY_SEVERITY_MAP,
    DEFAULT_NOTIFICATION_STATUS,
    EXPECTED_CLASSIFICATION_TYPE,
    PARTICULATE_UNIT,
    AlertConfig,
    SeverityDefinition,
)
from ..schemas.alerts import AcknowledgementResult, AlertEvaluationResult, AlertRecord
from .pollution_classifier import ClassificationResult


def _default_clock() -> datetime:
    return datetime.now(timezone.utc)


def _format_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_utc(value: Any) -> tuple[datetime | None, str | None]:
    if isinstance(value, datetime):
        if value.tzinfo is None or value.utcoffset() != timedelta(0):
            return None, "Timestamp must be a timezone-aware UTC datetime."
        return value.astimezone(timezone.utc).replace(microsecond=0), None
    if isinstance(value, str) and value.strip():
        norm = value[:-1] + "+00:00" if value.endswith("Z") else value
        try:
            parsed = datetime.fromisoformat(norm)
        except ValueError:
            return None, "Timestamp string is not valid ISO 8601."
        if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
            return None, "Timestamp string must be timezone-aware UTC ('Z' or '+00:00')."
        return parsed.astimezone(timezone.utc).replace(microsecond=0), None
    return None, "Timestamp must be a UTC datetime or ISO 8601 string."


def _validate_pm_value(name: str, value: Any) -> tuple[float | None, str | None]:
    if value is None:
        return None, None
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None, f"{name} must be a finite number or None."
    if not math.isfinite(value) or value < 0.0:
        return None, f"{name} must be a non-negative finite number or None."
    return float(value), None


def _build_message(
    sev: SeverityDefinition, pm2_5: float | None, pm10: float | None
) -> str:
    pm2_5_txt = "unavailable" if pm2_5 is None else f"{pm2_5} {PARTICULATE_UNIT}"
    pm10_txt = "unavailable" if pm10 is None else f"{pm10} {PARTICULATE_UNIT}"
    return (
        f"Project-defined {sev.severity.capitalize()} alert: particulate classification is "
        f"'{sev.pollution_category}' (PM2.5={pm2_5_txt}, PM10={pm10_txt})."
    )


def _extract_classification(
    classification: ClassificationResult | Mapping[str, Any] | None,
) -> tuple[dict[str, Any] | None, str | None]:
    """Validate and normalize a Phase 5 classification object or mapping."""
    if classification is None:
        return None, "Classification result is missing."
    if isinstance(classification, ClassificationResult):
        data = classification.to_dict()
    elif isinstance(classification, Mapping):
        data = dict(classification)
    else:
        return None, "Classification must be a ClassificationResult or mapping."

    required = (
        "status",
        "classification_type",
        "category",
        "severity_rank",
        "pm2_5",
        "pm10",
        "evaluated_at",
    )
    missing = [k for k in required if k not in data]
    if missing:
        return None, f"Classification missing required field(s): {', '.join(missing)}."

    if data["classification_type"] != EXPECTED_CLASSIFICATION_TYPE:
        return (
            None,
            f"Unsupported classification_type {data['classification_type']!r}; "
            f"expected {EXPECTED_CLASSIFICATION_TYPE!r}.",
        )

    status = data["status"]
    if status not in {"classified", "insufficient_data", "invalid_input"}:
        return None, f"Unknown classification status {status!r}."

    _, ts_err = _parse_utc(data["evaluated_at"])
    if ts_err is not None:
        return None, f"Classification evaluated_at invalid: {ts_err}"

    pm2_5, err_25 = _validate_pm_value("pm2_5", data["pm2_5"])
    pm10, err_10 = _validate_pm_value("pm10", data["pm10"])
    if err_25 or err_10:
        return None, " ".join(e for e in (err_25, err_10) if e)

    if status == "classified":
        category = data["category"]
        if not isinstance(category, str) or category not in CATEGORY_SEVERITY_MAP:
            return None, f"Unknown pollution category {category!r}."
        sev = CATEGORY_SEVERITY_MAP[category]
        rank = data["severity_rank"]
        if isinstance(rank, bool) or rank != sev.expected_category_rank:
            return (
                None,
                f"Inconsistent category severity_rank {rank!r} for category {category!r} "
                f"(expected {sev.expected_category_rank}).",
            )

    normalized = dict(data)
    normalized["pm2_5"] = pm2_5
    normalized["pm10"] = pm10
    return normalized, None


class PollutionAlertEngine:
    """In-memory, thread-safe alert engine enforcing the Phase 6 lifecycle."""

    def __init__(
        self,
        config: AlertConfig | None = None,
        clock: Callable[[], datetime] | None = None,
        id_factory: Callable[[], str] | None = None,
    ) -> None:
        self._config = config if config is not None else AlertConfig()
        self._clock = clock if clock is not None else _default_clock
        self._id_factory = id_factory if id_factory is not None else (lambda: str(uuid4()))
        self._lock = threading.RLock()

        self._active_alerts: dict[str, AlertRecord] = {}
        self._resolved_alerts: deque[AlertRecord] = deque(maxlen=self._config.max_history_entries)
        self._resolved_by_id: dict[str, AlertRecord] = {}
        self._last_resolved_at: dict[str, datetime] = {}
        self._last_trigger_event_at: dict[tuple[str, str], datetime] = {}
        self._suppression_stats: dict[tuple[str, str], int] = {}

    @property
    def config(self) -> AlertConfig:
        return self._config

    def _now_utc(self) -> tuple[datetime | None, str | None]:
        return _parse_utc(self._clock())

    def _record_resolved(self, alert: AlertRecord) -> None:
        if len(self._resolved_alerts) == self._resolved_alerts.maxlen:
            evicted = self._resolved_alerts[0]
            self._resolved_by_id.pop(evicted.alert_id, None)
        self._resolved_alerts.append(alert)
        self._resolved_by_id[alert.alert_id] = alert

    def process_classification(
        self,
        device_id: str,
        source_type: str,
        classification: ClassificationResult | Mapping[str, Any] | None,
        observed_at: datetime | str | None = None,
    ) -> AlertEvaluationResult:
        """Evaluate a Phase 5 classification result for a single device."""
        with self._lock:
            now_dt, now_err = self._now_utc()
            if now_err is not None or now_dt is None:
                fallback = _format_utc(datetime.now(timezone.utc))
                return AlertEvaluationResult(
                    action="skipped_invalid_input",
                    alert=None,
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message=f"Clock produced invalid UTC timestamp: {now_err}",
                    evaluated_at=fallback,
                )

            eval_dt = now_dt
            if observed_at is not None:
                parsed_obs, obs_err = _parse_utc(observed_at)
                if obs_err is not None or parsed_obs is None:
                    return AlertEvaluationResult(
                        action="skipped_invalid_input",
                        alert=None,
                        created=False,
                        suppressed=False,
                        cooldown_active=False,
                        message=f"Invalid observed_at timestamp: {obs_err}",
                        evaluated_at=_format_utc(now_dt),
                    )
                eval_dt = parsed_obs
            eval_ts = _format_utc(eval_dt)

            if not isinstance(device_id, str) or not device_id.strip():
                return AlertEvaluationResult(
                    action="skipped_invalid_input",
                    alert=None,
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message="device_id must be a non-empty string.",
                    evaluated_at=eval_ts,
                )

            if source_type not in ALLOWED_SOURCE_TYPES:
                return AlertEvaluationResult(
                    action="skipped_invalid_input",
                    alert=None,
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message=f"source_type must be one of {sorted(ALLOWED_SOURCE_TYPES)}.",
                    evaluated_at=eval_ts,
                )

            normalized, err = _extract_classification(classification)
            if err is not None or normalized is None:
                return AlertEvaluationResult(
                    action="skipped_invalid_input",
                    alert=None,
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message=err or "Invalid classification.",
                    evaluated_at=eval_ts,
                )

            cls_status = normalized["status"]
            if cls_status == "insufficient_data":
                return AlertEvaluationResult(
                    action="skipped_insufficient_data",
                    alert=self._active_alerts.get(device_id),
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message="Insufficient particulate data; no alert created and existing alert preserved.",
                    evaluated_at=eval_ts,
                )

            if cls_status == "invalid_input":
                return AlertEvaluationResult(
                    action="skipped_invalid_input",
                    alert=self._active_alerts.get(device_id),
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message="Classification status is 'invalid_input'; no alert created and existing alert preserved.",
                    evaluated_at=eval_ts,
                )

            category: str = normalized["category"]
            sev = CATEGORY_SEVERITY_MAP[category]
            pm2_5: float | None = normalized["pm2_5"]
            pm10: float | None = normalized["pm10"]
            pollutant_tuple: tuple[tuple[str, float | None], ...] = (
                ("pm2_5", pm2_5),
                ("pm10", pm10),
            )

            existing = self._active_alerts.get(device_id)

            # Case 1: Good classification -> no alert; resolve active/acknowledged alert if present
            if not sev.creates_alert:
                if existing is None:
                    return AlertEvaluationResult(
                        action="no_alert",
                        alert=None,
                        created=False,
                        suppressed=False,
                        cooldown_active=False,
                        message="Classification is 'Good'; no pollution alert required.",
                        evaluated_at=eval_ts,
                    )
                resolved = AlertRecord(
                    alert_id=existing.alert_id,
                    device_id=existing.device_id,
                    source_type=existing.source_type,
                    severity=existing.severity,
                    severity_rank=existing.severity_rank,
                    pollution_category=existing.pollution_category,
                    triggering_pollutant_values=existing.triggering_pollutant_values,
                    unit=existing.unit,
                    triggered_at=existing.triggered_at,
                    message=existing.message,
                    status="resolved",
                    acknowledged_at=existing.acknowledged_at,
                    resolved_at=eval_ts,
                    rule_id=existing.rule_id,
                    notification_status=existing.notification_status,
                    last_observed_at=eval_ts,
                    suppression_count=existing.suppression_count,
                )
                del self._active_alerts[device_id]
                self._last_resolved_at[device_id] = eval_dt
                self._record_resolved(resolved)
                return AlertEvaluationResult(
                    action="resolved",
                    alert=resolved,
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message="Active alert resolved after valid 'Good' classification.",
                    evaluated_at=eval_ts,
                )

            assert sev.rule_id is not None

            # Case 2: No open alert for this device -> create (subject to post-resolve cooldown)
            if existing is None:
                last_res = self._last_resolved_at.get(device_id)
                if (
                    last_res is not None
                    and self._config.retrigger_after_resolve_seconds > 0
                    and (eval_dt - last_res).total_seconds()
                    < self._config.retrigger_after_resolve_seconds
                ):
                    stat_key = (device_id, sev.rule_id)
                    self._suppression_stats[stat_key] = self._suppression_stats.get(stat_key, 0) + 1
                    return AlertEvaluationResult(
                        action="suppressed_post_resolve_cooldown",
                        alert=None,
                        created=False,
                        suppressed=True,
                        cooldown_active=True,
                        message="Post-resolution cooldown active; new alert suppressed.",
                        evaluated_at=eval_ts,
                    )

                new_alert = AlertRecord(
                    alert_id=self._id_factory(),
                    device_id=device_id,
                    source_type=source_type,
                    severity=sev.severity,
                    severity_rank=sev.severity_rank,
                    pollution_category=sev.pollution_category,
                    triggering_pollutant_values=pollutant_tuple,
                    unit=PARTICULATE_UNIT,
                    triggered_at=eval_ts,
                    message=_build_message(sev, pm2_5, pm10),
                    status="active",
                    acknowledged_at=None,
                    resolved_at=None,
                    rule_id=sev.rule_id,
                    notification_status=DEFAULT_NOTIFICATION_STATUS,
                    last_observed_at=eval_ts,
                    suppression_count=0,
                )
                self._active_alerts[device_id] = new_alert
                self._last_trigger_event_at[(device_id, sev.rule_id)] = eval_dt
                return AlertEvaluationResult(
                    action="created",
                    alert=new_alert,
                    created=True,
                    suppressed=False,
                    cooldown_active=False,
                    message=new_alert.message,
                    evaluated_at=eval_ts,
                )

            # Case 3: Existing open alert -> Escalation
            if sev.severity_rank > existing.severity_rank:
                stat_key = (device_id, sev.rule_id)
                last_evt = self._last_trigger_event_at.get(stat_key)
                in_cooldown = (
                    last_evt is not None
                    and self._config.default_cooldown_seconds > 0
                    and (eval_dt - last_evt).total_seconds() < self._config.default_cooldown_seconds
                )
                if in_cooldown and not self._config.allow_escalation_bypass_cooldown:
                    self._suppression_stats[stat_key] = self._suppression_stats.get(stat_key, 0) + 1
                    updated = AlertRecord(
                        alert_id=existing.alert_id,
                        device_id=existing.device_id,
                        source_type=source_type,
                        severity=existing.severity,
                        severity_rank=existing.severity_rank,
                        pollution_category=existing.pollution_category,
                        triggering_pollutant_values=pollutant_tuple,
                        unit=PARTICULATE_UNIT,
                        triggered_at=existing.triggered_at,
                        message=existing.message,
                        status=existing.status,
                        acknowledged_at=existing.acknowledged_at,
                        resolved_at=None,
                        rule_id=existing.rule_id,
                        notification_status=existing.notification_status,
                        last_observed_at=eval_ts,
                        suppression_count=existing.suppression_count + 1,
                    )
                    self._active_alerts[device_id] = updated
                    return AlertEvaluationResult(
                        action="suppressed",
                        alert=updated,
                        created=False,
                        suppressed=True,
                        cooldown_active=True,
                        message="Escalation suppressed because cooldown bypass is disabled.",
                        evaluated_at=eval_ts,
                    )

                escalated = AlertRecord(
                    alert_id=existing.alert_id,
                    device_id=existing.device_id,
                    source_type=source_type,
                    severity=sev.severity,
                    severity_rank=sev.severity_rank,
                    pollution_category=sev.pollution_category,
                    triggering_pollutant_values=pollutant_tuple,
                    unit=PARTICULATE_UNIT,
                    triggered_at=existing.triggered_at,
                    message=_build_message(sev, pm2_5, pm10),
                    status="active",
                    acknowledged_at=None,  # Escalation clears prior acknowledgement
                    resolved_at=None,
                    rule_id=sev.rule_id,
                    notification_status=DEFAULT_NOTIFICATION_STATUS,
                    last_observed_at=eval_ts,
                    suppression_count=existing.suppression_count,
                )
                self._active_alerts[device_id] = escalated
                self._last_trigger_event_at[stat_key] = eval_dt
                return AlertEvaluationResult(
                    action="escalated",
                    alert=escalated,
                    created=False,
                    suppressed=False,
                    cooldown_active=in_cooldown,
                    message=(
                        f"Alert escalated from '{existing.severity}' to '{sev.severity}'"
                        + (" (cooldown bypassed)." if in_cooldown else ".")
                    ),
                    evaluated_at=eval_ts,
                )

            # Case 4: Existing open alert -> De-escalation (still above Good)
            if sev.severity_rank < existing.severity_rank:
                deescalated = AlertRecord(
                    alert_id=existing.alert_id,
                    device_id=existing.device_id,
                    source_type=source_type,
                    severity=sev.severity,
                    severity_rank=sev.severity_rank,
                    pollution_category=sev.pollution_category,
                    triggering_pollutant_values=pollutant_tuple,
                    unit=PARTICULATE_UNIT,
                    triggered_at=existing.triggered_at,
                    message=_build_message(sev, pm2_5, pm10),
                    status=existing.status,
                    acknowledged_at=existing.acknowledged_at,
                    resolved_at=None,
                    rule_id=sev.rule_id,
                    notification_status=existing.notification_status,
                    last_observed_at=eval_ts,
                    suppression_count=existing.suppression_count,
                )
                self._active_alerts[device_id] = deescalated
                return AlertEvaluationResult(
                    action="updated_deescalated",
                    alert=deescalated,
                    created=False,
                    suppressed=False,
                    cooldown_active=False,
                    message=(
                        f"Alert de-escalated from '{existing.severity}' to '{sev.severity}' "
                        "(kept open until 'Good' recovery)."
                    ),
                    evaluated_at=eval_ts,
                )

            # Case 5: Repeated same severity -> suppress duplicate, update observed values & timestamp
            stat_key = (device_id, sev.rule_id)
            last_evt = self._last_trigger_event_at.get(stat_key)
            in_cooldown = (
                last_evt is not None
                and self._config.default_cooldown_seconds > 0
                and (eval_dt - last_evt).total_seconds() < self._config.default_cooldown_seconds
            )
            self._suppression_stats[stat_key] = self._suppression_stats.get(stat_key, 0) + 1
            updated = AlertRecord(
                alert_id=existing.alert_id,
                device_id=existing.device_id,
                source_type=source_type,
                severity=existing.severity,
                severity_rank=existing.severity_rank,
                pollution_category=existing.pollution_category,
                triggering_pollutant_values=pollutant_tuple,
                unit=PARTICULATE_UNIT,
                triggered_at=existing.triggered_at,
                message=existing.message,
                status=existing.status,
                acknowledged_at=existing.acknowledged_at,
                resolved_at=None,
                rule_id=existing.rule_id,
                notification_status=existing.notification_status,
                last_observed_at=eval_ts,
                suppression_count=existing.suppression_count + 1,
            )
            self._active_alerts[device_id] = updated
            return AlertEvaluationResult(
                action="suppressed",
                alert=updated,
                created=False,
                suppressed=True,
                cooldown_active=in_cooldown,
                message=(
                    "Duplicate active alert suppressed; latest pollutant readings updated."
                ),
                evaluated_at=eval_ts,
            )

    def acknowledge_alert(
        self,
        alert_id: str,
        acknowledged_at: datetime | str | None = None,
    ) -> AcknowledgementResult:
        """Acknowledge an existing active alert by ``alert_id``."""
        with self._lock:
            now_dt, now_err = self._now_utc()
            if now_err is not None or now_dt is None:
                fallback = _format_utc(datetime.now(timezone.utc))
                return AcknowledgementResult(
                    status="invalid_input",
                    alert=None,
                    message=f"Clock produced invalid UTC timestamp: {now_err}",
                    processed_at=fallback,
                )

            ack_dt = now_dt
            if acknowledged_at is not None:
                parsed_ack, ack_err = _parse_utc(acknowledged_at)
                if ack_err is not None or parsed_ack is None:
                    return AcknowledgementResult(
                        status="invalid_input",
                        alert=None,
                        message=f"Invalid acknowledged_at timestamp: {ack_err}",
                        processed_at=_format_utc(now_dt),
                    )
                ack_dt = parsed_ack
            ack_ts = _format_utc(ack_dt)

            if not isinstance(alert_id, str) or not alert_id.strip():
                return AcknowledgementResult(
                    status="invalid_input",
                    alert=None,
                    message="alert_id must be a non-empty string.",
                    processed_at=ack_ts,
                )

            for device_id, alert in self._active_alerts.items():
                if alert.alert_id == alert_id:
                    if alert.status == "acknowledged":
                        return AcknowledgementResult(
                            status="already_acknowledged",
                            alert=alert,
                            message="Alert is already acknowledged.",
                            processed_at=ack_ts,
                        )
                    acked = AlertRecord(
                        alert_id=alert.alert_id,
                        device_id=alert.device_id,
                        source_type=alert.source_type,
                        severity=alert.severity,
                        severity_rank=alert.severity_rank,
                        pollution_category=alert.pollution_category,
                        triggering_pollutant_values=alert.triggering_pollutant_values,
                        unit=alert.unit,
                        triggered_at=alert.triggered_at,
                        message=alert.message,
                        status="acknowledged",
                        acknowledged_at=ack_ts,
                        resolved_at=None,
                        rule_id=alert.rule_id,
                        notification_status=alert.notification_status,
                        last_observed_at=alert.last_observed_at,
                        suppression_count=alert.suppression_count,
                    )
                    self._active_alerts[device_id] = acked
                    return AcknowledgementResult(
                        status="acknowledged",
                        alert=acked,
                        message="Alert acknowledged successfully.",
                        processed_at=ack_ts,
                    )

            resolved = self._resolved_by_id.get(alert_id)
            if resolved is not None:
                return AcknowledgementResult(
                    status="already_resolved",
                    alert=resolved,
                    message="Resolved alert cannot be acknowledged as active.",
                    processed_at=ack_ts,
                )

            return AcknowledgementResult(
                status="not_found",
                alert=None,
                message=f"No alert found with alert_id '{alert_id}'.",
                processed_at=ack_ts,
            )

    def restore_state(
        self,
        open_alerts: list[AlertRecord],
        resolved_alerts: list[AlertRecord],
    ) -> None:
        """Rebuild working engine state from authoritative SQLite rows."""
        with self._lock:
            self._active_alerts.clear()
            self._resolved_alerts.clear()
            self._resolved_by_id.clear()
            self._last_resolved_at.clear()
            self._last_trigger_event_at.clear()
            self._suppression_stats.clear()

            for alert in open_alerts:
                self._active_alerts[alert.device_id] = alert
                parsed_ts, ts_err = _parse_utc(alert.last_observed_at or alert.triggered_at)
                if ts_err is None and parsed_ts is not None:
                    self._last_trigger_event_at[(alert.device_id, alert.rule_id)] = parsed_ts

            for alert in resolved_alerts:
                self._record_resolved(alert)
                if alert.resolved_at is not None:
                    parsed_res, res_err = _parse_utc(alert.resolved_at)
                    if res_err is None and parsed_res is not None:
                        self._last_resolved_at[alert.device_id] = parsed_res

    def get_active_alerts(self, device_id: str | None = None) -> list[AlertRecord]:
        """Return immutable snapshots of active/acknowledged alerts."""
        with self._lock:
            if device_id is not None:
                alert = self._active_alerts.get(device_id)
                return [alert] if alert is not None else []
            return list(self._active_alerts.values())

    def get_resolved_alerts(self, device_id: str | None = None) -> list[AlertRecord]:
        """Return immutable snapshots of resolved alerts (oldest to newest)."""
        with self._lock:
            if device_id is not None:
                return [a for a in self._resolved_alerts if a.device_id == device_id]
            return list(self._resolved_alerts)

    def get_suppression_stats(self) -> dict[tuple[str, str], int]:
        """Return a shallow copy of suppression counts keyed by ``(device_id, rule_id)``."""
        with self._lock:
            return dict(self._suppression_stats)
