# Sensor Data Contract and Compatibility

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 2 – Task 5 (Unified Telemetry Data Contract & Compatibility)
- **Status:** READY FOR REVIEW (Proposed Logical Contract Only; Not Implemented Yet)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the unified logical sensor data contract shared between the current **Python virtual sensor simulator** and the planned future **ESP32 physical sensor node**. Both data sources must eventually transmit telemetry matching this single logical specification into the same FastAPI ingestion pipeline.

- **In Scope:** Proposed JSON structure, field-by-field definitions, metadata and timestamp rules, missing/invalid reading policy, simulation-to-ESP32 compatibility matrix, preliminary sampling/data-quality considerations, and sensor/AQI limitations.
- **Out of Scope:** Actual Pydantic models, FastAPI routes, SQLite DDL, simulator implementation, or ESP32 firmware (**Phases 4 & 8**).

---

## 2. Telemetry Contract Overview

- **Transport:** HTTP REST `POST` with JSON body (`Content-Type: application/json`).
- **Source Parity:** Identical logical field names, units, and null-handling rules apply to both `"simulated"` and `"esp32"` sources.
- **Consistency Resolution:** Earlier baseline drafts (`API_REFERENCE.md`, `DATA_FLOW_AND_LOGGING.md`, `DATABASE_DESIGN.md`) used placeholder `"hardware"` and nested `readings` / `pm25` keys. This document supersedes those draft names at the logical level with `source_type` values **`"simulated"`** or **`"esp32"`** and standardized flat field names (`pm1_0`, `pm2_5`, `pm10`, `mq135_signal`, `mq2_signal`, `temperature`, `humidity`). Existing draft docs will be updated during Phase 4 implementation.

---

## 3. Proposed JSON Example (Illustrative Only)

> **Notice:** The example below is **illustrative only** and represents a proposed logical contract—**not** implemented API behavior or real measured data.

```json
{
  "device_id": "sim-node-alpha",
  "source_type": "simulated",
  "timestamp": "2027-01-01T08:00:00Z",
  "pm1_0": 12.0,
  "pm2_5": 18.4,
  "pm10": 31.2,
  "mq135_signal": 145.0,
  "mq2_signal": 98.5,
  "temperature": 25.4,
  "humidity": 52.1
}
```

---

## 4. Field-by-Field Specification

| Field | Type | Unit | Source Sensor | Required? | Nullable? | Validity Considerations | Simulation Representation | Future ESP32 Representation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `device_id` | String | Identifier | Source metadata | Required | No | Non-empty, stable unique ID per virtual/physical node | Configured virtual node ID (e.g., `sim-node-alpha`) | Configured hardware node ID (e.g., `esp32-node-alpha`) |
| `source_type` | Enum string | Label | Source metadata | Required | No | Strictly `"simulated"` or `"esp32"` | Always `"simulated"` | Always `"esp32"` |
| `timestamp` | String | ISO 8601 UTC | Source clock / NTP | Required | No | Valid UTC timestamp (`Z` or `+00:00`) | Generated UTC timestamp at sample emission | NTP-synced UTC time (or backend fallback if unsynced) |
| `pm1_0` | Number | µg/m³ | PMS5003 | Optional | Yes (`null`) | Finite, non-negative (`≥ 0`); manufacturer max range note: `≥ 1000 µg/m³` | Synthetic PM1.0 estimate (`pm1_0 ≤ pm2_5 ≤ pm10`) | Parsed from PMS5003 UART checksum-verified frame |
| `pm2_5` | Number | µg/m³ | PMS5003 | Optional | Yes (`null`) | Finite, non-negative (`≥ 0`); effective 0–500 µg/m³ (max ≥ 1000) | Synthetic PM2.5 estimate | Parsed from PMS5003 UART checksum-verified frame |
| `pm10` | Number | µg/m³ | PMS5003 | Optional | Yes (`null`) | Finite, non-negative (`≥ 0`); effective 0–500 µg/m³ (max ≥ 1000) | Synthetic PM10 estimate | Parsed from PMS5003 UART checksum-verified frame |
| `mq135_signal` | Number | Broad-response / raw-equiv | MQ-135 | Optional | Yes (`null`) | Finite, non-negative; **never** treated as calibrated CO₂/ppm | Synthetic broad-response gas-index / raw-equiv value | Conditioned ADC1 reading / uncalibrated signal |
| `mq2_signal` | Number | Broad-response / raw-equiv | MQ-2 | Optional | Yes (`null`) | Finite, non-negative; **never** treated as calibrated ppm or specific gas ID | Synthetic combustible-gas/smoke indicator | Conditioned ADC1 reading / uncalibrated signal |
| `temperature` | Number | °C | DHT22 | Optional | Yes (`null`) | Finite; manufacturer range `-40` to `+80 °C` | Synthetic ambient temperature (Scenarios A–E) | Digital single-bus DHT22 temperature read |
| `humidity` | Number | %RH | DHT22 | Optional | Yes (`null`) | Finite; `0–100 %RH` (normal working scope `0–80 %RH`, ext. up to `99.9 %RH`) | Synthetic relative humidity (Scenarios A–E) | Digital single-bus DHT22 humidity read |

