# Virtual Sensor Acquisition Implementation

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 4 – Task 1 (Virtual Sensor Data Acquisition)
- **Status:** IMPLEMENTED – TESTED (Standalone Simulator Only; No Backend/DB/UI Integration Yet)
- **Last Updated:** 2027-01-01

---

## 1. Module Structure

Implemented strictly using the Python 3.11 standard library (no new dependencies added):

```text
simulator/
├── __init__.py            # Package exports
├── config.py              # SimulatorConfig dataclass & input validation
├── sensors.py             # Independent sensor generators (PMS5003, MQ135, MQ2, DHT22)
├── scenarios/
│   ├── __init__.py        # Scenario registry, lookup & listing
│   └── profiles.py        # 5 configurable ScenarioProfile definitions
├── assembler.py           # TelemetryRecord dataclass & TelemetryAssembler
└── cli.py                 # Standalone JSON Lines CLI runner
```

Each sensor generator class (`PMS5003Simulator`, `MQ135Simulator`, `MQ2Simulator`, `DHT22Simulator`) is independent so future ESP32 hardware drivers can replace them behind the same flat telemetry contract.

---

## 2. Implemented Flat Telemetry Contract

Every emitted record uses the exact 10-field flat JSON contract (`source_type` locked to `"simulated"`, UTC ISO 8601 `timestamp` ending in `Z`, `null` for missing reads — never zero-coerced):

`device_id`, `source_type`, `timestamp`, `pm1_0`, `pm2_5`, `pm10`, `mq135_signal`, `mq2_signal`, `temperature`, `humidity`.

### Real Example Output (`python -m simulator.cli --scenario normal --count 1 --seed 42`)

```json
{"device_id": "sim-node-alpha", "source_type": "simulated", "timestamp": "2027-01-01T08:22:13Z", "pm1_0": 9.4, "pm2_5": 14.7, "pm10": 23.7, "mq135_signal": 126.7, "mq2_signal": 97.4, "temperature": 24.6, "humidity": 49.2}
```

---

## 3. Available Scenarios

| Scenario Key | Purpose | Key Behavior |
| --- | --- | --- |
| `normal` *(default)* | Normal air quality baseline | Low PM, low generic gas signals, steady ~24.5 °C / ~48% RH |
| `moderate` | Moderate particulate pollution | Elevated PM2.5 (~75 µg/m³ base), slight gas-signal rise |
| `hazardous` | High/hazardous project-defined PM pollution | Very high PM2.5 (~280 µg/m³ base; educational scenario, **not** official CPCB AQI) |
| `smoke_event` | Simulated smoke/gas-response spike | Step-based ramp/hold/decay spike on `mq135_signal`, `mq2_signal`, and PM *(no specific gas ID claimed)* |
| `temp_humidity_variation` | Ambient temp/humidity variation | Smooth sinusoidal/cosine variation across steps |

Deterministic seeding (`--seed <int>`) uses an isolated `random.Random(seed)` instance for reproducible testing.

---

## 4. Execution Instructions

From the repository root using `.venv`:

```powershell
# Default normal scenario (5 JSON Lines records)
.\.venv\Scripts\python.exe -m simulator.cli

# Deterministic smoke event with 10 records
.\.venv\Scripts\python.exe -m simulator.cli --scenario smoke_event --count 10 --seed 42

# Test missing-value emission (null, never 0)
.\.venv\Scripts\python.exe -m simulator.cli --scenario normal --count 5 --missing-rate 0.5 --seed 7
```

---

## 5. Automated Testing & Actual Results

Test suite: [../tests/unit/test_virtual_sensor_acquisition.py](../../../tests/unit/test_virtual_sensor_acquisition.py)

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_virtual_sensor_acquisition.py -v
```

- **Actual Result:** **`7 passed in 0.11s`** (`Python 3.11.0`, `pytest 9.2.0`)
- Verified: 10-key flat contract & metadata, UTC ISO 8601 format, bounds & `0 ≤ pm1_0 ≤ pm2_5 ≤ pm10` across all 5 scenarios, scenario differentiation, deterministic seed replay, `None`/`null` missing-reading emission, invalid config/scenario errors, and CLI stdout/exit codes.

---

## 6. Limitations & Future ESP32 Integration

- Generates synthetic data only — **not** physical sensor output, calibrated gas ppm, CO₂ readings, or official CPCB AQI.
- Standalone stdout CLI only; HTTPX transport, FastAPI ingestion, SQLite persistence, sampling scheduler, and Streamlit dashboard integration belong to subsequent tasks/phases.
- Future ESP32 firmware will reuse the exact same flat 10-field contract with `source_type: "esp32"`.
