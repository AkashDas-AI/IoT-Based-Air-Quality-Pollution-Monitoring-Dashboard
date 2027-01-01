# Sensor Sampling and Scheduling

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 4 – Task 3 (Sensor Sampling & Data Scheduling)
- **Status:** IMPLEMENTED – TESTED (Standalone Scheduler & CLI; No Backend/DB Coupling Yet)
- **Last Updated:** 2027-01-01

---

## 1. Scheduler Architecture

Module: [../simulator/scheduler.py](../../../simulator/scheduler.py)

Coordinates repeated virtual sensor acquisition via `TelemetryAssembler` and validates every record through `simulator.validation.validate_record` before invoking `on_record`. Completely independent of HTTP, FastAPI, SQLite, and Streamlit.

- **Key Components:** `SchedulerConfig`, `SchedulerStats`, `SamplingScheduler`.
- **Thread-Safe Lifecycle:** `run_sync(max_samples=...)` for foreground/CLI execution; `start(max_samples=...)` and `stop(timeout=...)` for daemon background thread execution.
- **No Busy-Waiting:** Uses `threading.Event.wait(timeout)` for instant wakeup on shutdown.

---

## 2. Sampling Policy & Monotonic Timing

- **Policy:** **Monotonic interval scheduling with overrun resynchronization and no catch-up bursts** *(not strict fixed-rate scheduling)*.
- **Normal Timing:** Tracks elapsed ticks with **`time.monotonic()`** (immune to wall-clock adjustments) and advances `next_tick += interval_seconds` after each cycle.
- **Overrun Resynchronization:** If a cycle finishes past `next_tick`, `stats.missed_cycles` is incremented and `next_tick` is reset relative to the current monotonic time (`now + interval_seconds`). This prevents overlapping cycles and burst catch-up storms after delays.
- **Actual UTC Timestamps:** Emitted record timestamps always come from `datetime.now(timezone.utc)` formatted in ISO 8601 UTC (`Z`). Delayed cycles never fabricate historical timestamps.
- **Default Interval:** `5.0 s` (`DEFAULT_SAMPLING_INTERVAL_SECONDS`).
- **DHT22 Minimum Interval Policy:** `enforce_dht22_min_interval=True` by default — rejects any `interval_seconds < 2.0 s` with `ValueError`. An explicit opt-out (`enforce_dht22_min_interval=False` / `--allow-fast-interval`) exists solely for software-only fast testing.

---

## 3. Physical Sensor Timing Distinction

The software scheduler emits synchronized virtual snapshots at one configurable interval. On future physical ESP32 hardware:
- **DHT22** enforces **≥ 2 s** minimum interval and `1 s` boot delay.
- **PMS5003** streams internally ~1 s (verify frame checksums and airflow stabilization).
- **MQ-135 / MQ-2** require `≥ 48 h` initial burn-in (new/long-stored units) and stabilization after power interruptions.

---

## 4. Validation & Error Handling

- Every generated record passes through `validate_record()` before emission.
- **Error Categories & Counters (Loop Continues):**
  - `generation_error` (`stats.generation_errors`) — exception raised while generating a record.
  - `validation_exception` (`stats.validation_errors`) — unexpected exception raised inside the validator.
  - `validation_failed` (`stats.validation_failures`) — record rejected by validation; never emitted to `on_record`.
  - `emission_error` (`stats.emission_errors`) — exception raised inside `on_record`; record is **not** counted in `records_emitted`.
- **Errors That Terminate Execution:** Unhandled exceptions raised inside `on_error` itself are **not** silently swallowed and propagate out to stop the scheduler; invalid `SchedulerConfig` / `max_samples` values fail immediately with `ValueError`; calling `start()` while running raises `RuntimeError`. Calling `stop()` before `start()` safely returns `False`.

---

## 5. CLI Usage

Module: [../simulator/cli.py](../../../simulator/cli.py) (preserves all Task 1 batch flags unchanged):

```powershell
# Task 1 compatible instant batch mode (unchanged)
.\.venv\Scripts\python.exe -m simulator.cli --scenario normal --count 3 --seed 42

# Scheduled mode: 3 samples at 2.0s interval (respects DHT22 minimum)
.\.venv\Scripts\python.exe -m simulator.cli --scenario smoke_event --interval 2 --count 3 --seed 7

# Continuous scheduled mode (stops cleanly on Ctrl+C)
.\.venv\Scripts\python.exe -m simulator.cli --scenario normal --interval 5 --continuous

# Fast software-only test (explicitly overrides DHT22 2.0s check)
.\.venv\Scripts\python.exe -m simulator.cli --interval 0.1 --allow-fast-interval --count 2 --seed 5
```

---

## 6. Automated Testing & Actual Results

Test suite: [../tests/unit/test_sensor_scheduler.py](../../../tests/unit/test_sensor_scheduler.py)

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit -v
```

- **Actual Result:** **`35 passed in 0.21s`** (`9` new scheduler/CLI tests + `19` Task 2 validation tests + `7` Task 1 acquisition tests).
- Verified: valid/invalid intervals, DHT22 2 s policy & opt-out, sample counts, monotonic intervals, UTC timestamps, validation rejection before emission, generation/validation exception isolation, missed-cycle overrun detection, start/stop/double-start/graceful shutdown, deterministic seeding, and CLI scheduled flags.

---

## 7. Limitations

- Standalone scheduler emitting JSON Lines to stdout or callbacks — HTTPX transport, FastAPI ingestion, SQLite persistence, Streamlit dashboard, and ESP32 firmware belong to subsequent tasks/phases.
- No physical sensor timing or hardware verification performed.
