# IoT-Based Air Quality & Pollution Monitoring Dashboard — Documentation Hub

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Entry Point:** `docs/README.md`
- **Current Status:** Pre-Phase 10 Final Consolidated Documentation (`243/243` Passing · `12/14` Screenshots Verified · Ready for GitHub Publishing)
- **Last Updated:** 2027-01-01

---

## Introduction

Welcome to the central documentation hub for the **IoT-Based Air Quality & Pollution Monitoring Dashboard**. This project is designed to collect, simulate, validate, log, store, analyze, and visualize real-time air quality and pollution telemetry across an end-to-end IoT pipeline—connecting ESP32 environmental sensors (or virtual sensor simulators) with a backend processing service, database, AQI and alert engine, and interactive monitoring dashboard.

---

## System Architecture & Data Flow Overview

The planned system is organized into five logical layers:

1. **Edge / Source Layer:** Physical environmental sensors wired to an ESP32 microcontroller, or the software-based virtual sensor simulator.
2. **Communication Layer:** Structured telemetry payloads transmitted over Wi-Fi / HTTP REST (initial baseline; MQTT is deferred as an optional future enhancement).
3. **Backend & Processing Layer:** Ingestion gateway, schema validation, calibration transforms, AQI calculation, threshold/alert evaluation, structured logging, and report generation.
4. **Persistence Layer:** Primary database storing devices, sensors, time-series readings, AQI snapshots, alerts, and calibration logs.
5. **Presentation Layer:** Frontend dashboard displaying live readings, historical trends, active alerts, device status, and exportable reports.

```text
Sensors / Virtual Simulator
        │
        ▼
ESP32 Firmware / Simulator Payload (source_type: esp32 | simulated)
        │
        ▼
Backend Ingestion API ──► Validation & Calibration ──► Data Logging System
        │
        ├──► Database (telemetry, AQI snapshots, alerts, calibration logs)
        │
        ├──► AQI & Alert Engine (sub-indices, thresholds, deduplication)
        │
        ▼
Frontend Monitoring Dashboard (live monitor, trends, alerts, reports)
```

For full diagrams and details, see [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) and [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md).

---

## Documentation Directory

All technical documentation lives exclusively inside `docs/`.

