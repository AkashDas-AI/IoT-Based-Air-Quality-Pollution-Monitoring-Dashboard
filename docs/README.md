# Documentation Hub

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Phases 1–10 Completed** · Ready for Formal Phase 10 Closure Approval
- **Test Baseline:** `243 passed, 15 warnings` (local Windows `11.16s`; GitHub Actions Ubuntu `4.28s`, run `53159610819`)
- **Last Updated:** 2027-01-01

This is the single navigation hub for all **20 active public technical documents** in `docs/`. Historical phase audit reports, test execution reports, and superseded task snapshots are preserved verbatim in [archive/README.md](archive/README.md).

---

## Core Documentation Directory

### Overview & Getting Started
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Goals, scope, mandatory accuracy rules, and complete 10-phase roadmap.
- [SETUP_AND_RUN_GUIDE.md](SETUP_AND_RUN_GUIDE.md) — Local setup, FastAPI/simulator/dashboard run commands, report CLI, and pytest guide.
- [CONFIGURATION_AND_DEPENDENCIES.md](CONFIGURATION_AND_DEPENDENCIES.md) — Verified environment, `requirements.txt` versions, and runtime env vars.
- [GIT_WORKFLOW.md](GIT_WORKFLOW.md) — Local Git conventions, commit rules, and Phase 10 publishing steps.

### Architecture, Data & Backend
- [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) — Layered architecture, final implemented module map, and design trade-offs.
- [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md) — End-to-end telemetry, validation, persistence, and logging flow.
- [SIMULATOR_AND_DATA_CONTRACT.md](SIMULATOR_AND_DATA_CONTRACT.md) — Python virtual simulator, 5 scenarios, monotonic scheduler, validation, and flat 10-field JSON contract.
- [API_REFERENCE.md](API_REFERENCE.md) — All 10 live `/api/v1/*` endpoints, timestamp semantics, and HTTP error mapping.
- [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) — 4 tables, 9 indexes, WAL/FK, migrations, and future retention proposals.
- [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md) — Project-defined PM classifier, official CPCB NAQI readiness rules, and alert lifecycle.
- [REPORT_GENERATION_ARCHITECTURE.md](REPORT_GENERATION_ARCHITECTURE.md) — Streaming 17-col CSV & 6-sec TXT report specifications and manual verification checklist.

### Dashboard & Visual Evidence
- [FRONTEND_DASHBOARD.md](FRONTEND_DASHBOARD.md) — Dark-theme Streamlit + Plotly dashboard, components, isolation, and limitations.
- [PROJECT_SCREENSHOT_INVENTORY.md](PROJECT_SCREENSHOT_INVENTORY.md) — Final `12/14` verified `1920×1080` screenshots (`2` unavailable: Wokwi & buzzer/LED).

### Hardware Reference Design *(Deferred — Not Physically Assembled)*
- [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md) — `PMS5003`, `MQ-135`, `MQ-2`, `DHT22` specs, limits, and calibration procedure.
- [COMPLETE_CIRCUIT_ARCHITECTURE.md](COMPLETE_CIRCUIT_ARCHITECTURE.md) — `ESP32-DevKitC V4` reference design, GPIO mapping, `5V/2A` power budget, and safety rules.
- [CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md](CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md) — Wokwi/Proteus evaluation and `T01–T11` physical verification checklist.

### Testing, Debugging & History
- [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md) — Final regression baseline (`243 passed, 15 warnings in 11.85s`) and test log.
- [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md) — Known issues (`ENV-001`–`003`), hardware watchlist, and resolved bug log.
- [EXECUTION_LOG.md](EXECUTION_LOG.md) — Append-only chronological development log.
- [archive/README.md](archive/README.md) — Preserved historical Phase 2–9 audit reports, test reports, and superseded snapshots.

---

## Ten-Phase Development Tracker

| Phase | Name | Status | Archived Audit Record |
| --- | --- | --- | --- |
| Phase 1 | Environment Setup | **Completed and Approved** | — |
| Phase 2 | Sensor and Component Selection | **Completed and Approved** | [PHASE_TWO_AUDIT_REPORT.md](archive/audits/PHASE_TWO_AUDIT_REPORT.md) |
| Phase 3 | Circuit Design and Simulation | **Completed and Approved** *(hardware deferred)* | [PHASE_THREE_AUDIT_REPORT.md](archive/audits/PHASE_THREE_AUDIT_REPORT.md) |
| Phase 4 | Sensor Data Reading | **Completed and Approved** | [PHASE_FOUR_AUDIT_REPORT.md](archive/audits/PHASE_FOUR_AUDIT_REPORT.md) |
| Phase 5 | AQI and Pollution Threshold Logic | **Completed and Approved** | [PHASE_FIVE_AUDIT_REPORT.md](archive/audits/PHASE_FIVE_AUDIT_REPORT.md) |
| Phase 6 | Alert Generation | **Completed and Approved** | [PHASE_SIX_AUDIT_REPORT.md](archive/audits/PHASE_SIX_AUDIT_REPORT.md) |
| Phase 7 | Dashboard Integration | **Completed and Approved** | [PHASE_SEVEN_AUDIT_REPORT.md](archive/audits/PHASE_SEVEN_AUDIT_REPORT.md) |
| Phase 8 | Data Logging | **Completed and Approved** | [PHASE_EIGHT_AUDIT_REPORT.md](archive/audits/PHASE_EIGHT_AUDIT_REPORT.md) |
| Phase 9 | Visualization and Report Generation | **Completed and Approved** | [PHASE_NINE_AUDIT_REPORT.md](archive/audits/PHASE_NINE_AUDIT_REPORT.md) |
| Phase 10 | GitHub Upload and Publishing | **Completed (Ready for Owner Approval)** | [PHASE_TEN_AUDIT_REPORT.md](archive/audits/PHASE_TEN_AUDIT_REPORT.md) |

---

## Recommended Reading Sequence

1. [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) → [SETUP_AND_RUN_GUIDE.md](SETUP_AND_RUN_GUIDE.md)
2. [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) → [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md)
3. [SIMULATOR_AND_DATA_CONTRACT.md](SIMULATOR_AND_DATA_CONTRACT.md) → [API_REFERENCE.md](API_REFERENCE.md)
4. [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) → [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md)
5. [FRONTEND_DASHBOARD.md](FRONTEND_DASHBOARD.md) → [REPORT_GENERATION_ARCHITECTURE.md](REPORT_GENERATION_ARCHITECTURE.md)
6. [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md) → [COMPLETE_CIRCUIT_ARCHITECTURE.md](COMPLETE_CIRCUIT_ARCHITECTURE.md)
7. [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md) → [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md)
