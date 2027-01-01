# Controller and Communication Architecture

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 2 – Task 3 (Controller & Communication Selection)
- **Status:** READY FOR REVIEW (Simulation-First; No Code or Firmware Implemented Yet)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the selected controller architecture, communication protocols, shared JSON telemetry contract requirements, and backend ingestion path for the **IoT-Based Air Quality & Pollution Monitoring Dashboard**.

- **In Scope:** Selection and rationale for the current Python virtual simulator, planned future ESP32 microcontroller family, HTTP REST / Wi-Fi transport, alternative protocol evaluation (MQTT, WebSocket), shared telemetry contract requirements, and reliability/security design considerations.
- **Out of Scope:** Implementing application code, FastAPI endpoints, Pydantic schemas, Python simulator code, ESP32 firmware, GPIO pin assignments, or physical circuit wiring (**Phases 3–4+**).

---

## 2. Current Controller / Data Source: Python Virtual Simulator

> **Operating Mode Clarification:** The Python virtual sensor simulator is the **current software-based data source**, **not** a physical microcontroller.

| Evaluation Dimension | Assessment |
| --- | --- |
| **Runtime Compatibility** | Runs natively in the verified **Python 3.11.0** project-local `.venv/` environment (Phase 1). |
| **Realistic Sensor Output** | Capable of modeling normal baselines, gradual trends, noise, warm-up flags, missing/null reads, and pollution spikes for PMS5003, MQ-135, MQ-2, and DHT22 equivalents. |
| **Scenario Control** | Supports repeatable activation of **Scenarios A–E** (`Normal`, `Moderate`, `Smoke/Gas Leakage`, `Hazardous`, `Temperature & Humidity Variation`). |
| **HTTP Communication** | Uses installed `httpx 0.29.0` to submit structured JSON telemetry over **HTTP POST** to the local FastAPI backend. |
| **Error Handling & Retry** | Supports explicit request timeouts, HTTP status validation, bounded retry/backoff on transient failures, and local console/log error reporting without crashing. |
| **Contract Parity** | Emits the exact same JSON telemetry structure planned for future ESP32 hardware, tagged explicitly with `source_type: "simulated"`. |

**Selection Decision:** **Selected as the primary current data source** under the simulation-first development strategy.

---

## 3. Future Physical Controller Selection: ESP32 Baseline Family

> **Deferral Notice:** Physical hardware, Arduino IDE, and ESP32 board-core installation are **deferred** and are **not** required for the current simulation-first implementation.

**Recommended Baseline Family:** **ESP32-WROOM-32 / classic ESP32 DevKit family** *(exact board revision/variant remains deferred until hardware procurement and Phase 3)*.

| Criterion | Evaluation for ESP32 Baseline Family |
| --- | --- |
| **Wi-Fi Connectivity** | Integrated 2.4 GHz Wi-Fi (802.11 b/g/n) for direct local-network HTTP POST to FastAPI. |
| **UART Support (PMS5003)** | Multiple hardware UART peripherals supporting 3.3V TTL serial (9600 bps, 8N1) for PMS5003. |
| **ADC Capability (MQ-135 / MQ-2)** | Integrated 12-bit SAR ADC; **ADC1** channels must be used when Wi-Fi is active because ADC2 conflicts with the Wi-Fi driver. |
| **Digital GPIO (DHT22)** | Supports DHT22 single-bus digital timing protocol on 3.3V GPIO (respect ≥ 2 s sampling interval). |
| **Logic Voltage Safety** | **ESP32 GPIO operates at 3.3V logic and is NOT 5V tolerant.** MQ breakout outputs vary by vendor and **must be verified and voltage-conditioned** before connecting to any ESP32 ADC pin. |
| **Power Supply Requirements** | Typically powered via 5V USB / regulated 5V rail; future build must size regulated 5V supply for Wi-Fi peak bursts, PMS5003 fan (≤ 100 mA), and MQ heater loads (~170 mA each). |
| **Availability & Docs** | Widely available, well-documented by Espressif, strong community support for Arduino-framework and PlatformIO workflows. |
| **Unresolved Variant Note** | Exact board variant (e.g., ESP32 DevKitC / DevKit V1 / ESP32-S3) and ADC attenuation/calibration configuration remain **future decisions** before physical wiring (Phase 3). Exact GPIO pins are **not** finalized here. |

---

## 4. Communication Protocol Selection: HTTP REST

