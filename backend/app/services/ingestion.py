"""Telemetry ingestion service reusing simulator.validation directly.

No SQLite persistence is performed in Phase 4 - Task 4. Accepted records are
validated and acknowledged strictly for the in-memory processing path.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from simulator.validation import ValidationResult, validate_record


def current_utc_timestamp() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def process_telemetry_payload(payload: Mapping[str, Any]) -> tuple[ValidationResult, str]:
    """Validate an incoming telemetry payload using the shared validator."""
    received_at = current_utc_timestamp()
    result = validate_record(payload)
    return result, received_at
