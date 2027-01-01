"""Immutable alert payload schemas for the standalone pollution alert engine.

These schemas are independent of FastAPI response models (API integration is a
separate later task). External notifications are NOT dispatched; every alert
sets ``notification_status = "not_sent"``.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..core.alert_config import DEFAULT_NOTIFICATION_STATUS


@dataclass(frozen=True)
class AlertRecord:
    """Immutable pollution alert record with UTC ISO 8601 ('Z') timestamps."""

    alert_id: str
    device_id: str
    source_type: str
    severity: str
    severity_rank: int
    pollution_category: str
    triggering_pollutant_values: tuple[tuple[str, float | None], ...]
    unit: str
    triggered_at: str
    message: str
    status: str  # "triggered" | "active" | "acknowledged" | "resolved"
    acknowledged_at: str | None
    resolved_at: str | None
    rule_id: str
    notification_status: str = DEFAULT_NOTIFICATION_STATUS
    last_observed_at: str | None = None
    suppression_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a plain JSON-compatible dict (isolated from internal state)."""
        return {
            "alert_id": self.alert_id,
            "device_id": self.device_id,
            "source_type": self.source_type,
            "severity": self.severity,
            "severity_rank": self.severity_rank,
            "pollution_category": self.pollution_category,
            "triggering_pollutant_values": {
                k: v for k, v in self.triggering_pollutant_values
            },
            "unit": self.unit,
            "triggered_at": self.triggered_at,
            "message": self.message,
            "status": self.status,
            "acknowledged_at": self.acknowledged_at,
            "resolved_at": self.resolved_at,
            "rule_id": self.rule_id,
            "notification_status": self.notification_status,
            "last_observed_at": self.last_observed_at or self.triggered_at,
            "suppression_count": self.suppression_count,
        }


@dataclass(frozen=True)
class AlertEvaluationResult:
    """Result returned by ``PollutionAlertEngine.process_classification``."""

    action: str  # "created" | "suppressed" | "updated_deescalated" | "escalated" | "resolved" | "no_alert" | "suppressed_post_resolve_cooldown" | "skipped_insufficient_data" | "skipped_invalid_input"
    alert: AlertRecord | None
    created: bool
    suppressed: bool
    cooldown_active: bool
    message: str
    evaluated_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "action": self.action,
            "alert": self.alert.to_dict() if self.alert is not None else None,
            "created": self.created,
            "suppressed": self.suppressed,
            "cooldown_active": self.cooldown_active,
            "message": self.message,
            "evaluated_at": self.evaluated_at,
        }


@dataclass(frozen=True)
class AcknowledgementResult:
    """Result returned by ``PollutionAlertEngine.acknowledge_alert``."""

    status: str  # "acknowledged" | "already_acknowledged" | "not_found" | "already_resolved" | "invalid_input"
    alert: AlertRecord | None
    message: str
    processed_at: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "alert": self.alert.to_dict() if self.alert is not None else None,
            "message": self.message,
            "processed_at": self.processed_at,
        }