**Selected Baseline Protocol:** **HTTP REST (JSON over HTTP)**

| Aspect | Baseline Design Requirement |
| --- | --- |
| **Why Selected** | Stateless, human-readable, easy to inspect/debug, native support in FastAPI (`POST`/`GET`), `httpx`, and ESP32 Arduino HTTP client libraries; zero external broker required. |
| **Request Format** | `POST` with `Content-Type: application/json` carrying the shared telemetry payload. |
| **Response & Error Handling** | Standard HTTP status codes (`200`/`201` accepted, `400`/`422` validation failure, `5xx` server error) with structured JSON error details. |
| **Timeouts** | Both simulator and future ESP32 client must enforce bounded connect/read timeouts so a stalled backend cannot hang the loop. |
| **Connection Failure & Retry** | Bounded retry with backoff for transient network errors; log dropped/failed packets clearly instead of silently discarding them. |
| **Device Identification** | Include `device_id` and `source_type` (`"simulated"` or `"esp32"`) inside every payload. |

---

## 5. Wi-Fi Communication Requirements (Future Hardware Mode)

- **Network Transport:** ESP32 connects to the local 2.4 GHz Wi-Fi network hosting the FastAPI backend server (local-network / local-first architecture — **not** cloud-hosted).
- **Network Availability:** Firmware must detect Wi-Fi disconnects, attempt controlled reconnection, and handle unreachable FastAPI endpoints without corrupting sensor state.
- **Credential Management:** Wi-Fi SSID, password, and backend base URL must be kept out of committed source control (use untracked local config/header or environment variables).
- **Security Note:** Initial local development uses plain HTTP on a trusted LAN. TLS/HTTPS and device token authentication are **future requirements** and are **not implemented yet**.

---

## 6. Alternatives Considered (Deferred Future Enhancements)

| Protocol | Why Evaluated | Why Deferred from Initial Baseline |
| --- | --- | --- |
| **MQTT** | Lightweight pub/sub messaging common in multi-node IoT deployments | Adds an external broker dependency and operational complexity unnecessary for a single-node/local simulation-first baseline. May be added as a future enhancement. |
| **WebSocket** | Full-duplex real-time push to browser dashboards | Unnecessary for the initial HTTP REST + Streamlit periodic auto-refresh architecture. May be considered as an optional future enhancement. |

Neither MQTT nor WebSocket is introduced into the current implementation.

---

## 7. Shared JSON Telemetry Contract Requirements

> **Design Requirement Only:** No Pydantic schemas or FastAPI endpoint code are finalized here (deferred to Phase 4+).

Every telemetry message from either the **Python simulator** or **future ESP32** must adhere to the same logical contract:

| Field | Required / Optional | Type | Unit / Format | Nullable? | Validation & Accuracy Rule |
| --- | --- | --- | --- | --- | --- |
| `device_id` | Required | String | Identifier (e.g., `sim-node-alpha`) | No | Non-empty unique source ID |
| `source_type` | Required | Enum string | `"simulated"` or `"esp32"` | No | Strictly separates virtual vs. physical data across DB, UI, and reports |
| `timestamp` | Required | String | ISO 8601 UTC (`...Z`) | No | Consistent timezone; backend records receipt timestamp separately if needed |
| `pm1_0` | Optional / Nullable | Number | µg/m³ | Yes (`null`) | Non-negative; PMS5003 estimate |
| `pm2_5` | Optional / Nullable | Number | µg/m³ | Yes (`null`) | Non-negative; PMS5003 estimate |
| `pm10` | Optional / Nullable | Number | µg/m³ | Yes (`null`) | Non-negative; PMS5003 estimate |
| `mq135_signal` | Optional / Nullable | Number | Broad-response indicator / raw-equiv | Yes (`null`) | **Never** treat as calibrated ppm or CO₂; explicitly labeled |
| `mq2_signal` | Optional / Nullable | Number | Broad-response indicator / raw-equiv | Yes (`null`) | **Never** treat as calibrated ppm or specific gas ID; explicitly labeled |
| `temperature` | Optional / Nullable | Number | °C | Yes (`null`) | Plausible ambient bounds; DHT22 measurement |
| `humidity` | Optional / Nullable | Number | %RH | Yes (`null`) | 0–100 %RH bounds (note DHT22 normal working scope 0–80% RH) |

