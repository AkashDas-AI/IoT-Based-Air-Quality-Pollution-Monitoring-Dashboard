# Project Overview

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Phases 1–9 Completed and Approved** · Phase 10 Not Authorized / Not Started
- **Test Baseline:** `243 passed, 15 warnings in 11.85s` (`0 failed`, `0 skipped`; upstream `StarletteDeprecationWarning` notices)
- **Last Updated:** 2027-01-01

---

## Summary

The **IoT-Based Air Quality & Pollution Monitoring Dashboard** is a modular, simulation-first Internet of Things platform built to simulate, ingest, validate, classify, alert on, persist, visualize, and export air quality and pollution telemetry.

- **Current Implemented Version (Simulation-First):** `Python Virtual Sensor Simulator → HTTP REST → FastAPI Backend → Validation & Classification & Alert Engine → SQLite (WAL) → Streamlit + Plotly Dashboard & CSV/TXT Reports`.
- **Deferred Future Version (Physical Hardware):** Optional `ESP32-DevKitC V4` microcontroller (`ESP32-WROOM-32E-N4`) with `PMS5003`, `MQ-135`, `MQ-2`, and `DHT22` sensors sharing the exact same flat 10-field JSON REST contract (`source_type: "esp32"`). Physical wiring, firmware flashing, and Serial Monitor testing have **not** been performed.

---

## Core Objectives

- Model environmental measurements (`PM1.0`, `PM2.5`, `PM10`, broad-response gas indicators, temperature, relative humidity) across 5 repeatable simulation scenarios.
- Validate, classify (project-defined educational PM2.5/PM10 bands), and persist telemetry and alert history in **SQLite** with `NULL` preservation.
- Provide non-duplicating alert lifecycle management (suppression, escalation, acknowledgement, resolution, restart recovery).
- Expose documented **FastAPI `/api/v1/*`** HTTP REST APIs and consume them from a decoupled dark-theme **Streamlit + Plotly** dashboard (`0` `backend.*` imports).
- Export deterministic, UTF-8 **CSV** (17 columns, formula-injection safe) and **TXT** (6 sections, SQLite-aggregated) reports.
- Maintain accurate, auditable public technical documentation inside `docs/` with historical phase records preserved in `docs/archive/`.

---

## Mandatory Engineering & Accuracy Rules

*(Consolidated from `PROJECT_CONTEXT.md`.)*

- **Simulation-First Distinction:** Simulator telemetry carries `source_type: "simulated"` and must **never** be presented as physical ESP32 Serial Monitor output.
- **Sensor Accuracy:** `MQ-135` and `MQ-2` are broad-response gas sensors; raw ADC/signal values must **never** be reported as calibrated ppm or selective CO₂ measurements. `DHT22` measures temperature (°C) and relative humidity (%RH). `PMS5003` provides optical particulate estimates (`PM1.0`, `PM2.5`, `PM10`).
- **Electrical Safety:** ESP32 GPIO is **3.3 V logic and NOT 5 V tolerant**. Verify breakout outputs, apply voltage conditioning, size external regulated power properly, and share a common `GND`.
- **AQI Accuracy:** Official **CPCB National AQI** requires multi-pollutant averaged windows (`≥ 16 h` per sub-index, `≥ 3` qualifying pollutants including PM2.5 or PM10). Because current telemetry consists of instantaneous readings, official CPCB AQI is reported strictly as **`UNAVAILABLE`**. Project-defined PM classifications are explicitly labeled **educational**.
- **Missing-Data Honesty:** Missing sensor measurements remain JSON `null` → SQL `NULL` → CSV `""` → TXT `N/A` → Dashboard `N/A` (never coerced to `0`).
- **No ML Claims:** This is an IoT monitoring application — no machine-learning models, training datasets, or ML accuracy metrics are implemented or claimed.
- **Authorship:** Always attribute the project to **Akash Das**.

---

## Ten-Phase Development Roadmap

| Phase | Phase Name | Scope Summary | Status |
| --- | --- | --- | --- |
| Phase 1 | Environment Setup | Python `3.11`, `.venv`, baseline dependencies, SQLite, VS Code, local Git repo, directory structure (Arduino/ESP32 deferred) | **Completed and Approved** |
| Phase 2 | Sensor and Component Selection | Selection criteria, PMS5003/MQ-135/MQ-2/DHT22 specs, HTTP REST, unified JSON contract | **Completed and Approved** (`archive/audits/PHASE_TWO_AUDIT_REPORT.md`) |
| Phase 3 | Circuit Design and Simulation | `ESP32-DevKitC V4` reference design, GPIO mapping, `5V/2A` power budget, conditional dividers, `T01–T11` strategy *(physical hardware deferred)* | **Completed and Approved** *(with hardware limitations)* |
| Phase 4 | Sensor Data Reading | Virtual simulator, validation, monotonic scheduler, HTTPX transport, FastAPI `v1` health/ingestion | **Completed and Approved** (`archive/audits/PHASE_FOUR_AUDIT_REPORT.md`) |
| Phase 5 | AQI and Pollution Threshold Logic | Project-defined PM2.5/PM10 thresholds, deterministic classifier, official CPCB AQI readiness evaluator | **Completed and Approved** (`archive/audits/PHASE_FIVE_AUDIT_REPORT.md`) |
| Phase 6 | Alert Generation | Alert lifecycle engine, deduplication/cooldown, FastAPI `lifespan` integration, `/api/v1/alerts*` endpoints | **Completed and Approved** (`archive/audits/PHASE_SIX_AUDIT_REPORT.md`) |
| Phase 7 | Dashboard Integration | Telemetry query APIs, `dashboard/` HTTPX client, Streamlit overview, 7 KPIs, pollution panel, alerts + ack, Plotly charts | **Completed and Approved** (`archive/audits/PHASE_SEVEN_AUDIT_REPORT.md`) |
| Phase 8 | Data Logging | SQLite `DatabaseManager`, WAL/FK, idempotent migrations, persistent telemetry & alert lifecycle, restart recovery, `/readings/history` | **Completed and Approved** (`archive/audits/PHASE_EIGHT_AUDIT_REPORT.md`) |
| Phase 9 | Visualization and Report Generation | Streaming 17-col UTF-8 CSV & 6-sec UTF-8 TXT reports, `/api/v1/reports/*` download endpoints, Streamlit `Reports & Exports`, E2E verification | **Completed and Approved** (`archive/audits/PHASE_NINE_AUDIT_REPORT.md`) |
| Phase 10 | GitHub Upload and Publishing | Remote setup, final GitHub push, public repository verification | **Not Authorized / Not Started** |

*Pre-Phase 10 additions completed and committed:* Dark-theme dashboard visual polishing (`6b796ce`), `12/14` verified screenshot assets (`45b911c`, `1be818f`, `c00c50a`), public `SETUP_AND_RUN_GUIDE.md` & Git-ignored private interview notes (`bd5fff8`), and final documentation consolidation.