---

## 5. Metadata and Timestamp Rules

- **Stable Device IDs:** Every virtual node and future ESP32 node must use a consistent `device_id` across restarts so historical trends remain continuous.
- **Source Separation:** `source_type` strictly distinguishes `"simulated"` from `"esp32"` across validation, SQLite queries, dashboard visuals, alerts, and CSV/TXT reports.
- **UTC Representation:** Measurement timestamps must use **ISO 8601 UTC** (`YYYY-MM-DDTHH:MM:SSZ`). Local timezone formatting (e.g., IST) belongs strictly in the presentation/report layer.
- **Timestamp Responsibility:** The data source generates the measurement timestamp (`timestamp`). In future ESP32 mode, if NTP is unavailable, the backend may record a fallback receipt timestamp while flagging the reading appropriately.
- **Measurement Time vs. Receipt Time:** Distinguish **when the reading was captured** (`timestamp`) from **when FastAPI received it** (server receipt timestamp added during ingestion).
- **Duplicates & Out-of-Order Packets:** Repeated `(device_id, timestamp)` submissions from retries should be detected/handled without corrupting history. *Limitation for Phase 8:* Timestamp-only uniqueness has edge cases (sub-second bursts sharing a second-level timestamp, or unsynced ESP32 NTP clocks causing collisions). Evaluate millisecond precision or an optional client-generated idempotency/request ID when designing the SQLite schema in Phase 8. Out-of-order packets must be ordered by measurement timestamp in historical charts and reports.

---

## 6. Missing and Invalid Reading Policy

| Condition | JSON Payload | Validation / Backend Handling | SQLite Storage | CSV / TXT Export |
| --- | --- | --- | --- | --- |
| **Missing / Timed-Out Read** | `null` | Accepted as unavailable; flagged if needed | `NULL` | Empty cell (CSV) / `N/A` (TXT) |
| **Malformed / Non-Finite (`NaN`/`Inf`)** | Invalid payload | Rejected (`400`/`422`) or marked unavailable per endpoint validation policy | Not inserted as `0` | Omitted / `N/A` |
| **Out-of-Bounds Reading** | Invalid value | Rejected or quarantined as suspect/unavailable per configured bounds | Not silently clamped to `0` | `N/A` if unavailable |
| **Genuine Zero Reading** | `0` / `0.0` | Valid numeric measurement (distinct from `null`) | `0` / `0.0` | `0` / `0.0` |

> **Zero-Coercion Rule:** Missing, failed, or invalid sensor measurements must **never** be silently converted to numeric `0`.

---

## 7. Simulation-to-ESP32 Compatibility Matrix