### Project Overview and Architecture
- [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) — Master project context, locked technology stack, ten-phase roadmap, accuracy rules, and execution boundaries.
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Project goals, scope, authorship, and ten-phase development roadmap.
- [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — Layered architecture, Mermaid system diagram, module map, and design decisions log.
- [CONTROLLER_AND_COMMUNICATION_ARCHITECTURE.md](CONTROLLER_AND_COMMUNICATION_ARCHITECTURE.md) — Phase 2 controller selection (Python simulator, future ESP32 family), HTTP REST/Wi-Fi architecture, shared JSON telemetry contract, and deferred MQTT/WebSocket evaluation.
- [SOFTWARE_COMPONENT_SELECTION.md](SOFTWARE_COMPONENT_SELECTION.md) — Phase 2 finalized simulation and software component responsibilities (Python simulator, HTTPX, FastAPI, Pydantic, SQLite, Streamlit, Plotly, alert service).
- [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md) — End-to-end telemetry sequence flow, payload lifecycle, and data logging system design.
- [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md) — Complete documentation catalog, ten-phase status tracker, and maintenance rules.

### Hardware and Circuit Design
- [HARDWARE_AND_CIRCUIT_DESIGN.md](HARDWARE_AND_CIRCUIT_DESIGN.md) — ESP32 specifications, planned sensor inventory, circuit block diagram, GPIO pin assignment matrix, electrical protection notes, and hardware limitations.
- [ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md](ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md) — Phase 3 selected ESP32 baseline board (`ESP32-DevKitC V4` / `ESP32-WROOM-32E-N4`), candidate comparison, interface compatibility, and power requirements.
- [ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md](ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md) — Phase 3 proposed GPIO, `UART2`, `ADC1`, and digital pin mapping with reserved/avoided pins and alternatives.
- [SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md](SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md) — Phase 3 power architecture (`5V/2A` regulated rail), current budget, conditional MQ voltage dividers, DHT22 pull-up, and power distribution diagram.
- [COMPLETE_CIRCUIT_ARCHITECTURE.md](COMPLETE_CIRCUIT_ARCHITECTURE.md) — Phase 3 consolidated system, power, and signal-interface circuit diagrams, complete connection table, and safety checklist.
- [CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md](CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md) — Phase 3 layered simulation strategy (Wokwi/Proteus evaluation vs. Python simulator), physical verification checklist, test scenarios `T01–T11`, and evidence plan.

### Sensors, Calibration, and Virtual Simulation
- [SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md](SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md) — Phase 2 selection criteria for sensors, controller/communication, software components, accuracy rules, and evaluation checklist.
- [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md) — Finalized baseline sensor evaluations (PMS5003, MQ-135, MQ-2, DHT22), specs, comparison table, simulation equivalents, and references.
- [SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md](SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md) — Phase 2 unified JSON telemetry contract, field specifications, missing/invalid reading policy, and simulation-to-ESP32 compatibility matrix.
- [SENSOR_DATA_AND_CALIBRATION.md](SENSOR_DATA_AND_CALIBRATION.md) — Environmental measurement acquisition, signal processing pipeline, calibration procedures, and baseline records register.
- [VIRTUAL_SENSOR_SIMULATION.md](VIRTUAL_SENSOR_SIMULATION.md) — Software-based virtual sensor simulation, scenario/fault profiles, and configuration controls.
- [VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md](VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md) — Phase 4 implemented Python virtual sensor acquisition package, CLI usage, example JSON record, and pytest results.
- [SENSOR_READING_VALIDATION.md](SENSOR_READING_VALIDATION.md) — Phase 4 standalone telemetry validation module, rules, structured error results, batch validation, and pytest results.
- [SENSOR_SAMPLING_AND_SCHEDULING.md](SENSOR_SAMPLING_AND_SCHEDULING.md) — Phase 4 monotonic sampling scheduler, DHT22 2 s policy, CLI scheduled mode, and pytest results.

### AQI and Alert Engine
- [POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md](POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md) — Phase 5 project-defined PM2.5/PM10 thresholds, decision rules, official CPCB NAQI review, data-sufficiency gap analysis, and proposed engine I/O.
- [POLLUTION_CLASSIFICATION_ENGINE.md](POLLUTION_CLASSIFICATION_ENGINE.md) — Phase 5 standalone project-defined pollution classifier, immutable thresholds, UTC timestamp handling, and pytest results.
- [OFFICIAL_AQI_DATA_READINESS.md](OFFICIAL_AQI_DATA_READINESS.md) — Phase 5 standalone official CPCB AQI data-sufficiency and readiness evaluator (never calculates numeric AQI).
- [POLLUTION_CLASSIFICATION_API_INTEGRATION.md](POLLUTION_CLASSIFICATION_API_INTEGRATION.md) — Phase 5 FastAPI integration adding `pollution_classification` and `official_aqi_readiness` to `POST /api/v1/readings` (`persisted: false`).
- [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md) — AQI sub-index interpolation formula, severity bands, alert lifecycle, deduplication/cooldown logic, and planned notification channels.
- [ALERT_RULES_AND_LIFECYCLE.md](ALERT_RULES_AND_LIFECYCLE.md) — Phase 6 technical design for project-defined pollution alert severities, triggering rules, payload schema, lifecycle transitions, deduplication/cooldown, missing-data policy, and in-memory history.
- [POLLUTION_ALERT_ENGINE.md](POLLUTION_ALERT_ENGINE.md) — Phase 6 standalone, thread-safe in-memory pollution alert engine implementation, configuration, lifecycle, bounded history, and unit test results (`17 passed`).
- [ALERT_API_INTEGRATION.md](ALERT_API_INTEGRATION.md) — Phase 6 FastAPI `lifespan` integration, `alert_evaluation` response field, `/api/v1/alerts`, `/api/v1/alerts/history`, `/api/v1/alerts/{alert_id}/acknowledge`, and integration tests (`10 passed`).

### Backend, APIs, and Database
- [BACKEND_MODULES.md](BACKEND_MODULES.md) — Planned backend service modules, responsibilities, and inter-module dependency flow.
- [API_REFERENCE.md](API_REFERENCE.md) — Planned FastAPI HTTP REST endpoint inventory, telemetry payload contract, error responses, and security plan.
- [BACKEND_API_SENSOR_INTEGRATION.md](BACKEND_API_SENSOR_INTEGRATION.md) — Phase 4 implemented FastAPI health/ingestion endpoints, HTTPX transport, scheduler runner, `.env.example` config, and integration test results (no SQLite yet).
- [TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md](TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md) — Phase 7 bounded thread-safe in-memory telemetry store and `GET /api/v1/readings/latest` & `/recent` APIs (`10` new tests; `177/177` passing).
- [DATABASE_DESIGN.md](DATABASE_DESIGN.md) — Conceptual entity-relationship diagram, indexing strategy, retention policy, and migration plan.
- [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) — Phase 8 implementation-ready SQLite architecture, validated DDL (`telemetry_readings`, `alerts`, `alert_events`, `schema_migrations`), WAL/FK config, and migration plan.

### Frontend Dashboard and Reporting
- [FRONTEND_DASHBOARD.md](FRONTEND_DASHBOARD.md) — Local Streamlit + Plotly dashboard fields, graphs, alert widget, cloud clarification, and required screenshot evidence.
- [DASHBOARD_ARCHITECTURE_AND_UI_SPECIFICATION.md](DASHBOARD_ARCHITECTURE_AND_UI_SPECIFICATION.md) — Phase 7 architecture using existing `dashboard/` directory, UI layout, API mapping, missing latest-reading endpoint gap, freshness policy, config, error handling, and task breakdown.
- [DASHBOARD_API_CLIENT_AND_FORMATTING.md](DASHBOARD_API_CLIENT_AND_FORMATTING.md) — Phase 7 `dashboard/config.py`, `dashboard/utils/formatting.py`, `dashboard/services/api_client.py`, and unit tests (`14` new tests; `191/191` passing).
- [DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md](DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md) — Phase 7 `dashboard/app.py`, status panel, 7 KPI cards, pollution panel, refresh logic, and `AppTest` integration results (`197/197` passing).
- [DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md](DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md) — Phase 7 alert panel, acknowledgement controls, resolved history table, and retained in-memory Plotly charts (`203/203` passing).
- [REPORT_GENERATION.md](REPORT_GENERATION.md) — Planned CSV and plain-text TXT report generation (PDF optional), required fields, missing-data rules, and report evidence.
- [REPORT_GENERATION_ARCHITECTURE.md](REPORT_GENERATION_ARCHITECTURE.md) — Phase 9 Task 1 implementation-ready architecture for CSV/TXT exports, API endpoints, dashboard controls, filtering semantics, and testing matrix (**design only**).

### Configuration and Dependencies
- [CONFIGURATION_AND_DEPENDENCIES.md](CONFIGURATION_AND_DEPENDENCIES.md) — Dependencies inventory, planned environment/configuration keys, and secret hygiene.
- [SETUP_AND_RUN_GUIDE.md](SETUP_AND_RUN_GUIDE.md) — Step-by-step local setup, FastAPI/simulator/dashboard run commands, report download examples, and test execution.
- [GIT_WORKFLOW.md](GIT_WORKFLOW.md) — Local Git repository workflow, commit message convention, scopes, hygiene rules, and Phase 10 publishing guide.

### Testing, Execution Logs, Debugging, and Known Issues
- [EXECUTION_LOG.md](EXECUTION_LOG.md) — Chronological audit log of project actions and phase updates.
- [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md) — Test strategy, validation logs, and report template.
- [PHASE_FOUR_TEST_EXECUTION_REPORT.md](PHASE_FOUR_TEST_EXECUTION_REPORT.md) — Phase 4 scenario, failure, retry, and scheduling execution results (`62 passed, 0 failed, 0 skipped`).
- [PHASE_FIVE_TEST_EXECUTION_REPORT.md](PHASE_FIVE_TEST_EXECUTION_REPORT.md) — Phase 5 classification, AQI readiness, and E2E API test execution results (`132 passed, 0 failed, 0 skipped`).
- [PHASE_SIX_TEST_EXECUTION_REPORT.md](PHASE_SIX_TEST_EXECUTION_REPORT.md) — Phase 6 alert engine, API workflows A–F, cooldown, concurrency, and traceability validation results (`167 passed, 0 failed, 0 skipped`).
- [PHASE_SEVEN_TEST_EXECUTION_REPORT.md](PHASE_SEVEN_TEST_EXECUTION_REPORT.md) — Phase 7 live simulator-to-dashboard E2E, requirements matrix, and regression test results (`203 passed, 0 failed, 0 skipped`).
- [PHASE_TWO_AUDIT_REPORT.md](PHASE_TWO_AUDIT_REPORT.md) — Comprehensive Phase 2 technical, consistency, telemetry-contract, and documentation integrity audit report.
- [PHASE_THREE_AUDIT_REPORT.md](PHASE_THREE_AUDIT_REPORT.md) — Comprehensive Phase 3 hardware, GPIO, power, circuit, simulation-strategy, and Git checkpoint audit report.
- [PHASE_FOUR_AUDIT_REPORT.md](PHASE_FOUR_AUDIT_REPORT.md) — Comprehensive Phase 4 sensor acquisition, validation, scheduler, HTTPX/FastAPI integration, test (`62 passed`), and Git checkpoint audit report.
- [PHASE_FIVE_AUDIT_REPORT.md](PHASE_FIVE_AUDIT_REPORT.md) — Comprehensive Phase 5 pollution classification, AQI readiness trust-boundary, API integration, test (`132 passed`), and Git checkpoint audit report.
- [PHASE_SIX_AUDIT_REPORT.md](PHASE_SIX_AUDIT_REPORT.md) — Comprehensive Phase 6 alert rules, engine lifecycle, FastAPI integration, test (`167 passed`), and Git checkpoint audit report.
- [PHASE_SEVEN_AUDIT_REPORT.md](PHASE_SEVEN_AUDIT_REPORT.md) — Comprehensive Phase 7 dashboard architecture, isolation, live alert lifecycle, Streamlit compatibility, test (`203 passed`), and Git checkpoint audit report.
- [PHASE_EIGHT_AUDIT_REPORT.md](PHASE_EIGHT_AUDIT_REPORT.md) — Comprehensive Phase 8 SQLite architecture, telemetry & alert persistence, historical API, restart recovery, integrity checks, test (`223 passed`), and Git checkpoint audit report.
- [PHASE_NINE_AUDIT_REPORT.md](PHASE_NINE_AUDIT_REPORT.md) — Comprehensive Phase 9 CSV/TXT reporting architecture, export APIs, dashboard download integration, E2E verification, security/integrity audit, test (`243 passed`), and Git checkpoint audit report.
- [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md) — Known issues register, hardware constraints watchlist, and debugging session log.

---

## Relationship with `DOCUMENTATION_INDEX.md`

- **`README.md` (this file)** is the **primary entry point and navigation hub**—designed for quick orientation, understanding how the system fits together, choosing a reading order, and jumping to the right document.
- **[DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md)** is the **structured maintenance registry**—tracking every document's status, the ten-phase development tracker, and the rules for keeping technical documentation updated as the project evolves.

---

## Recommended Reading Sequence for New Developers

1. [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) — Read the master specification, baseline stack, accuracy rules, and execution boundary.
2. [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Understand project goals, scope, and ten-phase roadmap.
2. [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — Learn the layered architecture and component boundaries.
3. [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md) — Trace how telemetry moves from source to dashboard and logs.
4. [HARDWARE_AND_CIRCUIT_DESIGN.md](HARDWARE_AND_CIRCUIT_DESIGN.md) — Review ESP32 specs, wiring, GPIO plan, and hardware constraints.
5. [SENSOR_DATA_AND_CALIBRATION.md](SENSOR_DATA_AND_CALIBRATION.md) — Understand measurement acquisition and calibration math.
6. [VIRTUAL_SENSOR_SIMULATION.md](VIRTUAL_SENSOR_SIMULATION.md) — See how hardware-free development and fault testing work.
7. [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md) — Review AQI calculation rules and alert lifecycle logic.
8. [DATABASE_DESIGN.md](DATABASE_DESIGN.md) — Inspect planned schemas, relationships, and indexing.
9. [BACKEND_MODULES.md](BACKEND_MODULES.md) and [API_REFERENCE.md](API_REFERENCE.md) — Review backend services and API contracts.
10. [FRONTEND_DASHBOARD.md](FRONTEND_DASHBOARD.md) and [REPORT_GENERATION.md](REPORT_GENERATION.md) — Understand dashboard views, Plotly charts, alert widgets, and CSV/TXT exports.
11. [CONFIGURATION_AND_DEPENDENCIES.md](CONFIGURATION_AND_DEPENDENCIES.md) — Check configuration keys and dependency status.
12. [EXECUTION_LOG.md](EXECUTION_LOG.md), [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md), and [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md) — Review current project history, validation state, and open constraints.

---

## Physical Hardware Mode vs. Virtual Simulation Mode

| Aspect | Physical Hardware Mode (Planned) | Virtual Simulation Mode (Planned) |
| --- | --- | --- |
| **Data Source** | Environmental sensors wired to an ESP32 microcontroller | Software-based virtual telemetry generator |
| **Payload Tag** | `source_type: "esp32"` | `source_type: "simulated"` |
| **Hardware Required** | Yes (ESP32, regulated power, sensors, wiring) | No (runs fully in software) |
| **Primary Use Case** | Real-world air quality monitoring and calibration validation | Development, UI/API testing, threshold/alert checks, and fault scenarios |
| **Ingestion Path** | Same backend ingestion API and schema contract | Same backend ingestion API and schema contract |
| **Data Separation** | Stored and labeled distinctly as hardware telemetry | Stored and labeled distinctly as simulated telemetry |

---

## Project Status

- **Current Phase:** Pre-Phase 10 Final Consolidation (Phases 1–9 complete; audited in [PHASE_EIGHT_AUDIT_REPORT.md](PHASE_EIGHT_AUDIT_REPORT.md) and [PHASE_NINE_AUDIT_REPORT.md](PHASE_NINE_AUDIT_REPORT.md))
- **Implemented & Tested:** Python virtual sensor simulator (`--count` and `--continuous`), validation, scheduler, HTTPX transport, FastAPI `v1` endpoints (health, ingestion, latest/recent/history, alerts/history/acknowledge, CSV/TXT report downloads), project-defined PM2.5/PM10 classifier, official CPCB AQI data-readiness evaluator, SQLite persistence (`telemetry_readings`, `alerts`, `alert_events`, `schema_migrations`), restart recovery, dark-themed Streamlit + Plotly dashboard, and `12/14` verified screenshots (`243 passed, 15 warnings in 11.85s`).
- **Dependencies Installed:** Baseline Python packages installed in `.venv` from `requirements.txt` (verified; stdlib `sqlite3`).
- **Hardware / Firmware (Deferred Future Version):** Arduino IDE, ESP32 board core, physical sensors, firmware, and Serial Monitor testing are **deferred** and not installed/verified.
- **Not Implemented Yet:** Official numeric CPCB AQI calculation, CSV/TXT report generation (Phase 9), external notifications, cloud hosting, MQTT, WebSocket, and GitHub publishing (Phase 10).

Track ongoing progress in [DOCUMENTATION_INDEX.md](DOCUMENTATION_INDEX.md), [EXECUTION_LOG.md](EXECUTION_LOG.md), and [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md).
