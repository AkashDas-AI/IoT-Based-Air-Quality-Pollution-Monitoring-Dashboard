# Project Overview

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 7 – READY FOR OWNER APPROVAL (Simulation-First Policy; Phase 8 Not Started)
- **Last Updated:** 2027-01-01

---

## Summary

The **IoT-Based Air Quality & Pollution Monitoring Dashboard** is an end-to-end Internet of Things platform designed to collect, simulate, ingest, store, analyze, and visualize real-time air quality and pollution telemetry.

- **Current Version (Simulation-First):** Complete software-based monitoring simulation prioritizing `Python Virtual Sensor Simulator → HTTP REST → FastAPI Backend → SQLite → Streamlit + Plotly Dashboard`.
- **Future Version (Deferred):** Optional physical ESP32 microcontroller and sensor integration (Arduino IDE, ESP32 board core, firmware, physical wiring, and Serial Monitor testing) sharing the exact same backend data contract. All hardware and sensor docs are preserved for that future phase.

---

## Core Objectives

- Acquire environmental measurements (particulate matter, gases, temperature, humidity) from ESP32-connected sensors and support a virtual sensor simulator for hardware-free development and testing.
- Normalize, validate, log, and persist time-series sensor telemetry in a structured database.
- Compute Air Quality Index (AQI) values and evaluate configurable pollution threshold rules.
- Generate, deduplicate, track, and surface real-time pollution alerts and sensor fault notifications.
- Expose well-documented FastAPI HTTP REST APIs connecting edge nodes, simulators, and the local Streamlit + Plotly dashboard (cloud deployment optional in the future; no mandatory ThingSpeak/Blynk dependency).
- Support repeatable virtual simulation scenarios (Normal, Moderate Pollution, Smoke/Gas Leakage, Hazardous Pollution, and Temperature/Humidity Variation).
- Provide clear Plotly visualizations, historical trend views, and exportable **CSV** and plain-text **TXT** air quality reports (PDF optional).
- Maintain complete, auditable technical documentation inside `docs/` across all ten development phases.

---

## Project Scope

### In Scope
- ESP32 firmware architecture, circuit design, GPIO pin mapping, and sensor calibration documentation.
- Virtual sensor simulation for development, threshold verification, and load testing.
- Backend APIs, telemetry ingestion pipeline, data logging, AQI calculation, and alert engine.
- Database schema, indexing, and historical retention design.
- Frontend monitoring dashboard, live telemetry integration, charts, and report generation.
- Execution logs, testing/validation reports, debugging records, and known issues tracking.

### Current Baseline
- Phases 1–6 are complete/closed under the simulation-first policy (`.venv/`, dependencies, modular project structure, virtual simulator, validation, scheduler, HTTPX transport, FastAPI `v1` health/ingestion, PM2.5/PM10 classification, official AQI readiness, and in-memory alert engine/APIs).
- Phase 7 (Dashboard Integration — in-memory `/readings/{latest,recent}` APIs, `dashboard/` client/formatters, Streamlit overview, 7 KPI cards, pollution panel, alert panel + acknowledgement, retained in-memory Plotly charts, live E2E verification, and Task 7 audit) is implemented, tested (`203 passed, 15 upstream warnings`), and **READY FOR OWNER APPROVAL**.
- SQLite persistence (Phase 8), official numeric AQI calculation, external notifications, report exports, and physical ESP32 firmware have **not** been implemented yet.

---

## Ten-Phase Development Roadmap

| Phase | Phase Name | Scope Summary | Status |
| --- | --- | --- | --- |
| Phase 1 | Environment Setup | Python 3.11, `.venv`, baseline dependencies, SQLite, VS Code, Git/local repo, directory structure, verification (Arduino/ESP32 deferred) | READY FOR REVIEW |
| Phase 2 | Sensor and Component Selection | Selection criteria, PMS5003/MQ-135/MQ-2/DHT22 specs, controller/HTTP REST, software components, unified JSON contract, Task 6 audit | Audited (`PHASE_TWO_AUDIT_REPORT.md`) |
| Phase 3 | Circuit Design and Simulation | `ESP32-DevKitC V4` selection, GPIO mapping, `5V/2A` power architecture, complete circuit diagrams, simulation/verification strategy, Task 6 audit | Closed / Approved (`PHASE_THREE_AUDIT_REPORT.md`) |
| Phase 4 | Sensor Data Reading | Virtual sensor simulator, validation, monotonic scheduler, HTTPX transport, FastAPI `v1` health/ingestion (`persisted: false`), scenario tests (`62 passed`), Task 6 audit | Closed / Approved (`PHASE_FOUR_AUDIT_REPORT.md`) |
| Phase 5 | AQI and Pollution Threshold Logic | Project-defined PM2.5/PM10 thresholds, deterministic classifier, official CPCB AQI readiness evaluator (no numeric AQI), FastAPI integration, E2E validation (`132 passed`), Task 6 audit | Closed / Approved (`PHASE_FIVE_AUDIT_REPORT.md`) |
| Phase 6 | Alert Generation | In-memory alert engine, lifecycle, deduplication/cooldown, FastAPI `lifespan` integration, `/api/v1/alerts` endpoints, E2E validation (`167 passed`), Task 5 audit | Closed / Approved (`PHASE_SIX_AUDIT_REPORT.md`) |
| Phase 7 | Dashboard Integration | In-memory `/readings/{latest,recent}` APIs, `dashboard/` client/formatters, Streamlit overview, 7 KPIs, pollution panel, alerts + ack, Plotly charts (`203 passed`), Task 7 audit | READY FOR OWNER APPROVAL (`PHASE_SEVEN_AUDIT_REPORT.md`) |
| Phase 8 | Data Logging | SQLite database, schema, timestamps, device ID, historical readings, alert history, data integrity | Not Started |
| Phase 9 | Visualization and Report Generation | Plotly charts, historical trends, min/max/avg stats, CSV export, daily summaries, optional PDF reports | Not Started |
| Phase 10 | GitHub Upload | Repo organization, Git history, README, diagrams, screenshots, setup/simulation/test docs, presentation | Not Started |
