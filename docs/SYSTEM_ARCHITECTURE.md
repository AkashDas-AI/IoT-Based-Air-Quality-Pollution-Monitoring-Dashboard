# System Architecture

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Implemented and Verified** (Phases 1–9 Completed and Approved; Physical ESP32 Deferred)
- **Last Updated:** 2027-01-01

---

## Architectural Overview

The platform follows a layered, simulation-first IoT architecture separating data acquisition, HTTP REST transport, FastAPI processing, SQLite persistence, report generation, and Streamlit + Plotly visualization.

```mermaid
flowchart LR
    Sim["Python Virtual Simulator\n(source_type: simulated)"] -->|"HTTP REST POST\n/api/v1/readings (202)"| API["FastAPI Backend"]
    ESP["Future ESP32-DevKitC V4\n(Deferred; esp32)"] -.->|"Same JSON Contract"| API
    API --> Val["Validation & PM Classifier\n& Alert Engine"]
    Val -->|"Atomic SQL Txn\n(WAL + FK + RLock)"| DB["SQLite Database\n4 tables, 9 indexes"]
    DB --> RPT["CSV (17-col) & TXT (6-sec)\nReport Generator"]
    API <-->|"HTTP REST\n(0 backend.* imports)"| UI["Streamlit + Plotly\nDark-Theme Dashboard"]
```

---

## Implemented Module Map

| Layer / Directory | Key Modules | Responsibility |
| --- | --- | --- |
| **Virtual Simulator (`simulator/`)** | `config.py`, `sensors.py`, `scenarios/profiles.py`, `assembler.py`, `validation.py`, `scheduler.py`, `transport.py`, `runner.py`, `cli.py` | 4 virtual sensors, 5 scenarios, monotonic scheduler, flat 10-field JSON, HTTPX transport |
| **Backend Core (`backend/app/core/`)** | `config.py`, `thresholds.py`, `alert_config.py` | Env settings (`DATABASE_PATH`, `MAX_REPORT_ROWS`), immutable PM bands, alert defaults |
| **Database (`backend/app/db/`)** | `database.py`, `migrations.py`, `telemetry_repository.py`, `alert_repository.py` | `DatabaseManager`, WAL/FK PRAGMAs, idempotent migrations, parameterized SQL CRUD & aggregations |
| **Services (`backend/app/services/`)** | `ingestion.py`, `pollution_classifier.py`, `aqi_readiness.py`, `alert_engine.py`, `report_generator.py` | Validation bridge, educational PM classifier, CPCB readiness check, alert lifecycle, CSV/TXT reports |
| **REST API (`backend/app/api/`, `schemas/`)** | `routes.py`, `telemetry.py`, `alerts.py`, `main.py` | 10 live `/api/v1/*` routes, `lifespan` startup/restore, centralized `400`/`404`/`409`/`413`/`422`/`500` errors |
| **Dashboard (`dashboard/`)** | `app.py`, `config.py`, `services/api_client.py`, `utils/formatting.py`, `components/{status_panel,metric_cards,pollution_panel,alert_panel,charts,report_panel}.py` | Dark-theme UI (`.streamlit/config.toml`), KPIs, alerts + ack, Plotly charts, CSV/TXT downloads |

---

## Key Architectural Decisions & Deferred Alternatives

| Decision Area | Current Implemented Choice | Deferred Alternative |
| --- | --- | --- |
| Data Source | Python Virtual Sensor Simulator (`simulated`) | Physical `ESP32-DevKitC V4` (`esp32`) |
| Transport | HTTP REST (`POST /api/v1/readings` → **`202 Accepted`**) | MQTT broker, WebSocket push |
| Backend | FastAPI + Uvicorn + Pydantic | Multi-worker deployment |
| Persistence | Stdlib `sqlite3` (WAL, `foreign_keys=ON`) | PostgreSQL / TimescaleDB |
| Frontend | Local Streamlit + Plotly (periodic auto-refresh) | Cloud hosting / React SPA |
| Reports | Streaming UTF-8 CSV + SQLite-aggregated TXT | Optional PDF export |
| Version Control | Local Git (`main`, `0` remotes) | GitHub upload (**Phase 10**) |