| Logical Field | Unit | Type | Python Simulator Source | Future ESP32 Source | Key Limitations / Source Considerations |
| --- | --- | --- | --- | --- | --- |
| `pm1_0` | µg/m³ | Number / `null` | Synthetic optical PM1.0 generator | PMS5003 UART frame (3.3V TTL) | Optical estimate; humidity/fog skew; verify checksum |
| `pm2_5` | µg/m³ | Number / `null` | Synthetic optical PM2.5 generator | PMS5003 UART frame (3.3V TTL) | Optical estimate; not regulatory gravimetric data |
| `pm10` | µg/m³ | Number / `null` | Synthetic optical PM10 generator | PMS5003 UART frame (3.3V TTL) | Optical estimate; not regulatory gravimetric data |
| `mq135_signal` | Raw-equiv / index | Number / `null` | Synthetic broad-response indicator | MQ-135 via verified voltage conditioning → ADC1 | Non-selective; 48 h initial burn-in; no uncalibrated ppm/CO₂ |
| `mq2_signal` | Raw-equiv / index | Number / `null` | Synthetic smoke/gas indicator | MQ-2 via verified voltage conditioning → ADC1 | Broad-response; smoke is uncalibrated; no specific gas ID |
| `temperature` | °C | Number / `null` | Synthetic ambient temp generator | DHT22 digital single-bus (3.3V) | ≥ 2 s sampling interval; keep away from MQ heaters |
| `humidity` | %RH | Number / `null` | Synthetic ambient %RH generator | DHT22 digital single-bus (3.3V) | Normal scope `0–80 %RH` (ext. up to `99.9 %RH`); ≥ 2 s interval |

Internal acquisition methods differ (Python math vs. UART/ADC1/single-bus drivers), but both sources emit the **exact same logical fields**.

---

## 8. Sampling and Data Quality Requirements

- **PMS5003:** Streams internally every ~1 s; verify UART frame checksum (`0x42 0x4D` header) and allow airflow stabilization.
- **MQ-135 & MQ-2:** Account for **≥ 48 h** initial manufacturer-specified preheating/burn-in (new/long-stored sensors) and routine stabilization after power interruptions; under continuous powered operation, no repeated daily warm-up cycle is universally required.
- **DHT22:** Enforce **≥ 2 s** minimum sampling interval and **1 s** power-up delay to avoid self-heating and read errors.
- **Simulator Sampling:** Configurable emission interval supporting repeatable Scenarios A–E and controlled injection of missing/invalid readings.
- **Network Interruptions & Retries:** Bounded HTTP timeouts, retry/backoff, and duplicate submission handling.
- **Out-of-Order Readings:** Preserve original measurement timestamps and sort chronologically on query/export.
- *Exact production sampling intervals remain configurable and will be finalized during Phase 4 implementation.*

---

## 9. Sensor Limitations and AQI Considerations

- **PMS5003:** Particulate matter **estimates**, not regulatory-grade reference instruments.
- **MQ-135:** Broad-response gas sensor — **not** a selective or calibrated CO₂ measurement device.
- **MQ-2:** Broad-response combustible gas/smoke sensor — **cannot** selectively identify a specific gas from an uncalibrated response.
- **Raw MQ Readings:** Must **never** be converted to ppm without a validated calibration method.
- **DHT22:** Measures temperature (°C) and relative humidity (%RH) only.
- **Official CPCB National AQI:** Must **only** be calculated when all applicable CPCB methodology, valid pollutant inputs, averaging periods, and data validity rules are satisfied — never from MQ raw signals.
- **Educational Thresholds:** Project-defined pollution classifications must always be labeled clearly as **educational / project-defined**.

---

## 10. Deferred Implementation Decisions

- Exact Pydantic validation models, FastAPI route paths, and error response payloads (**Phase 4**).
- Exact production sampling interval defaults and warm-up gating durations (**Phase 4**).
- Exact physical `mq135_signal` / `mq2_signal` scaling representation (raw ADC counts vs. normalized ratio/index) once ESP32 variant and module circuits are verified (**Phase 3 / hardware phase**).
- Exact SQLite table DDL, unique constraints for deduplication, and retention policy (**Phase 8**).
- Exact educational threshold breakpoints and CPCB AQI validity implementation (**Phase 5**).
