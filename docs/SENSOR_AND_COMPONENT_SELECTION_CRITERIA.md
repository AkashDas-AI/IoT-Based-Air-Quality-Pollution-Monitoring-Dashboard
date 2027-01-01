# Sensor and Component Selection Criteria

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 2 – Task 1 (Selection Criteria Only; Final Selection Pending Task 2)
- **Status:** READY FOR REVIEW
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the technical, functional, accuracy, and practical criteria for evaluating and selecting environmental sensors, microcontroller/communication components, and software modules for the **IoT-Based Air Quality & Pollution Monitoring Dashboard**.

- **In Scope:** Selection criteria, evaluation checklists, accuracy/calibration rules, simulation-first constraints, and future hardware compatibility criteria.
- **Out of Scope:** Finalizing specific sensor models or bills of materials (**Phase 2 – Task 2**), circuit/pin design (**Phase 3**), and any application, simulator, backend, dashboard, or firmware implementation.

---

## 2. Project Operating Assumptions

- **Current Version (Simulation-First):** Physical hardware is currently unavailable. Development prioritizes:
  `Python Virtual Sensor Simulator → HTTP REST (JSON) → FastAPI Backend → SQLite → Streamlit + Plotly Dashboard`.
- **Future Version (Deferred Hardware):** Optional physical ESP32 integration must connect to the **same** FastAPI ingestion API, validation pipeline, SQLite database, and Streamlit dashboard.
- **Tooling Boundary:** Arduino IDE, ESP32 board-core installation, physical wiring, and Serial Monitor testing are deferred and are **not** required for current software implementation.
- **Data Integrity:** Simulated telemetry must always carry explicit source tagging (`source_type: "simulated"`) to remain strictly distinguishable from future physical telemetry (`source_type: "hardware"`).

---

## 3. Sensor Selection Criteria

Each candidate sensor category must be evaluated across the following ten dimensions:

1. **Measurement capability** (what physical phenomenon is actually detected vs. estimated)
2. **Measurement units** (standard SI/environmental units or uncalibrated raw index)
3. **Output format and interface** (UART/serial, digital single-wire, I2C, or analog voltage/ADC)
4. **Typical measurement range** (manufacturer-specified operating range)
5. **Resolution and accuracy** (manufacturer datasheet tolerances; distinguish estimates from reference-grade values)
6. **Calibration requirements and limitations** (warm-up/preheat time, drift, baseline `R0`/zero needs, cross-sensitivity)
7. **Simulation feasibility** (can realistic time-varying values and fault scenarios be modeled cleanly in Python?)
8. **Future ESP32 compatibility** (3.3V logic tolerance, ADC1 availability with Wi-Fi active, power budget, standard library support)
9. **Data availability and validation requirements** (checksum verification, physical range checks, null handling, warm-up gating)
10. **Limitations and potential sources of error** (humidity/temperature influence, aging, saturation, fan/heater wear, non-selectivity)

### 3.1 Particulate Matter Sensors (PM1.0, PM2.5, PM10)

| Criterion | Evaluation Standard |
| --- | --- |
| **Capability** | Optical/laser scattering estimates for PM1.0, PM2.5, and PM10 mass concentrations |
| **Units** | µg/m³ |
| **Output / Interface** | Structured digital frame (e.g., UART/serial) with frame header and checksum |
| **Range & Accuracy** | Must state manufacturer-specified range and accuracy limits; treat as low-cost sensor estimates, not regulatory reference instruments |
| **Calibration & Limits** | Sensitive to high humidity, condensation, airflow obstructions, and dust accumulation |
| **Simulation Feasibility** | High — supports normal baseline, moderate rise, spikes, and hazardous levels |
| **ESP32 Compatibility** | Verify 3.3V vs. 5V logic levels, power rail current for internal fan, and hardware UART availability |
| **Validation** | Frame checksum verification, non-negative bounds check, reject malformed/incomplete frames as missing (`NULL`) |

### 3.2 Broad-Response Gas and Smoke Sensors

