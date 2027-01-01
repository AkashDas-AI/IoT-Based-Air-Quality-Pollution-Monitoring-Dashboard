"""Unit tests for Phase 4 - Task 3 sensor sampling and data scheduling.

Uses mocked monotonic time and wait callbacks to stay fast and deterministic.
Project Author: Akash Das
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import re
import threading
import time
from typing import Any

import pytest

from simulator import SimulatorConfig, TelemetryAssembler
from simulator.cli import main as cli_main
from simulator.scheduler import (
    MIN_DHT22_INTERVAL_SECONDS,
    SamplingScheduler,
    SchedulerConfig,
)
from simulator.validation import ValidationErrorDetail, ValidationResult

UTC_ISO_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def _make_assembler(scenario: str = "normal", seed: int = 42) -> TelemetryAssembler:
    return TelemetryAssembler(SimulatorConfig(scenario=scenario, seed=seed))


def test_valid_and_invalid_interval_configuration() -> None:
    cfg = SchedulerConfig(interval_seconds=2.0)
    assert cfg.interval_seconds == 2.0

    for bad in (0.0, -1.0, float("nan"), float("inf"), True):
        with pytest.raises(ValueError):
            SchedulerConfig(interval_seconds=bad)  # type: ignore[arg-type]


def test_dht22_minimum_interval_policy() -> None:
    with pytest.raises(ValueError, match="DHT22 minimum"):
        SchedulerConfig(interval_seconds=1.0)

    # Explicit opt-out permitted only for software-only fast testing
    fast = SchedulerConfig(interval_seconds=0.5, enforce_dht22_min_interval=False)
    assert fast.interval_seconds == 0.5


def test_sample_count_interval_and_utc_timestamps() -> None:
    emitted: list[dict[str, Any]] = []
    waits: list[float] = []
    clock = [0.0]

    def fake_monotonic() -> float:
        return clock[0]

    def fake_wait(_ev: threading.Event, delay: float) -> bool:
        waits.append(round(delay, 2))
        clock[0] += delay
        return False

    scheduler = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=MIN_DHT22_INTERVAL_SECONDS),
        on_record=emitted.append,
        monotonic_fn=fake_monotonic,
        now_fn=lambda: datetime(2027, 1, 1, 8, 0, 0, tzinfo=timezone.utc),
        wait_fn=fake_wait,
    )
    stats = scheduler.run_sync(max_samples=3)

    assert len(emitted) == 3
    assert stats.records_emitted == 3
    assert waits == [2.0, 2.0]
    assert all(UTC_ISO_PATTERN.match(r["timestamp"]) for r in emitted)


def test_validation_rejection_before_emission() -> None:
    emitted: list[dict[str, Any]] = []
    errors: list[tuple[str, Any]] = []

    def always_invalid(_rec: Any) -> ValidationResult:
        err = ValidationErrorDetail("pm2_5", "OUT_OF_RANGE", "range", "bad value")
        return ValidationResult(is_valid=False, data=None, errors=(err,))

    scheduler = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=2.0),
        on_record=emitted.append,
        on_error=lambda k, d: errors.append((k, d)),
        validator=always_invalid,
        wait_fn=lambda _ev, _d: False,
    )
    stats = scheduler.run_sync(max_samples=2)

    assert emitted == []
    assert stats.validation_failures == 2
    assert all(kind == "validation_failed" for kind, _ in errors)


def test_generation_and_validation_exceptions_handled() -> None:
    errors: list[str] = []

    class BrokenAssembler(TelemetryAssembler):
        def next_record(self, timestamp: datetime | None = None) -> Any:
            raise RuntimeError("sensor read boom")

    s_gen = SamplingScheduler(
        assembler=BrokenAssembler(SimulatorConfig()),
        config=SchedulerConfig(interval_seconds=2.0),
        on_error=lambda k, _d: errors.append(k),
        wait_fn=lambda _ev, _d: False,
    )
    stats_gen = s_gen.run_sync(max_samples=2)
    assert stats_gen.generation_errors == 2
    assert stats_gen.records_emitted == 0

    def exploding_validator(_rec: Any) -> ValidationResult:
        raise RuntimeError("validator boom")

    s_val = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=2.0),
        on_error=lambda k, _d: errors.append(k),
        validator=exploding_validator,
        wait_fn=lambda _ev, _d: False,
    )
    stats_val = s_val.run_sync(max_samples=2)
    assert stats_val.validation_errors == 2
    assert stats_val.records_emitted == 0
    assert errors == [
        "generation_error",
        "generation_error",
        "validation_exception",
        "validation_exception",
    ]


def test_missed_cycle_overrun_detection() -> None:
    clock = [0.0]

    def fake_monotonic() -> float:
        return clock[0]

    def slow_record(rec: dict[str, Any]) -> None:
        # Simulate slow cycle consuming 5.2s on a 2.0s interval
        clock[0] += 5.2

    scheduler = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=2.0),
        on_record=slow_record,
        monotonic_fn=fake_monotonic,
        wait_fn=lambda _ev, _d: False,
    )
    stats = scheduler.run_sync(max_samples=2)
    assert stats.records_emitted == 2
    assert stats.missed_cycles >= 2


def test_start_stop_repeated_start_and_graceful_shutdown() -> None:
    emitted: list[dict[str, Any]] = []
    scheduler = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=0.05, enforce_dht22_min_interval=False),
        on_record=emitted.append,
    )

    # Stop before start is a safe no-op returning False
    assert scheduler.stop() is False

    scheduler.start()
    assert scheduler.is_running is True

    # Repeated start while running raises RuntimeError
    with pytest.raises(RuntimeError, match="already running"):
        scheduler.start()

    time.sleep(0.08)
    stopped = scheduler.stop(timeout=2.0)
    assert stopped is True
    assert scheduler.is_running is False
    assert len(emitted) >= 1


def test_deterministic_seeded_scheduled_output() -> None:
    fixed_ts = datetime(2027, 1, 1, 8, 0, 0, tzinfo=timezone.utc)
    out_a: list[dict[str, Any]] = []
    out_b: list[dict[str, Any]] = []

    for target in (out_a, out_b):
        sched = SamplingScheduler(
            assembler=_make_assembler(scenario="smoke_event", seed=77),
            config=SchedulerConfig(interval_seconds=2.0),
            on_record=target.append,
            now_fn=lambda: fixed_ts,
            wait_fn=lambda _ev, _d: False,
        )
        sched.run_sync(max_samples=4)

    assert out_a == out_b


def test_cli_scheduled_mode_and_fast_interval_flag(capsys: pytest.CaptureFixture[str]) -> None:
    rc_bad = cli_main(["--interval", "0.5", "--count", "1"])
    assert rc_bad == 2
    assert "DHT22 minimum" in capsys.readouterr().err

    rc_ok = cli_main(["--interval", "0.01", "--allow-fast-interval", "--count", "2", "--seed", "5"])
    lines = capsys.readouterr().out.strip().splitlines()
    assert rc_ok == 0
    assert len(lines) == 2
    parsed = json.loads(lines[0])
    assert parsed["source_type"] == "simulated"


def test_emission_callback_error_isolated_and_prompt_shutdown() -> None:
    errors: list[str] = []

    def failing_emitter(_rec: dict[str, Any]) -> None:
        raise RuntimeError("emit boom")

    scheduler = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=2.0),
        on_record=failing_emitter,
        on_error=lambda k, _d: errors.append(k),
        wait_fn=lambda _ev, _d: False,
    )
    stats = scheduler.run_sync(max_samples=2)
    assert stats.emission_errors == 2
    assert stats.records_emitted == 0
    assert errors == ["emission_error", "emission_error"]

    # Prompt wake-up during long wait period + clean restart
    long_sched = SamplingScheduler(
        assembler=_make_assembler(),
        config=SchedulerConfig(interval_seconds=30.0),
    )
    long_sched.start()
    time.sleep(0.05)
    t0 = time.monotonic()
    assert long_sched.stop(timeout=2.0) is True
    assert (time.monotonic() - t0) < 1.0
    assert long_sched.is_running is False
    # Can cleanly start and stop again
    long_sched.start()
    time.sleep(0.05)
    assert long_sched.stop(timeout=2.0) is True
