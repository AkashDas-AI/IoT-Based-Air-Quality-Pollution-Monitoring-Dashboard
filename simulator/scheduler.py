"""Monotonic sampling scheduler for virtual sensor data acquisition.

Coordinates repeated telemetry generation through ``TelemetryAssembler`` and
validates every record via ``simulator.validation.validate_record`` before
emitting it. Independent of HTTP, FastAPI, SQLite, and Streamlit.

Scheduling policy:
    **Monotonic interval scheduling with overrun resynchronization and no
    catch-up bursts.** Uses ``time.monotonic()`` for elapsed timing. Under
    normal execution, ``next_tick`` advances by ``interval_seconds``. If a
    cycle finishes past its next scheduled tick (overrun), missed cycles are
    counted and ``next_tick`` is resynchronized to ``now + interval_seconds``
    (preventing overlapping jobs and catch-up bursts). Telemetry timestamps
    always reflect actual UTC capture time via ``datetime.now(timezone.utc)``
    — never fabricated past times.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
import math
import threading
import time
from typing import Any

from .assembler import TelemetryAssembler
from .validation import ValidationResult, validate_record

MIN_DHT22_INTERVAL_SECONDS = 2.0
DEFAULT_SAMPLING_INTERVAL_SECONDS = 5.0


@dataclass(frozen=True)
class SchedulerConfig:
    """Configuration controlling scheduled virtual sensor acquisition."""

    interval_seconds: float = DEFAULT_SAMPLING_INTERVAL_SECONDS
    enforce_dht22_min_interval: bool = True

    def __post_init__(self) -> None:
        if isinstance(self.interval_seconds, bool) or not isinstance(
            self.interval_seconds, (int, float)
        ):
            raise ValueError("interval_seconds must be a finite positive number.")
        if not math.isfinite(self.interval_seconds) or self.interval_seconds <= 0.0:
            raise ValueError("interval_seconds must be a finite number greater than 0.")
        if (
            self.enforce_dht22_min_interval
            and self.interval_seconds < MIN_DHT22_INTERVAL_SECONDS
        ):
            raise ValueError(
                f"interval_seconds ({self.interval_seconds}s) violates DHT22 minimum "
                f"sampling interval ({MIN_DHT22_INTERVAL_SECONDS}s). Set "
                "enforce_dht22_min_interval=False only for software-only fast testing."
            )


@dataclass
class SchedulerStats:
    """Mutable runtime counters tracking scheduler execution health."""

    cycles_attempted: int = 0
    records_emitted: int = 0
    validation_failures: int = 0
    generation_errors: int = 0
    validation_errors: int = 0
    emission_errors: int = 0
    missed_cycles: int = 0


RecordCallback = Callable[[dict[str, Any]], None]
ErrorCallback = Callable[[str, Any], None]
ValidatorFn = Callable[[Any], ValidationResult]


class SamplingScheduler:
    """Thread-safe monotonic interval scheduler with overrun resynchronization."""

    def __init__(
        self,
        assembler: TelemetryAssembler,
        config: SchedulerConfig | None = None,
        on_record: RecordCallback | None = None,
        on_error: ErrorCallback | None = None,
        validator: ValidatorFn = validate_record,
        monotonic_fn: Callable[[], float] = time.monotonic,
        now_fn: Callable[[], datetime] | None = None,
        wait_fn: Callable[[threading.Event, float], bool] | None = None,
    ) -> None:
        self.assembler = assembler
        self.config = config or SchedulerConfig()
        self._on_record = on_record
        self._on_error = on_error
        self._validator = validator
        self._monotonic = monotonic_fn
        self._now = now_fn or (lambda: datetime.now(timezone.utc))
        self._wait = wait_fn or (lambda ev, timeout: ev.wait(timeout))

        self._stop_event = threading.Event()
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self.stats = SchedulerStats()

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive()

    def _report_error(self, kind: str, detail: Any) -> None:
        if self._on_error is not None:
            self._on_error(kind, detail)

    def _execute_cycle(self) -> None:
        self.stats.cycles_attempted += 1
        try:
            record = self.assembler.next_record(timestamp=self._now())
        except Exception as exc:
            self.stats.generation_errors += 1
            self._report_error("generation_error", exc)
            return

        try:
            result = self._validator(record)
        except Exception as exc:
            self.stats.validation_errors += 1
            self._report_error("validation_exception", exc)
            return

        if not result.is_valid or result.data is None:
            self.stats.validation_failures += 1
            self._report_error("validation_failed", result)
            return

        if self._on_record is not None:
            try:
                self._on_record(result.data)
            except Exception as exc:
                self.stats.emission_errors += 1
                self._report_error("emission_error", exc)
                return

        self.stats.records_emitted += 1

    def run_sync(self, max_samples: int | None = None) -> SchedulerStats:
        """Run the scheduling loop in the calling thread until stopped or max_samples reached."""
        if max_samples is not None and (isinstance(max_samples, bool) or max_samples < 0):
            raise ValueError("max_samples must be a non-negative integer or None.")

        self._stop_event.clear()
        interval = self.config.interval_seconds
        next_tick = self._monotonic()

        while not self._stop_event.is_set():
            if max_samples is not None and self.stats.cycles_attempted >= max_samples:
                break

            self._execute_cycle()

            if max_samples is not None and self.stats.cycles_attempted >= max_samples:
                break

            next_tick += interval
            now = self._monotonic()
            delay = next_tick - now
            if delay <= 0.0:
                # Overrun detected: record missed cycles and reset next tick (no burst catch-up).
                overdue = -delay
                self.stats.missed_cycles += int(overdue // interval) + 1
                next_tick = now + interval
                delay = interval

            if self._wait(self._stop_event, delay):
                break

        return self.stats

    def start(self, max_samples: int | None = None) -> None:
        """Start scheduled acquisition on a background daemon thread."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("SamplingScheduler is already running.")
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self.run_sync,
                kwargs={"max_samples": max_samples},
                name="virtual-sensor-scheduler",
                daemon=True,
            )
            self._thread.start()

    def stop(self, timeout: float = 2.0) -> bool:
        """Signal graceful shutdown and wait for the background thread to exit.

        Returns False if the scheduler was not running.
        """
        with self._lock:
            thread = self._thread
            if thread is None or not thread.is_alive():
                self._stop_event.set()
                return False
            self._stop_event.set()

        thread.join(timeout=timeout)
        return not thread.is_alive()