| Criterion | Evaluation Standard |
| --- | --- |
| **Capability** | Broad-response change in electrical resistance/voltage due to mixed gases, VOCs, combustible gases, or smoke |
| **Units** | Raw ADC count / voltage ratio / uncalibrated gas-response index *(never validated ppm without proper calibration)* |
| **Output / Interface** | Analog voltage output requiring ADC1 on ESP32 (with voltage scaling if powered at 5V) |
| **Range & Accuracy** | Broad sensitivity only; non-selective across multiple gas species; datasheet curves are indicative, not calibrated concentration guarantees |
| **Calibration & Limits** | Requires heater preheat/warm-up, clean-air baseline reference, and temperature/humidity drift awareness |
| **Simulation Feasibility** | High — supports baseline noise, smoke/gas leakage spikes, and drift/fault scenarios |
| **ESP32 Compatibility** | Must use **ADC1** (not ADC2, which conflicts with Wi-Fi) and voltage divider to keep input strictly ≤ 3.3V; account for heater current draw |
| **Validation** | Warm-up gating, ADC bounds check, flag suspect/out-of-range readings without silent zero conversion |

### 3.3 Temperature Sensors

| Criterion | Evaluation Standard |
| --- | --- |
| **Capability** | Ambient air temperature measurement |
| **Units** | °C |
| **Output / Interface** | Digital bus (single-wire or I2C) |
| **Range & Accuracy** | Must cover typical indoor/outdoor ambient conditions with datasheet-specified resolution and accuracy |
| **Calibration & Limits** | Susceptible to self-heating near power regulators or gas-sensor heaters; enclosure airflow matters |
| **Simulation Feasibility** | High — supports stable baseline and diurnal/rising-falling Scenario E profiles |
| **ESP32 Compatibility** | Prefer native 3.3V operation, stable pull-up requirements, and documented minimum sampling interval |
| **Validation** | Physical plausibility bounds, checksum/read-success check, preserve missing reads as `NULL` |

### 3.4 Relative Humidity Sensors

| Criterion | Evaluation Standard |
| --- | --- |
| **Capability** | Ambient relative humidity measurement |
| **Units** | %RH |
| **Output / Interface** | Digital bus (often combined with temperature sensor) |
| **Range & Accuracy** | Physical bounds 0–100 %RH with datasheet-specified accuracy and drift notes |
| **Calibration & Limits** | Condensation risk, slow response after step changes, hysteresis, and long-term aging |
| **Simulation Feasibility** | High — supports stable and varying humidity profiles linked with temperature changes |
| **ESP32 Compatibility** | 3.3V logic compatibility, non-blocking read timing, and shared sensor read error handling |
| **Validation** | Clamp/reject readings outside 0–100 %RH; never silently replace read failures with `0` |

---

## 4. Controller and Communication Criteria

| Component | Role | Selection Criteria |
| --- | --- | --- |
| **Python Virtual Sensor Simulator** | Current primary data source | Repeatable Scenarios A–E, configurable sampling interval, emits standardized JSON with `source_type: "simulated"`, zero hardware dependency |
| **ESP32 Microcontroller** | Planned future edge controller | Dual-core Wi-Fi MCU, 3.3V logic (non-5V tolerant), sufficient ADC1/UART/digital GPIOs, wide ecosystem support *(deferred; not required in current phase)* |
| **HTTP REST (FastAPI)** | Primary communication protocol | Simple, inspectable, stateless ingestion and query transport; compatible with Python `httpx` simulator today and ESP32 Wi-Fi HTTP client in future *(MQTT remains optional future enhancement)* |
| **JSON Telemetry Format** | Common data contract | Identical schema across virtual simulator and physical ESP32 (`device_id`, `source_type`, `timestamp`, parameter values, quality flags) |
| **Hardware/Software Parity** | Continuity criterion | Backend validation, SQLite storage, alert logic, dashboard, and report exports must not depend on separate pipelines for simulated vs. physical data |

---

## 5. Software Component Criteria

All software stack components are already established in the project architecture and are retained without introducing unnecessary alternatives:

| Component | Established Choice | Selection & Acceptance Criteria |
| --- | --- | --- |
| **Virtual Simulator** | Python (`httpx`) | Deterministic/configurable scenarios, explicit `simulated` tagging, console/log evidence, graceful API-error handling |
| **Backend API** | Python + FastAPI + Pydantic | Strict input validation, standardized HTTP status codes, clean separation of routes/schemas/services/database |
| **Database** | SQLite (`sqlite3`) | Local zero-server persistence, timestamped records, `NULL` preservation for missing values, `source_type` indexing, alert/calibration history |
| **Dashboard** | Streamlit | Local-first interactive UI, HTTP REST periodic auto-refresh, clear display of all 9 required fields, source-type separation |
| **Visualization** | Plotly | Interactive historical time-series charts with labeled axes, units, timestamps, legends, and threshold overlays |
| **Threshold & Alert Processing** | Python service module | Configurable rules, `Normal`/`Warning`/`High`/`Hazardous` states, cooldown & duplicate-alert prevention, explicit educational vs. official AQI separation |

