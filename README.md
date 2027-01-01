# IoT-Based Air Quality & Pollution Monitoring Dashboard

**Author:** Akash Das  
**Status:** Phases 1–9 Complete · Dashboard Polished · Evidence Collected · Ready for Phase 10 (GitHub Publishing)  
**Test Baseline:** `243 passed, 15 warnings in 11.85s` (`0 failed`, `0 skipped`; upstream `StarletteDeprecationWarning` notices)  
**Mode:** Simulation-First (Python Virtual Sensor Simulator · Future ESP32-DevKitC V4 Reference Design)

---

## Overview & Problem Statement

Monitoring air quality in real time requires capturing heterogeneous sensor readings, validating noisy or missing data safely, classifying pollution risk honestly, persisting historical records, alerting on hazardous conditions, and exporting auditable reports.

This project implements a complete, modular, **simulation-first** IoT air-quality monitoring platform built with **FastAPI**, **SQLite (WAL)**, and a dark-themed **Streamlit + Plotly** dashboard. Because physical ESP32 hardware is not currently assembled, a **Python Virtual Sensor Simulator** produces repeatable, bounded telemetry using the exact same flat 10-field JSON contract intended for future `ESP32-DevKitC V4` hardware.

---

## System Architecture

![System Architecture](assets/images/system-architecture.png)

```text
Python Virtual Sensor Simulator (--count | --continuous)
        │  HTTP REST (POST /api/v1/readings)
        ▼
FastAPI Backend (400 non-finite JSON | 422 validation | classification | alert engine)
        │  Single atomic SQLite transaction (WAL + foreign_keys=ON)
        ▼
SQLite Database (telemetry_readings, alerts, alert_events, schema_migrations)
        │  HTTP REST (latest, recent, history, alerts, reports/csv, reports/txt)
        ▼
Streamlit + Plotly Dashboard (dark theme, zero backend.* imports)
```

---

## Key Features

- **Virtual Sensor Simulator (`simulator/`):** Repeatable models for `PMS5003` (PM1.0/PM2.5/PM10), `MQ-135` & `MQ-2` (broad-response raw 12-bit indicators), and `DHT22` (temperature & humidity) across 5 scenarios (`normal`, `moderate`, `hazardous`, `smoke_event`, `temp_humidity_variation`).
- **Strict Validation & Persistence (`backend/`):** Rejects `NaN`/`Infinity` (`400`), invalid types, out-of-bounds readings, naive/non-UTC timestamps, and PM ordering violations (`422`) before any DB write. Preserves missing measurements strictly as SQL `NULL` (never `0`).
- **Project-Defined Classification & Alert Engine:** Deterministic PM2.5/PM10 educational categories (`Good` → `Hazardous`), cooldown suppression, escalation, acknowledgement, resolution, atomic rollback resync, and restart recovery. **Official CPCB AQI is honestly reported as `UNAVAILABLE`.**
- **SQLite Persistence:** `4` tables, `9` indexes (including partial unique `idx_alerts_one_open_per_device`), idempotent forward-only migrations, WAL mode, and `PRAGMA foreign_keys = ON`.
- **Interactive Dark-Theme Dashboard (`dashboard/`):** Live backend health & freshness, 7 KPI/status cards, classification panel, active alerts + acknowledgement, resolved alert history (`ID` + `Full Alert ID`), dark-mode Plotly trend charts, and on-demand **Reports & Exports**. Strictly isolated over HTTP REST (`0` `backend.*` imports).
- **CSV & TXT Reporting:** Streaming 17-column UTF-8 CSV (formula-injection safe, `MAX_REPORT_ROWS=50,000` → HTTP `413`) and 6-section UTF-8 plain-text summary report aggregated directly in SQLite.

---

## Screenshots & Visual Evidence

> All telemetry, dashboard, alert, CSV, TXT, and database screenshots reflect **Python Virtual Sensor Simulator (`source_type: "simulated"`)** data — **not** physical ESP32 hardware output.

### Dashboard Overview & Live Measurements
![Dashboard Overview](assets/images/dashboard-overview.png)

### Alert History & Classification
![Dashboard Alert History](assets/images/dashboard-alert-history.png)

### Historical Charts & Reports Panel
![Dashboard Historical Charts](assets/images/dashboard-historical-charts.png)

### Exported CSV & Plain-Text Summary Reports
| CSV Telemetry Export | Plain-Text Summary Report |
| --- | --- |
| ![CSV Telemetry Log](assets/images/csv-telemetry-log.png) | ![TXT Summary Report](assets/images/txt-summary-report.png) |

