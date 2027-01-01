# Software Component Selection

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 2 – Task 4 (Simulation & Software Component Finalization)
- **Status:** READY FOR REVIEW (Architecture & Responsibilities Only; No App Code Yet)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document finalizes the selection, responsibilities, interfaces, and architectural requirements of the software components supporting the simulation-first **IoT-Based Air Quality & Pollution Monitoring Dashboard**.

- **In Scope:** Component selection rationale, responsibilities, integration flow, scenario management, validation, storage, alert processing, visualization, and configuration requirements.
- **Out of Scope:** Implementing Python source code, Pydantic models, FastAPI endpoints, SQLite migrations, Streamlit views, configuration files, or ESP32 firmware (**Phases 4–9**).

---

## 2. Selected Software Stack (Verified in Phase 1 `.venv/`)

| Component | Selected Technology | Verified Version | Primary Role |
| --- | --- | --- | --- |
| **Runtime** | Python | `3.11.0` | Execution environment for simulator, backend, dashboard, and tests |
| **HTTP Client** | HTTPX | `0.29.0` | Simulator HTTP POST client and backend integration testing |
| **Backend API** | FastAPI + Uvicorn | `0.170.8` / `0.58.0` | HTTP REST ingestion, query, and export API |
| **Validation** | Pydantic | `2.14.4` | Request/response schema and constraint validation |
| **Database** | SQLite (`sqlite3` stdlib) | `3.38.4` | Local persistent storage for telemetry, alerts, and history |
| **Dashboard UI** | Streamlit | `1.69.0` | Local-first interactive web dashboard |
| **Visualization** | Plotly | `6.9.0` | Interactive environmental trend and history charts |
| **Data / Reports** | Pandas | `2.3.3` | Tabular aggregation and CSV/TXT report support |
| **Config / Testing** | `python-dotenv` / `pytest` | `1.2.5` / `9.2.0` | Environment loading and automated test execution |

---

## 3. Individual Component Responsibilities

### A. Python Virtual Sensor Simulator
- Runs natively in **Python 3.11** (`.venv/`).
- Simulates outputs corresponding to the four selected sensors (`PMS5003`, `MQ-135`, `MQ-2`, `DHT22`).
- Manages active scenario selection, configurable measurement variation/noise, and ISO 8601 UTC timestamp generation.
- Supports injecting **invalid and missing (`null`) readings** to test validation and resilience.
- Transmits payloads via **HTTPX** over HTTP POST with bounded timeouts and retry/backoff.
- **Strict Separation:** Sensor value generation logic must remain cleanly separated from HTTP API transmission logic.

### B. Scenario Management
- Defines and drives repeatable, configurable simulation scenarios (detailed in Section 4).
- Supports optional deterministic seeding for reproducible testing and clearly labels active scenario names in simulator logs.

### C. FastAPI Backend
- Receives telemetry payloads over HTTP REST (`POST`).
- Delegates request validation to Pydantic schemas.
- Coordinates processing, calibration/quality tagging, and alert evaluation.
- Persists valid records and alert events to SQLite and serves query/report endpoints.
- Returns consistent HTTP status codes and structured error responses for invalid or failed requests.

### D. Pydantic Validation
- Validates incoming payload structure, data types, and nullable measurement fields.
- Enforces numeric bounds and finite-value checks (rejects `NaN`, `Inf`, `-Inf`).
- Validates ISO 8601 timestamps and allowed `source_type` values (`"simulated"` or `"esp32"`).
- Clearly rejects malformed telemetry with descriptive validation errors. *(Actual model code deferred to Phase 4.)*

### E. SQLite Database
- Provides zero-server, local persistent storage (under `data/runtime/`, ignored by Git).
- Stores timestamped telemetry history, alert history, and device/source metadata.
- Preserves missing or failed measurements explicitly as SQL **`NULL`** — never coercing missing readings to `0`.
- Supports indexed time-range queries by `device_id`, `source_type`, and `timestamp` for dashboard charts and CSV/TXT reports.

### F. Streamlit Dashboard
- Presents a local-first web interface displaying all required current readings, pollution category/status, active alert widget, device/source status, and latest timestamp.
- Connects to FastAPI exclusively via HTTP REST (no direct SQLite coupling in UI logic).
- Supports historical views, alert history, report/export controls (CSV and TXT), and configurable periodic auto-refresh.

### G. Plotly Visualization
- Renders interactive historical trend charts for `PM2.5`, `PM10`, `Temperature`, `Relative Humidity`, and valid air-quality indicators.
- Displays pollution category history and alert history timelines with labeled axes, units, timestamps, and legends.
- **Accuracy Rule:** Never presents raw MQ-135/MQ-2 analog/index readings as calibrated gas concentrations in ppm or official AQI.

### H. Alert and Threshold Processing
- Implemented as a dedicated backend **service module**, strictly separated from Streamlit UI code.
- Evaluates project-defined pollution categories and severity levels (`Normal`, `Warning`, `High`, `Hazardous`).
- Captures triggering measurement, unit, configured threshold/rule, timestamp, and source identifier.
- Enforces duplicate-alert prevention and configurable cooldown windows.
- Explicitly distinguishes project-defined/educational thresholds from official **CPCB National AQI**.