---

## 6. Technical Accuracy and Calibration Considerations

The following mandatory rules govern all sensor selection, simulation, processing, display, and reporting:

1. **MQ-135:** Broad-response gas sensor — **not** a selective or calibrated CO₂ measurement device.
2. **MQ-2:** Broad-response combustible-gas and smoke sensor — cannot selectively identify a specific gas.
3. **Raw MQ Analog Readings:** Must **never** be presented as validated gas concentration in ppm without an appropriate, verified calibration procedure.
4. **DHT22:** Provides temperature (°C) and relative humidity (%RH) only.
5. **PMS5003:** Provides particulate matter estimates (PM1.0, PM2.5, PM10), not regulatory-grade reference measurements.
6. **Official CPCB AQI:** Must **not** be claimed unless the applicable CPCB National AQI methodology, required pollutant inputs, averaging periods, and data validity rules are satisfied. Never derive official AQI from raw MQ ADC readings.
7. **Classification Labeling:** Project-defined/educational pollution threshold classifications must always be clearly distinguished from official AQI.
8. **Missing & Invalid Data:** Missing, malformed, or failed sensor readings must **never** be silently converted to `0`; preserve them as `NULL` / unavailable.

---

## 7. Simulation-First Requirements

- Every selected measurement parameter must have a clearly defined virtual equivalent that produces realistic units and ranges.
- Simulator outputs must explicitly support repeatable **Scenarios A–E** (`Normal`, `Moderate`, `Smoke/Gas Leakage`, `Hazardous`, `Temperature & Humidity Variation`).
- Simulator console/log output must be clearly labeled as simulated and never presented as ESP32 Serial Monitor evidence.
- Current implementation and validation must proceed cleanly without requiring Arduino IDE, ESP32 board-core installation, or physical sensors.

---

## 8. Future Hardware Compatibility Requirements

- Physical ESP32 nodes must transmit JSON payloads to the exact same FastAPI HTTP REST ingestion endpoint used by the simulator.
- All sensor interfaces must respect **3.3V ESP32 GPIO logic limits** (voltage dividers or level shifters for 5V outputs).
- Analog gas sensors must be assigned to **ADC1** pins only (avoiding ADC2 conflicts with Wi-Fi).
- Common ground (`GND`) and adequate regulated 5V power supply sizing must account for Wi-Fi peaks, optical sensor fans, and gas-sensor heaters.
- Warm-up timers, frame checksum checks, and calibration metadata hooks must remain compatible with the backend data quality flags.

---

## 9. Selection Evaluation Checklist

Use this checklist in **Phase 2 – Task 2** when evaluating and finalizing each component:

- [ ] Parameter measured and units clearly defined (no unvalidated ppm claims)
- [ ] Interface compatible with future ESP32 (UART / I2C / digital / ADC1) and 3.3V logic safety
- [ ] Manufacturer datasheet range, resolution, accuracy, and warm-up requirements documented
- [ ] Known error sources, drift, and calibration limitations explicitly recorded
- [ ] Simulation equivalent maps 1:1 to the standardized JSON telemetry contract
- [ ] Missing/invalid reading behavior preserves `NULL` rather than coercing to `0`
- [ ] Power supply and current budget requirements identified for future hardware build
- [ ] No conflict with official CPCB AQI rules or educational classification labeling

---

## 10. Pending Decisions for Subsequent Tasks

- **Phase 2 – Task 2 (Final Selection):** Confirm exact baseline sensor models (e.g., PMS5003, MQ-135, DHT22, optional MQ-2), exact ESP32 board variant, optional local indicators (OLED/LEDs/buzzer), and formal virtual equivalents matrix.
- **Phase 3 (Circuit Design & Simulation):** Lock GPIO pin numbers, voltage divider values, power rail architecture, and wiring/simulation diagrams.
- **Phase 4 (Sensor Data Reading):** Lock exact JSON payload schema field names, validation bounds, and sampling intervals.
- **Phase 5 (AQI & Threshold Logic):** Lock project-defined educational threshold breakpoints and verify CPCB National AQI eligibility rules.
