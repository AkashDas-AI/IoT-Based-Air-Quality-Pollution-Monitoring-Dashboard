"""Bounded, thread-safe, in-memory telemetry snapshot store.

Stores only successfully accepted telemetry records alongside their ingestion
receipt timestamp (``received_at``), Phase 5 ``pollution_classification``, and
``official_aqi_readiness`` evaluation.

Note on durability:
    - Storage is **in-memory only** and cleared when the backend process restarts.
    - ``threading.RLock`` provides single-process thread safety only.
    - Durable SQLite persistence is deferred to Phase 8.

Project Author: Akash Das
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
import copy
from dataclasses import dataclass
import threading
from typing import Any

DEFAULT_MAX_TELEMETRY_RECORDS = 1000
STORAGE_MODE_IN_MEMORY = "in_memory_only"


def _validate_positive_int(name: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer (got {value!r}).")
    return value


@dataclass(frozen=True)
class StoredTelemetryRecord:
    """Immutable snapshot of a single accepted telemetry ingestion record."""

    data: dict[str, Any]
    received_at: str
    pollution_classification: dict[str, Any]
    official_aqi_readiness: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Return a deep-copied dict so callers cannot mutate internal state."""
        return {
            "data": copy.deepcopy(self.data),
            "received_at": self.received_at,
            "pollution_classification": copy.deepcopy(self.pollution_classification),
            "official_aqi_readiness": copy.deepcopy(self.official_aqi_readiness),
        }


class InMemoryTelemetryStore:
    """Bounded FIFO in-memory store for accepted telemetry snapshots."""

    def __init__(self, max_records: int = DEFAULT_MAX_TELEMETRY_RECORDS) -> None:
        self._max_records = _validate_positive_int("max_records", max_records)
        self._lock = threading.RLock()
        self._records: deque[StoredTelemetryRecord] = deque(maxlen=self._max_records)

    @property
    def max_records(self) -> int:
        return self._max_records

    def add(
        self,
        *,
        data: Mapping[str, Any],
        received_at: str,
        pollution_classification: Mapping[str, Any],
        official_aqi_readiness: Mapping[str, Any],
    ) -> StoredTelemetryRecord:
        """Store a defensive deep copy of an accepted telemetry snapshot."""
        snapshot = StoredTelemetryRecord(
            data=copy.deepcopy(dict(data)),
            received_at=received_at,
            pollution_classification=copy.deepcopy(dict(pollution_classification)),
            official_aqi_readiness=copy.deepcopy(dict(official_aqi_readiness)),
        )
        with self._lock:
            self._records.append(snapshot)
        return StoredTelemetryRecord(**snapshot.to_dict())

    def get_latest(self, device_id: str | None = None) -> StoredTelemetryRecord | None:
        """Return the most recently accepted record (optionally filtered by device)."""
        with self._lock:
            for record in reversed(self._records):
                if device_id is None or record.data.get("device_id") == device_id:
                    return StoredTelemetryRecord(**record.to_dict())
            return None

    def get_recent(
        self,
        limit: int = 50,
        device_id: str | None = None,
    ) -> list[StoredTelemetryRecord]:
        """Return up to ``limit`` newest records ordered oldest to newest."""
        validated_limit = _validate_positive_int("limit", limit)
        with self._lock:
            if device_id is None:
                selected = list(self._records)[-validated_limit:]
            else:
                matching = [
                    r for r in self._records if r.data.get("device_id") == device_id
                ]
                selected = matching[-validated_limit:]
            return [StoredTelemetryRecord(**r.to_dict()) for r in selected]
