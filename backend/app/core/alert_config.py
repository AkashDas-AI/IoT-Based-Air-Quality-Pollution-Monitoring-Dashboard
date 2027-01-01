"""Centralized, immutable configuration for the pollution alert engine.

Project-defined educational alert rules and severity mappings are kept strictly
distinct from official CPCB National AQI emergency classifications.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
import math


@dataclass(frozen=True)
class SeverityDefinition:
    """Mapping entry from a Phase 5 pollution category to alert severity."""

    pollution_category: str
    severity: str
    severity_rank: int
    rule_id: str | None
    expected_category_rank: int
    creates_alert: bool


CATEGORY_SEVERITY_MAP: dict[str, SeverityDefinition] = {
    "Good": SeverityDefinition(
        pollution_category="Good",
        severity="normal",
        severity_rank=0,
        rule_id=None,
        expected_category_rank=1,
        creates_alert=False,
    ),
    "Moderate": SeverityDefinition(
        pollution_category="Moderate",
        severity="low",
        severity_rank=1,
        rule_id="POLL_PM_LOW",
        expected_category_rank=2,
        creates_alert=True,
    ),
    "Poor": SeverityDefinition(
        pollution_category="Poor",
        severity="medium",
        severity_rank=2,
        rule_id="POLL_PM_MEDIUM",
        expected_category_rank=3,
        creates_alert=True,
    ),
    "Very Poor": SeverityDefinition(
        pollution_category="Very Poor",
        severity="high",
        severity_rank=3,
        rule_id="POLL_PM_HIGH",
        expected_category_rank=4,
        creates_alert=True,
    ),
    "Hazardous": SeverityDefinition(
        pollution_category="Hazardous",
        severity="critical",
        severity_rank=4,
        rule_id="POLL_PM_CRITICAL",
        expected_category_rank=5,
        creates_alert=True,
    ),
}

ALLOWED_SOURCE_TYPES: frozenset[str] = frozenset({"simulated", "esp32"})
EXPECTED_CLASSIFICATION_TYPE = "project_defined_educational"
DEFAULT_NOTIFICATION_STATUS = "not_sent"
PARTICULATE_UNIT = "µg/m³"


def _validate_non_negative_number(name: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a non-negative finite number.")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a non-negative finite number (got {value!r}).")
    return float(value)


@dataclass(frozen=True)
class AlertConfig:
    """Immutable runtime configuration for ``PollutionAlertEngine``."""

    default_cooldown_seconds: float = 300.0
    retrigger_after_resolve_seconds: float = 0.0
    allow_escalation_bypass_cooldown: bool = True
    max_history_entries: int = 1000

    def __post_init__(self) -> None:
        cooldown = _validate_non_negative_number(
            "default_cooldown_seconds", self.default_cooldown_seconds
        )
        retrigger = _validate_non_negative_number(
            "retrigger_after_resolve_seconds", self.retrigger_after_resolve_seconds
        )
        if not isinstance(self.allow_escalation_bypass_cooldown, bool):
            raise ValueError("allow_escalation_bypass_cooldown must be a boolean.")
        if isinstance(self.max_history_entries, bool) or not isinstance(
            self.max_history_entries, int
        ):
            raise ValueError("max_history_entries must be a positive integer.")
        if self.max_history_entries <= 0:
            raise ValueError("max_history_entries must be greater than zero.")

        object.__setattr__(self, "default_cooldown_seconds", cooldown)
        object.__setattr__(self, "retrigger_after_resolve_seconds", retrigger)
