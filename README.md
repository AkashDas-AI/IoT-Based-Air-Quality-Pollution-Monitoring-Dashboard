# IoT-Based Air Quality & Pollution Monitoring Dashboard

**Author:** Akash Das  
**Status:** Under Development — Phase 9 (Visualization & Report Generation — Task 1 Architecture **READY FOR REVIEW**; Phase 8 Closed, `223 passed`)  
**Repository Mode:** Local Git Repository (`main` branch; not yet published to GitHub)

---

## Project Introduction

The **IoT-Based Air Quality & Pollution Monitoring Dashboard** is a modular Internet of Things (IoT) platform designed to collect environmental measurements through either physical ESP32-connected sensors or a Python virtual sensor simulator, process and validate readings through a FastAPI backend, evaluate configured pollution thresholds and alerts, store historical telemetry in SQLite, and present live insights, trends, and downloadable reports through a local Streamlit + Plotly dashboard.

> **Current Status:** Phases 1–7 are complete, and **Phase 8 (Data Logging — SQLite connection/migrations, persistent telemetry & alert lifecycle, atomic rollback/resync, restart recovery, `GET /api/v1/readings/history`, dashboard SQLite label alignment, and E2E verification) is implemented, tested (`223 passed, 15 warnings`), and READY FOR OWNER APPROVAL** — see [docs/PHASE_EIGHT_AUDIT_REPORT.md](docs/PHASE_EIGHT_AUDIT_REPORT.md). Official numeric CPCB AQI calculation, CSV/TXT report generation (Phase 9), external notifications, and physical ESP32 firmware have **not** been implemented yet.

---

## Project Objectives

- Support **two operating modes** using a single backend contract and database:
  - **Mode A – Virtual Simulation Mode:** Software-only Python simulator generating repeatable environmental scenarios without requiring physical hardware.
  - **Mode B – Physical Hardware Mode:** ESP32 microcontroller with environmental sensors transmitting readings over Wi-Fi / HTTP REST.
- Validate, process, and persist historical sensor measurements in **SQLite**.
- Evaluate configurable pollution thresholds and generate non-duplicating alerts.
- Visualize live and historical trends using **Streamlit** and **Plotly**.
- Export **CSV** and plain-text **TXT** air quality reports from actual stored readings (PDF optional future enhancement).
- Maintain accurate, auditable technical documentation inside `docs/` across all ten development phases.

---

## Planned Technology Stack

| Layer | Planned Baseline Technology |
| --- | --- |
| **Hardware** | ESP32, MQ-135, DHT22, PMS5003 (optional MQ-2, OLED, LEDs, buzzer) |
| **Firmware** | Arduino IDE, C/C++, ESP32 libraries, HTTP REST initially (MQTT optional later) |
| **Virtual Simulation** | Python HTTP simulator (Scenarios A–E) |
| **Backend** | Python, FastAPI (REST API), Pydantic |
| **Database** | SQLite (Python built-in `sqlite3`) |
| **Dashboard** | Streamlit, Plotly, Pandas (local-first; cloud hosting optional later) |
| **Testing** | Pytest, HTTPX |
| **Version Control** | Git (local `main` branch; GitHub upload scheduled for Phase 10) |

---

## High-Level Architecture

```text
Sensors (ESP32) / Python Virtual Simulator
                │
                ▼  Wi-Fi / HTTP REST
        FastAPI Backend
                │
                ▼
  Validation, Threshold & Alert Logic
                │
                ▼
         SQLite Database
                │
                ▼
   Streamlit + Plotly Dashboard
                │
                ▼
  Visualizations & CSV / TXT Reports
```

---

## Documentation

All detailed technical documentation, system architecture diagrams, hardware specifications, simulation scenarios, report requirements, Git workflow rules, execution logs, and validation reports are maintained inside `docs/`.

**Start here:** [docs/README.md](docs/README.md)