### Validation & Missing-Data Rules
- Missing, timed-out, malformed, or out-of-range measurements must remain **`null` / `NULL`** — **never** silently converted to `0`.
- Both simulator and future ESP32 must use identical field names and unit conventions so backend processing, SQLite persistence, alert rules, dashboard views, and CSV/TXT reports share one unified pipeline.
- *Naming consistency note:* Earlier baseline docs referenced generic `source_type: "hardware"`; this contract specifies `"esp32"` as the concrete physical-node value alongside `"simulated"` (to be finalized in Phase 4 schemas).

---

## 8. Backend Ingestion Architecture

Both operating modes flow through the **exact same FastAPI ingestion path**:

```text
Current Mode:  Python Virtual Simulator  (source_type: "simulated") ──┐
                                                                      ├──► HTTP POST (JSON)
Future Mode:   ESP32 Sensor Node         (source_type: "esp32")     ──┘
                                                                              │
                                                                              ▼
                                                               FastAPI Ingestion Endpoint
                                                                              │
                                                                              ▼
                                                                   Request Validation
                                                                              │
                                                                              ▼
                                                            Processing & Alert Evaluation
                                                                              │
                                                                              ▼
                                                                      SQLite Storage
                                                                              │
                                                                              ▼
                                                              Streamlit + Plotly Dashboard
```

- **Current Mode (Active Focus):** Local simulation-first workflow; zero physical hardware required.
- **Future Mode (Deferred):** Physical ESP32 sends JSON over Wi-Fi to the same FastAPI endpoint, database, alert engine, and dashboard.

---

## 9. Reliability and Security Considerations

- **No Premature Security Claims:** Authentication (e.g., API keys/tokens) and transport encryption (HTTPS/TLS) are **planned future enhancements** — neither is currently implemented.
- **Local-First Scope:** The initial architecture operates on `localhost` / a trusted local network; it is **not** cloud-hosted.
- **Secret Hygiene:** Wi-Fi credentials, future device tokens, and environment config belong in untracked `.env` or local headers, never committed to Git.
- **Input Validation:** Backend must reject malformed JSON, invalid `source_type` values, non-finite numbers (`NaN`/`Inf`), and impossible sensor bounds.
- **Resilience:** Bounded HTTP timeouts, retry/backoff logging, and graceful handling of unavailable backend/database services.

---

## 10. Selection Decisions and Deferred Items

| Area | Selected Decision | Status |
| --- | --- | --- |
| **Current Data Source** | Python virtual sensor simulator (`httpx`) | Selected (Task 3) |
| **Future Microcontroller** | ESP32 baseline family (classic ESP32 / ESP32-WROOM-32 DevKit) | Selected as baseline family; exact variant deferred |
| **Primary Transport** | HTTP REST (JSON over HTTP POST) | Selected (Task 3) |
| **Future Hardware Network** | Local 2.4 GHz Wi-Fi | Planned (deferred hardware) |
| **Alternatives (MQTT / WS)** | Deferred optional future enhancements | Not in initial baseline |
| **Exact GPIO Pins & Wiring** | Proposed in Phase 3 ([COMPLETE_CIRCUIT_ARCHITECTURE.md](../../COMPLETE_CIRCUIT_ARCHITECTURE.md)) | Pending physical bench verification |
| **Exact Pydantic Schemas & Endpoints** | Deferred to **Phase 4** | Not started |
| **Auth / TLS / Cloud Hosting** | Deferred future enhancements | Not implemented |

---

## 11. Technical References

| Topic | Organization / Title | URL |
| --- | --- | --- |
| **ESP32 Technical Overview** | Espressif Systems — *ESP32 Series Datasheet & Technical Reference* | https://www.espressif.com/ |
| **HTTP Semantics** | IETF — *RFC 9110: HTTP Semantics* | https://datatracker.ietf.org/doc/html/rfc9110 |
| **JSON Data Format** | IETF — *RFC 8259: The JavaScript Object Notation (JSON) Data Interchange Format* | https://datatracker.ietf.org/doc/html/rfc8259 |
| **FastAPI Framework** | FastAPI Official Documentation | https://fastapi.tiangolo.com/ |
| **HTTPX Client** | HTTPX Official Documentation | https://www.python-httpx.org/ |
| **SQLite Engine** | SQLite Official Documentation | https://www.sqlite.org/ |
| **Streamlit & Plotly** | Streamlit / Plotly Official Documentation | https://docs.streamlit.io/ , https://plotly.com/python/ |
