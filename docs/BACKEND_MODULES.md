# Backend Modules

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 7 – Task 2 Partially Implemented (`core/{config,thresholds,alert_config}.py`, `schemas/{telemetry,alerts}.py`, `services/{ingestion,telemetry_store,pollution_classifier,aqi_readiness,alert_engine}.py`, `api/routes.py`, `main.py` — no SQLite/UI/notifications yet)
- **Last Updated:** 2027-01-01

---

## Overview

This document details the planned modular structure of the backend application, defining each module's responsibility, internal workflow, inputs/outputs, and dependencies. As code is written, exact file paths, class/function names, and execution details will be recorded here.

---

## Planned Module Breakdown

| Module | Core Responsibility | Key Inputs | Key Outputs |
| --- | --- | --- | --- |
| **Configuration Module** | Load environment variables, thresholds, DB settings, and logging config | `.env`, config files | Typed runtime configuration |
| **API / Router Module** | Expose FastAPI HTTP REST endpoints for ingestion, queries, control, and exports | HTTP requests | Validated JSON / file responses |
| **Ingestion & Validation Module** | Parse, authenticate, validate, and normalize incoming sensor telemetry | Raw telemetry payloads | Validated telemetry records or rejection logs |
| **Virtual Simulator Module** | Generate synthetic environmental readings and fault scenarios | Profile config, interval | Telemetry payloads routed through ingestion |
| **Calibration Module** | Manage sensor offset/scale parameters and apply calibration transforms | Raw reading, sensor ID | Calibrated engineering values + audit log |
| **AQI Engine Module** | Compute pollutant sub-indices, overall AQI, category, and dominant pollutant | Calibrated readings | AQI snapshot object |
| **Alert Engine Module** | Evaluate thresholds, hysteresis, cooldowns, offline status, and alert lifecycle | Readings, AQI, rules | Alert create/update/resolve events |
| **Database Repository Module** | Encapsulate CRUD, time-series queries, aggregations, and schema migrations | Domain objects, filters | Persisted entities / query sets |
| **Logging Module** | Write structured operational, telemetry, alert, and error logs with rotation | Log events, severity | Formatted console/file logs |
| **Report Generator Module** | Aggregate time-range data into summary statistics and export files | Date range, device filter | CSV / JSON / PDF report artifacts |

---

## Inter-Module Dependency Flow

```mermaid
flowchart TD
    Config["Configuration Module"] --> API["API / Router Module"]
    Config --> DB["Database Repository Module"]
    Config --> Log["Logging Module"]
    Sim["Virtual Simulator Module"] --> Ingest["Ingestion & Validation Module"]
    API --> Ingest
    Ingest --> Cal["Calibration Module"]
    Cal --> DB
    Cal --> AQI["AQI Engine Module"]
    AQI --> DB
    AQI --> Alert["Alert Engine Module"]
    Alert --> DB
    API --> Report["Report Generator Module"]
    Report --> DB
    Ingest --> Log
    Alert --> Log
```