### Planned Reference Circuit Architecture *(Not Physically Assembled)*
![Reference Circuit Diagram](assets/circuit_diagrams/circuit-diagram.png)

See [docs/PROJECT_SCREENSHOT_INVENTORY.md](docs/PROJECT_SCREENSHOT_INVENTORY.md) for the complete inventory (`12/14` verified `1920×1080` PNGs; `2` unavailable: Wokwi/Tinkercad simulation and buzzer/LED hardware demo).

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| **Virtual Simulator** | Python 3.11, HTTPX, monotonic scheduler |
| **Backend API** | FastAPI, Uvicorn, Pydantic |
| **Persistence** | SQLite (Python stdlib `sqlite3`, WAL mode, `foreign_keys=ON`) |
| **Dashboard** | Streamlit (`1.69+`, custom dark theme), Plotly |
| **Reporting** | Streaming UTF-8 CSV (`csv`), SQLite-aggregated TXT |
| **Testing** | Pytest, FastAPI `TestClient`, `httpx.MockTransport`, Streamlit `AppTest` |
| **Future Hardware (Deferred)** | `ESP32-DevKitC V4` (`ESP32-WROOM-32E-N4`), PMS5003, MQ-135, MQ-2, DHT22 |

---

## Quick Start

For full setup and configuration details, see [docs/SETUP_AND_RUN_GUIDE.md](docs/SETUP_AND_RUN_GUIDE.md).

```powershell
# 1. Start FastAPI backend
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# 2. Run virtual sensor simulator (in a second terminal)
.\.venv\Scripts\python.exe -m simulator.cli --api-url http://127.0.0.1:8000 --count 10 --interval 5 --seed 42

# 3. Launch Streamlit dashboard (in a third terminal)
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py

# 4. Run full automated test suite
.\.venv\Scripts\python.exe -m pytest tests -q
```

---

## Repository Structure

```text
├── .streamlit/config.toml    # Dark theme configuration
├── assets/                   # Screenshots & planned reference circuit diagram
├── backend/app/              # FastAPI routes, DB manager, repos, services, schemas
├── dashboard/                # Streamlit UI, Plotly charts, report panel, HTTPX client
├── simulator/                # Virtual sensor generators, scenarios, scheduler, CLI
├── tests/                    # Unit, integration & E2E tests (243 passing)
├── docs/                     # Complete public technical documentation (62 docs)
└── requirements.txt          # Python dependencies
```

---

## Key Documentation

- [Documentation Hub (`docs/README.md`)](docs/README.md)
- [Setup and Run Guide](docs/SETUP_AND_RUN_GUIDE.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Simulator & Telemetry Contract](docs/SIMULATOR_AND_DATA_CONTRACT.md)
- [API Reference](docs/API_REFERENCE.md)
- [SQLite Database Architecture](docs/SQLITE_DATABASE_ARCHITECTURE.md)
- [AQI & Alert Engine](docs/AQI_AND_ALERT_ENGINE.md)
- [Report Generation Architecture](docs/REPORT_GENERATION_ARCHITECTURE.md)
- [Complete Circuit Architecture (Planned Reference Design)](docs/COMPLETE_CIRCUIT_ARCHITECTURE.md)
- [Phase 8 Final Audit Report](docs/archive/audits/PHASE_EIGHT_AUDIT_REPORT.md) & [Phase 9 Final Audit Report](docs/archive/audits/PHASE_NINE_AUDIT_REPORT.md)
- [Screenshot Evidence Inventory](docs/PROJECT_SCREENSHOT_INVENTORY.md)

---

## Known Limitations & Future Roadmap

- **Simulation-first:** Physical ESP32 firmware, Arduino IDE/board core, buzzer/LED indicators, and Wokwi simulation are **deferred**.
- **Sensor & AQI honesty:** `MQ-135` / `MQ-2` are uncalibrated broad-response indicators (not ppm/CO₂). Project-defined PM2.5/PM10 categories are educational only; **official CPCB AQI remains `UNAVAILABLE`**.
- **Dashboard device dropdown:** Derived from fetched `recent`/`latest` payloads (no `/api/v1/devices` list endpoint yet).
- **Historical filtering field:** Range queries filter on server-normalized `received_at` (inclusive UTC), distinct from `sensor_timestamp`.
- **Future upgrades:** Physical ESP32 integration, MQTT ingestion, WebSocket push, external alert notifications, optional PDF reports, cloud deployment, and GitHub publishing (**Phase 10**).

---

*Built and documented by **Akash Das**.*
