# Virtual Sensor Simulator and Unified Telemetry Contract

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Implemented and Tested** (Phases 4–9 Completed and Approved)
- **Source of Truth:** `simulator/`, `backend/app/api/routes.py`, `tests/unit/test_{virtual_sensor_acquisition,sensor_validation,sensor_scheduler}.py`
- **Last Updated:** 2027-01-01

---

## 1. Purpose

This document is the authoritative reference for the **Python Virtual Sensor Simulator**, **telemetry validation rules**, **monotonic sampling scheduler**, **HTTPX transport**, and the **unified flat 10-field JSON telemetry contract** shared with future `ESP32-DevKitC V4` hardware.

---

## 2. Simulator Module Structure

```text
simulator/
├── __init__.py            # Package exports
├── config.py              # SimulatorConfig dataclass & input validation
├── sensors.py             # PMS5003Simulator, MQ135Simulator, MQ2Simulator, DHT22Simulator
├── scenarios/
│   ├── __init__.py        # Scenario registry & lookup
│   └── profiles.py        # 5 repeatable ScenarioProfile definitions
├── assembler.py           # TelemetryRecord & TelemetryAssembler
├── validation.py          # Standalone validate_record() / validate_batch()
├── scheduler.py           # Monotonic SamplingScheduler + error counters
├── transport.py           # HttpTelemetryTransport + normalize_ingestion_url()
├── runner.py              # Coordinates scheduler + transport
└── cli.py                 # Batch, scheduled & --continuous CLI runner
```

Deterministic seeding (`--seed <int>`) uses an isolated `random.Random(seed)` instance for reproducible runs.

---

## 3. Unified Flat 10-Field JSON Telemetry Contract

```json
{
  "device_id": "sim-node-alpha",
  "source_type": "simulated",
  "timestamp": "2027-01-01T08:22:13Z",
  "pm1_0": 9.4,
  "pm2_5": 14.7,
  "pm10": 23.7,
  "mq135_signal": 126.7,
  "mq2_signal": 97.4,
  "temperature": 24.6,
  "humidity": 49.2
}
```

| Field | Type | Unit | Nullable | Validation Bounds & Notes |
| --- | --- | --- | --- | --- |
| `device_id` | `string` | Identifier | No | Required non-empty string |
| `source_type` | `string` | Enum | No | Strictly `"simulated"` or `"esp32"` |
| `timestamp` | `string` | ISO 8601 UTC | No | Timezone-aware UTC (`Z` or `+00:00`) |
| `pm1_0`, `pm2_5`, `pm10` | `number` | µg/m³ | Yes (`null`) | `[0.0, 1000.0]`; present pairs satisfy `pm1_0 ≤ pm2_5 ≤ pm10` |
| `mq135_signal`, `mq2_signal` | `number` | Raw 12-bit equiv | Yes (`null`) | `[0.0, 4095.0]`; **NOT** calibrated ppm / CO₂ / gas ID |
| `temperature` | `number` | °C | Yes (`null`) | `[-40.0, 80.0]` (DHT22 range) |
| `humidity` | `number` | %RH | Yes (`null`) | `[0.0, 99.9]` (DHT22 extended range; SQLite guardrail `<= 100.0`) |

### Missing, Invalid, and Duplicate Policy
- **Zero-coercion rule:** Missing readings remain JSON `null` → Python `None` → SQL `NULL` → CSV `""` → TXT `N/A` → Dashboard `N/A` (**never `0`**).
- **Non-finite rejection:** `NaN`, `Infinity`, `-Infinity` rejected at JSON parse time (`HTTP 400`).
- **No silent mutation:** Unexpected keys (e.g., nested `readings` / legacy `pm25`), booleans/strings as numbers, naive/non-UTC timestamps, out-of-range values, and PM ordering violations fail with structured `ValidationErrorDetail(field, code, category, message)` across categories `metadata`, `type`, `range`, and `consistency` (`HTTP 422`).
- **Duplicates preserved:** Repeated `(device_id, sensor_timestamp)` submissions are retained as legitimate rows rather than silently discarded.

---

## 4. Available Simulation Scenarios

| Scenario Key | Purpose | Key Behavior |
| --- | --- | --- |
| `normal` *(default)* | Baseline clean air | Low PM, low generic gas signals, ~24.5 °C / ~48% RH |
| `moderate` | Moderate particulate rise | Elevated PM2.5 (~75 µg/m³ base), slight gas rise |
| `hazardous` | Critical PM event | High PM2.5 (~280 µg/m³ base; project-defined, **not** official AQI) |
| `smoke_event` | Simulated smoke/gas spike | Ramp/hold/decay spike on MQ-135, MQ-2 & PM *(no gas ID claimed)* |
| `temp_humidity_variation` | Ambient swings | Smooth sinusoidal/cosine temperature & humidity variation |

---

## 5. Monotonic Sampling Scheduler (`simulator/scheduler.py`)

- **Scheduling Policy:** **Monotonic interval scheduling with overrun resynchronization and no catch-up bursts** *(not strict fixed-rate scheduling)*.
- Uses **`time.monotonic()`** to advance `next_tick += interval_seconds`. If a cycle finishes past `next_tick`, `stats.missed_cycles` increments and `next_tick` resets to `now + interval_seconds` — preventing overlapping cycles and burst storms.
- **Shutdown:** `threading.Event.wait(timeout)` wakes immediately on `stop()`.
- **DHT22 Minimum Interval:** `enforce_dht22_min_interval=True` by default (rejects `< 2.0 s`). Software-only override: **`--allow-fast-interval`** (`enforce_dht22_min_interval=False`).
- **Four Distinct Error Counters (loop continues):**
  1. `generation_errors` — exception raised during sample generation
  2. `validation_errors` — unexpected exception inside validator
  3. `validation_failures` — record rejected by validation (not emitted)
  4. `emission_errors` — exception raised inside `on_record` callback (not counted as emitted)
- Unhandled exceptions inside `on_error` propagate out rather than being silently swallowed.

---

## 6. HTTPX Transport & CLI Usage

- `normalize_ingestion_url()` appends `/api/v1/readings` cleanly when given a base URL such as `http://127.0.0.1:8000` (fixing the earlier `POST / 404` defect `b87cd48`).

```powershell
# Finite run sending 10 readings every 5 s to FastAPI
.\.venv\Scripts\python.exe -m simulator.cli --api-url http://127.0.0.1:8000 --count 10 --interval 5 --seed 42

# Continuous mode (Ctrl+C to stop cleanly)
.\.venv\Scripts\python.exe -m simulator.cli --api-url http://127.0.0.1:8000 --continuous --interval 5 --seed 42

# Fast software-only test (overrides DHT22 2.0 s check)
.\.venv\Scripts\python.exe -m simulator.cli --interval 0.1 --allow-fast-interval --count 2 --seed 5
```

---

## 7. Future ESP32 Compatibility

Future `ESP32-DevKitC V4` firmware will replace the Python generators behind the exact same flat 10-field JSON contract with `source_type: "esp32"` (PMS5003 over `UART2` checksummed frames, DHT22 over `GPIO23`, MQ-135/MQ-2 over conditioned `ADC1`, NTP UTC clock). Zero backend, DB, alert, report, or dashboard changes are required.
