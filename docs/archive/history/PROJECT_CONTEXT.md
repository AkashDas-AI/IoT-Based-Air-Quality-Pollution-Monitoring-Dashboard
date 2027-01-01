# Project Context

- **Project Title:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Project Author:** Akash Das
- **Category:** Internet of Things (IoT), Environmental Monitoring, Embedded Systems, Python Development, Data Analytics, and Dashboard Development
- **Current Phase:** Phase 7 – Dashboard Integration (**READY FOR OWNER APPROVAL**; Phase 8 Not Started)
- **Last Updated:** 2027-01-01

---

## Project Objective

Develop an end-to-end IoT-based air quality and pollution monitoring system that collects environmental measurements through physical ESP32-connected sensors or a Python virtual sensor simulator, processes measurements through a FastAPI backend, evaluates configured pollution thresholds, generates alerts, stores historical readings in SQLite, and presents live insights, trends, and downloadable reports through a Streamlit and Plotly dashboard.

---

## Mandatory Ten-Phase Roadmap

1. **Phase 1 – Environment Setup:** Python 3.11, `.venv`, baseline dependencies, SQLite support, VS Code, Git/local repo, directory structure, and verification. *(Completed – **READY FOR REVIEW** under simulation-first policy; Arduino IDE & ESP32 deferred to future physical version)*
2. **Phase 2 – Sensor and Component Selection:** Selection criteria, PMS5003/MQ-135/MQ-2/DHT22 specs, Python simulator & future ESP32 family, HTTP REST/JSON contract, software components, and Task 6 comprehensive audit. *(Audited — see `PHASE_TWO_AUDIT_REPORT.md`)*
3. **Phase 3 – Circuit Design and Simulation:** `ESP32-DevKitC V4` (`ESP32-WROOM-32E-N4`) selection, GPIO mapping (`16/17/34/35/23`), `5V/2A` power architecture, complete circuit diagrams, simulation/verification strategy, and Task 6 audit. *(Closed / Approved — see `PHASE_THREE_AUDIT_REPORT.md`)*
4. **Phase 4 – Sensor Data Reading:** Virtual sensor acquisition, validation, monotonic interval scheduler, HTTPX transport, FastAPI `v1` health/ingestion (`persisted: false`), scenario tests (`62 passed`), and Task 6 audit. *(Closed / Approved — see `PHASE_FOUR_AUDIT_REPORT.md`)*
5. **Phase 5 – AQI and Pollution Threshold Logic:** Project-defined PM2.5/PM10 classification engine, immutable thresholds, official CPCB AQI data-readiness evaluator (no numeric AQI calculated), FastAPI integration, E2E validation (`132 passed`), and Task 6 audit. *(Closed / Approved — see `PHASE_FIVE_AUDIT_REPORT.md`)*
6. **Phase 6 – Alert Generation:** Project-defined alert rules, in-memory thread-safe alert engine, deduplication/cooldown, escalation/de-escalation/acknowledgement/recovery, FastAPI `lifespan` integration & `/api/v1/alerts` APIs, validation (`167 passed`), and Task 5 audit. *(Closed / Approved — see `PHASE_SIX_AUDIT_REPORT.md`)*
7. **Phase 7 – Dashboard Integration:** In-memory `/readings/{latest,recent}` APIs, backend-independent `dashboard/` HTTPX client/formatters, Streamlit overview, 7 KPI cards, pollution panel, alert panel + acknowledgement, retained in-memory Plotly charts, live E2E verification (`203 passed`), and Task 7 audit. *(**READY FOR OWNER APPROVAL** — see `PHASE_SEVEN_AUDIT_REPORT.md`; Phase 8 Not Started)*
8. **Phase 8 – Data Logging:** SQLite database, schema, timestamps, device ID, historical readings, alert history, validation and integrity. *(Not Started)*
9. **Phase 9 – Visualization and Report Generation:** Plotly charts, historical trends, min/max/avg statistics, CSV export, daily summaries, optional PDF reports. *(Not Started)*
10. **Phase 10 – GitHub Upload:** Repository organization, Git history, README, architecture/circuit diagrams, screenshots, installation/simulation/testing docs, final presentation. *(Not Started)*

---

## Locked Baseline Technology Stack

| Layer | Baseline Technology | Status |
| --- | --- | --- |
| **Hardware** | ESP32, MQ-135, DHT22, PMS5003, optional MQ-2, optional OLED/LEDs/buzzer | Planned |
| **Firmware** | Arduino IDE, C/C++, ESP32 libraries, HTTP initially (MQTT optional later) | Planned |
| **Virtual Simulation** | Python synthetic time-varying sensor simulator via HTTP API | Planned |
| **Backend** | Python, FastAPI REST API, input validation, data processing | Planned |
| **Database** | SQLite | Planned |
| **Dashboard** | Streamlit, Plotly | Planned |
| **Version Control** | Git, GitHub | Planned |

---

## Operating Modes & Development Strategy

- **Current Version (Primary — Simulation-First):** Software-only workflow prioritizing `Python Virtual Sensor Simulator → HTTP REST → FastAPI Backend → SQLite → Streamlit + Plotly Dashboard`. Supports repeatable Scenarios A–E using the shared data contract intended for future hardware integration.
- **Future Version (Deferred — Optional Hardware):** ESP32 microcontroller and physical environmental sensors (MQ-135, DHT22, PMS5003, optional MQ-2/OLED/LEDs/buzzer) transmitting via Wi-Fi/HTTP to the **same** backend API, database, and dashboard. Arduino IDE installation, ESP32 board-core installation, physical sensor integration, firmware development, and physical Serial Monitor testing are deferred and do **not** block Phase 1.

---

## Mandatory Engineering & Accuracy Rules

- **Sensor Accuracy:** MQ-135 and MQ-2 are broad-response gas sensors; raw ADC values must **never** be reported as calibrated ppm without a validated calibration method. DHT22 measures temperature and relative humidity. PMS5003 estimates PM1.0, PM2.5, and PM10. Document warm-up and calibration limits.
- **Electrical Safety:** ESP32 GPIO is **3.3V logic and not 5V tolerant**. Verify sensor outputs, apply voltage scaling where needed, size power rails properly, and share common ground.
- **AQI Accuracy:** Follow CPCB National AQI methodology when computing official Indian AQI. Never invent official AQI values or compute official AQI from MQ ADC values. Clearly distinguish educational threshold classifications from official AQI.
- **Honest Status:** Never claim planned features are implemented or physical sensors are tested when only documentation or simulation exists.
- **Continuity & Documentation:** Keep all technical documentation inside `docs/`, maintain `docs/README.md` and `docs/DOCUMENTATION_INDEX.md`, attribute authorship to **Akash Das**, and wait for explicit approval before starting each phase.

---

## Current Execution Boundary

- **Completed:** Phases 1–6 closed/approved; Phase 7 Tasks 1–7 implemented, validated (`203 passed, 15 upstream warnings`), and audited (**READY FOR OWNER APPROVAL**).
- **Not Authorized Yet:** Phase 8 (Data Logging / SQLite persistence) and any external notifications, official numeric AQI calculation, report exports, or ESP32 firmware implementation.
- **Code Status:** `simulator/`, `backend/` (ingestion, classification, readiness, alert engine, in-memory telemetry store), and `dashboard/` (Streamlit + Plotly UI) exist and are tested; no SQLite persistence, external notifications, or ESP32 firmware exists yet.