---

## 4. Scenario Management Requirements

| Scenario | Purpose | Expected Behavior |
| --- | --- | --- |
| **1. Normal Air Quality** | Clean ambient baseline | Stable low PM/gas-index values, steady temp/humidity, `Normal` status, no alert triggered |
| **2. Moderate Pollution** | Elevated conditions | Gradual rise in PM/pollution-related readings, project-defined warning category/alert when threshold crossed |
| **3. Simulated Smoke / Gas Event** | Sudden spike response | Rapid rise in MQ-135/MQ-2 broad-response signals and/or PM values, alert triggered, explicitly logged as `simulated` *(no specific gas identification claimed)* |
| **4. Hazardous Pollution Event** | Critical threshold test | Substantially elevated readings triggering `Hazardous` project-defined classification, high-priority warning, logged in alert history *(not official AQI)* |
| **5. Temperature & Humidity Variation** | Environmental dynamics | Smooth rising/falling temperature and shifting %RH reflected on Plotly graphs and stored in SQLite |

All scenarios must be **repeatable**, **configurable** (duration/interval/noise/optional seed), and **distinguishable in logs** with explicit `source_type: "simulated"` tagging.

---

## 5. Component Integration Architecture

```text
Current Mode:  Python Virtual Simulator (Scenarios 1–5, source_type: "simulated")
                         │
                         ▼
                       HTTPX (HTTP POST, JSON, timeout & retry)
                         │
                         ▼
                 FastAPI Backend  ◄──────── Future Mode: ESP32 over Wi-Fi/HTTP
                         │                                (source_type: "esp32")
                         ▼
                Pydantic Validation (types, bounds, finite checks, NULL preservation)
                         │
                         ▼
          Processing & Alert Service (thresholds, cooldowns, educational vs. official label)
                         │
                         ▼
                   SQLite Database (telemetry history, alert history, NULL preserved)
                         │
                         ▼
             Streamlit + Plotly Dashboard (HTTP REST auto-refresh, charts, CSV/TXT export)
```

---

## 6. Data Validation Requirements

- Reject malformed JSON, missing required metadata (`device_id`, `source_type`, `timestamp`), and invalid `source_type` values outside `{"simulated", "esp32"}`.
- Reject non-finite values (`NaN`, `Infinity`, `-Infinity`) and physically impossible bounds (e.g., negative PM, humidity outside `0–100 %RH`).
- Accept `null` for missing/failed sensor readings and propagate them intact as `NULL` into SQLite and `empty`/`N/A` into CSV/TXT reports.
- Enforce consistent ISO 8601 UTC timestamps.

---

## 7. Database and Visualization Requirements

- **SQLite:** Maintain separate logical entities for devices, telemetry readings, AQI/classification snapshots, and alerts; index `(device_id, timestamp)` and `source_type` for efficient range queries and clean separation of simulated vs. future hardware data.
- **Plotly & Streamlit:** Display real stored values only; clearly label units, timestamps, source type (`simulated` vs. `esp32`), and indicator classification type (educational vs. official CPCB AQI where valid).

---

## 8. Alert-Processing Requirements

- Keep evaluation logic strictly inside backend services (`backend/app/services/`).
- Record every alert with severity, triggering parameter/value/unit, rule/threshold, timestamp, and resolution status.
- Apply cooldown windows and deduplication so repeated breaches do not flood alert history or UI banners.
- Never label educational thresholds as official CPCB National AQI.

---

## 9. Configuration Requirements (Planned — No Config Files Created Yet)

| Configuration Area | Purpose | Primary Consumer(s) |
| --- | --- | --- |
| **Scenario Settings** | Active scenario, duration, noise bounds, optional seed | Python Simulator |
| **Sampling Interval** | Seconds between generated/transmitted readings | Simulator / Future ESP32 |
| **API Endpoint & Timeout** | FastAPI base URL, ingestion route, HTTP timeout/retries | Simulator / Dashboard / Future ESP32 |
| **Database Path** | SQLite file path (e.g., inside `data/runtime/`) | FastAPI Backend / DB Layer |
| **Threshold Values** | Project-defined `Normal`/`Warning`/`High`/`Hazardous` limits & cooldowns | Processing & Alert Service |
| **Dashboard Refresh Interval** | Auto-refresh period in seconds | Streamlit Dashboard |
| **Logging Level** | Verbosity (`DEBUG`/`INFO`/`WARNING`/`ERROR`) and log path | Simulator / Backend / Alert Service |

---

## 10. Deferred Implementation Decisions

- Exact Pydantic schema definitions and FastAPI route signatures (**Phase 4**).
- Exact SQLite table DDL, migrations, and retention settings (**Phase 8**).
- Exact educational threshold breakpoints and CPCB National AQI eligibility logic (**Phase 5**).
- Exact cooldown duration defaults and alert lifecycle state transitions (**Phase 6**).
- Exact Streamlit layout, Plotly figure configs, and CSV/TXT export templates (**Phases 7 & 9**).
- Optional future enhancements: MQTT, WebSocket streaming, PDF reports, TLS/auth, cloud hosting, and physical ESP32 integration.
