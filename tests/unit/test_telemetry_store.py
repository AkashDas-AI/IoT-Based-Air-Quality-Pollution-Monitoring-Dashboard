"""Unit tests for the bounded, thread-safe in-memory telemetry store (Phase 7 - Task 2).

Project Author: Akash Das
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError
from typing import Any

import pytest

from backend.app.services.telemetry_store import InMemoryTelemetryStore


def _sample(
    device_id: str = "dev-1",
    pm2_5: float | None = 15.0,
    received_at: str = "2027-01-01T08:00:00Z",
) -> dict[str, Any]:
    return {
        "data": {
            "device_id": device_id,
            "source_type": "simulated",
            "timestamp": "2027-01-01T08:00:00Z",
            "pm1_0": 10.0 if pm2_5 is not None else None,
            "pm2_5": pm2_5,
            "pm10": 25.0 if pm2_5 is not None else None,
            "mq135_signal": 100.0,
            "mq2_signal": 80.0,
            "temperature": 24.0,
            "humidity": 55.0,
        },
        "received_at": received_at,
        "pollution_classification": {"status": "classified", "category": "Good"},
        "official_aqi_readiness": {"official_aqi_available": False},
    }


def test_store_initializes_empty_and_validates_capacity() -> None:
    store = InMemoryTelemetryStore(max_records=10)
    assert store.max_records == 10
    assert store.get_latest() is None
    assert store.get_recent() == []

    for bad in (0, -5, True, False, 1.5, "10"):
        with pytest.raises(ValueError):
            InMemoryTelemetryStore(max_records=bad)  # type: ignore[arg-type]


def test_add_latest_recent_and_device_filtering() -> None:
    store = InMemoryTelemetryStore(max_records=10)
    store.add(**_sample("dev-a", 12.0, "2027-01-01T08:00:01Z"))
    store.add(**_sample("dev-b", 40.0, "2027-01-01T08:00:02Z"))
    store.add(**_sample("dev-a", 22.0, "2027-01-01T08:00:03Z"))

    latest_all = store.get_latest()
    assert latest_all is not None
    assert latest_all.data["device_id"] == "dev-a"
    assert latest_all.data["pm2_5"] == 22.0

    latest_b = store.get_latest(device_id="dev-b")
    assert latest_b is not None
    assert latest_b.data["pm2_5"] == 40.0
    assert store.get_latest(device_id="unknown") is None

    recent_all = store.get_recent(limit=2)
    assert [r.received_at for r in recent_all] == [
        "2027-01-01T08:00:02Z",
        "2027-01-01T08:00:03Z",
    ]

    recent_a = store.get_recent(limit=10, device_id="dev-a")
    assert [r.data["pm2_5"] for r in recent_a] == [12.0, 22.0]


def test_capacity_evicts_oldest_and_preserves_none_values() -> None:
    store = InMemoryTelemetryStore(max_records=3)
    for idx in range(5):
        pm = None if idx == 4 else float(idx * 10)
        store.add(**_sample("dev-1", pm, f"2027-01-01T08:00:0{idx}Z"))

    recent = store.get_recent(limit=10)
    assert len(recent) == 3
    assert [r.received_at for r in recent] == [
        "2027-01-01T08:00:02Z",
        "2027-01-01T08:00:03Z",
        "2027-01-01T08:00:04Z",
    ]
    assert recent[-1].data["pm2_5"] is None
    assert recent[-1].data["pm10"] is None


def test_input_and_output_mutation_cannot_corrupt_store() -> None:
    store = InMemoryTelemetryStore(max_records=5)
    payload = _sample("dev-1", 18.5)
    returned = store.add(**payload)

    # Mutate original input after insertion
    payload["data"]["pm2_5"] = 999.0
    payload["pollution_classification"]["category"] = "Corrupted"

    # Mutate returned snapshot dict
    returned.data["pm2_5"] = 888.0
    d = returned.to_dict()
    d["data"]["pm2_5"] = 777.0

    latest = store.get_latest()
    assert latest is not None
    assert latest.data["pm2_5"] == 18.5
    assert latest.pollution_classification["category"] == "Good"

    with pytest.raises(FrozenInstanceError):
        latest.received_at = "mutated"  # type: ignore[misc]


def test_concurrent_insertion_and_retrieval_are_thread_safe() -> None:
    store = InMemoryTelemetryStore(max_records=100)

    def writer(i: int) -> None:
        store.add(**_sample(f"dev-{i % 4}", float(i), f"2027-01-01T08:00:{i % 60:02d}Z"))

    def reader(_: int) -> int:
        return len(store.get_recent(limit=50))

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures_w = [pool.submit(writer, i) for i in range(60)]
        futures_r = [pool.submit(reader, i) for i in range(20)]
        for f in futures_w:
            f.result()
        counts = [f.result() for f in futures_r]

    assert all(0 <= c <= 50 for c in counts)
    assert len(store.get_recent(limit=100)) == 60
