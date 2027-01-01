# Technical Documentation Index

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Documentation Directory:** `docs/`
- **Main Entry Point:** [README.md](README.md)
- **Current Status:** Phase 9 – Visualization and Report Generation **READY FOR OWNER APPROVAL** (`243/243` Passing — [PHASE_NINE_AUDIT_REPORT.md](PHASE_NINE_AUDIT_REPORT.md))
- **Last Updated:** 2027-01-01

---

## Purpose

This directory is the single source of truth for all technical documentation of the **IoT-Based Air Quality & Pollution Monitoring Dashboard**. Every architectural decision, hardware specification, circuit connection, GPIO pin assignment, sensor calibration record, backend module, API endpoint, database schema, simulation profile, frontend component, configuration setting, dependency, execution log, test report, and debugging note is maintained exclusively inside `docs/`.

---

## Documentation Catalog

| Document | Technical Coverage | Status |
| --- | --- | --- |
| [README.md](README.md) | Main documentation entry point, navigation hub, reading order, and mode comparison | Active |
| [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) | Master project context, locked baseline stack, mandatory phases, rules, and execution boundary | Active |
| [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) | Project goals, scope, authorship, and ten-phase development roadmap | Baseline Ready |
| [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md) | Layered system architecture, component interactions, and deployment view | Baseline Ready |
| [CONTROLLER_AND_COMMUNICATION_ARCHITECTURE.md](CONTROLLER_AND_COMMUNICATION_ARCHITECTURE.md) | Python simulator & future ESP32 selection, HTTP REST/Wi-Fi protocol, shared JSON contract, deferred alternatives | READY FOR REVIEW |
| [SOFTWARE_COMPONENT_SELECTION.md](SOFTWARE_COMPONENT_SELECTION.md) | Finalized simulation and software component responsibilities, integration flow, scenarios, and config requirements | READY FOR REVIEW |
| [HARDWARE_AND_CIRCUIT_DESIGN.md](HARDWARE_AND_CIRCUIT_DESIGN.md) | ESP32 and sensor specs, circuit design, GPIO pin assignments, power, and hardware limitations | Planned |
| [ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md](ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md) | Selected `ESP32-DevKitC V4` (`ESP32-WROOM-32E-N4`) baseline, candidate comparison, sensor interface and power requirements | READY FOR REVIEW |
| [ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md](ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md) | Proposed GPIO, `UART2`, `ADC1`, and digital pin allocation with reserved/avoided pins and alternatives | READY FOR REVIEW |
| [SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md](SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md) | Power architecture (`5V/2A`), current budget, conditional MQ dividers, DHT22 pull-up, and power distribution diagram | READY FOR REVIEW |
| [COMPLETE_CIRCUIT_ARCHITECTURE.md](COMPLETE_CIRCUIT_ARCHITECTURE.md) | Consolidated system, power, and signal-interface diagrams, complete connection table, and safety checklist | READY FOR REVIEW |
| [CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md](CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md) | Layered circuit simulation strategy, physical verification checklist, test scenarios `T01–T11`, and evidence plan | READY FOR REVIEW |
| [SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md](SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md) | Phase 2 sensor, controller, communication, and software selection criteria with evaluation checklist | READY FOR REVIEW |
| [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md) | Finalized sensor evaluations (PMS5003, MQ-135, MQ-2, DHT22), specs, comparison, simulation equivalents, and references | READY FOR REVIEW |
| [SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md](SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md) | Unified JSON telemetry contract, field specs, missing/invalid policy, and simulation-to-ESP32 compatibility matrix | READY FOR REVIEW |
| [SENSOR_DATA_AND_CALIBRATION.md](SENSOR_DATA_AND_CALIBRATION.md) | Environmental measurement collection, unit conversion, calibration workflow, and baseline logs | Planned |
| [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md) | End-to-end data flow (Sensors to Dashboard), payload lifecycle, and data logging system | Planned |
| [VIRTUAL_SENSOR_SIMULATION.md](VIRTUAL_SENSOR_SIMULATION.md) | Software-based virtual sensor simulation, fault/threshold profiles, and hardware toggle | Task 1 Implemented |
| [VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md](VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md) | Implemented Python virtual sensor acquisition package, CLI usage, sample output, and pytest results | IMPLEMENTED – TESTED |
| [SENSOR_READING_VALIDATION.md](SENSOR_READING_VALIDATION.md) | Implemented standalone telemetry validation module, rules, error structures, batch validation, and pytest results | IMPLEMENTED – TESTED |
| [SENSOR_SAMPLING_AND_SCHEDULING.md](SENSOR_SAMPLING_AND_SCHEDULING.md) | Implemented monotonic sampling scheduler, DHT22 2 s policy, CLI scheduled mode, and pytest results | IMPLEMENTED – TESTED |
| [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md) | AQI calculation methodology, pollution threshold logic, and alert generation system | Planned |
| [ALERT_RULES_AND_LIFECYCLE.md](ALERT_RULES_AND_LIFECYCLE.md) | Phase 6 pollution alert severities, triggering rules, payload schema, lifecycle, cooldown, and in-memory history design | Approved Baseline |
| [POLLUTION_ALERT_ENGINE.md](POLLUTION_ALERT_ENGINE.md) | Standalone thread-safe in-memory pollution alert engine, config, lifecycle, eviction, and unit tests (`17 passed`) | IMPLEMENTED – TESTED |
| [ALERT_API_INTEGRATION.md](ALERT_API_INTEGRATION.md) | FastAPI `lifespan` integration, `alert_evaluation`, `/api/v1/alerts`, history, acknowledge endpoints, and tests (`10 passed`) | IMPLEMENTED – TESTED |
| [POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md](POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md) | Project-defined PM2.5/PM10 thresholds, decision rules, official CPCB AQI review, and future engine interface | Approved Baseline |
| [POLLUTION_CLASSIFICATION_ENGINE.md](POLLUTION_CLASSIFICATION_ENGINE.md) | Implemented standalone threshold config, deterministic classifier, result structure, and pytest results (`35 passed`) | IMPLEMENTED – TESTED |
| [OFFICIAL_AQI_DATA_READINESS.md](OFFICIAL_AQI_DATA_READINESS.md) | Standalone official CPCB AQI data-sufficiency & readiness evaluator (no AQI calculated; `15 passed`) | IMPLEMENTED – TESTED |
| [POLLUTION_CLASSIFICATION_API_INTEGRATION.md](POLLUTION_CLASSIFICATION_API_INTEGRATION.md) | FastAPI `POST /api/v1/readings` integration of project classification and official AQI readiness (`119 passed`) | IMPLEMENTED – TESTED |
| [DATABASE_DESIGN.md](DATABASE_DESIGN.md) | Schema design, entity relationships, indexing, and data retention policy | Conceptual Baseline |
| [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) | Phase 8 implementation-ready SQLite architecture, validated DDL, WAL/FK config, indexes, and migration plan | READY FOR REVIEW |
| [API_REFERENCE.md](API_REFERENCE.md) | REST API endpoints (`v1` health/ingestion/history/alerts implemented), payload contracts, and error handling | Task 5 Implemented |
| [BACKEND_API_SENSOR_INTEGRATION.md](BACKEND_API_SENSOR_INTEGRATION.md) | Implemented FastAPI ingestion/health, HTTPX transport, scheduler runner, config, and integration tests (no DB yet) | IMPLEMENTED – TESTED |
| [TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md](TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md) | Bounded thread-safe in-memory telemetry store, `GET /api/v1/readings/latest` & `/recent` (`10` new tests) | IMPLEMENTED – TESTED |
| [BACKEND_MODULES.md](BACKEND_MODULES.md) | Backend service modules, internal workflows, and inter-module dependencies | Planned |
| [FRONTEND_DASHBOARD.md](FRONTEND_DASHBOARD.md) | Local Streamlit + Plotly dashboard fields, graphs, alert widget, cloud clarification, and screenshot evidence | Baseline / Spec Linked |
| [DASHBOARD_ARCHITECTURE_AND_UI_SPECIFICATION.md](DASHBOARD_ARCHITECTURE_AND_UI_SPECIFICATION.md) | Phase 7 architecture (`dashboard/`), UI layout, API mapping, latest-reading gap, freshness, config, and task breakdown | Approved Baseline |
| [DASHBOARD_API_CLIENT_AND_FORMATTING.md](DASHBOARD_API_CLIENT_AND_FORMATTING.md) | Dashboard config, presentation formatters, HTTPX API client, and unit tests (`14` new tests) | IMPLEMENTED – TESTED |
| [DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md](DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md) | Streamlit `app.py`, status panel, 7 KPI cards, pollution panel, and `AppTest` results (`6` new tests) | IMPLEMENTED – TESTED |
| [DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md](DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md) | Alert panel, acknowledgement workflow, resolved history, and retained in-memory Plotly charts (`8` focused tests) | IMPLEMENTED – TESTED |
| [REPORT_GENERATION.md](REPORT_GENERATION.md) | Planned CSV and TXT report generation (PDF optional), required fields, missing-data handling, and evidence | Planned |
| [REPORT_GENERATION_ARCHITECTURE.md](REPORT_GENERATION_ARCHITECTURE.md) | Phase 9 Task 1 implementation-ready architecture for CSV/TXT exports, API design, dashboard controls, and testing strategy | READY FOR REVIEW |
| [CONFIGURATION_AND_DEPENDENCIES.md](CONFIGURATION_AND_DEPENDENCIES.md) | Dependencies inventory, runtime configuration, environment variables, and version tracking | Baseline Ready |
| [SETUP_AND_RUN_GUIDE.md](SETUP_AND_RUN_GUIDE.md) | Step-by-step local setup, running FastAPI/simulator/dashboard, report download CLI, and pytest verification | Active |
| [GIT_WORKFLOW.md](GIT_WORKFLOW.md) | Local Git workflow, commit message convention, hygiene rules, and Phase 10 publishing procedure | Active |
| [EXECUTION_LOG.md](EXECUTION_LOG.md) | Chronological log of project actions, phase updates, and implementation milestones | Active |
| [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md) | Test strategy, validation checklists, and execution test reports | Active |
| [PHASE_FOUR_TEST_EXECUTION_REPORT.md](PHASE_FOUR_TEST_EXECUTION_REPORT.md) | Phase 4 scenario, missing/invalid, network/retry, and scheduling test results (`62 passed`) | READY FOR REVIEW |
| [PHASE_FIVE_TEST_EXECUTION_REPORT.md](PHASE_FIVE_TEST_EXECUTION_REPORT.md) | Phase 5 classification, AQI readiness, and E2E API test execution results (`132 passed`) | READY FOR REVIEW |
| [PHASE_SIX_TEST_EXECUTION_REPORT.md](PHASE_SIX_TEST_EXECUTION_REPORT.md) | Phase 6 alert workflows A–F, cooldown, concurrency, and traceability report (`167 passed`) | READY FOR REVIEW |
| [PHASE_SEVEN_TEST_EXECUTION_REPORT.md](PHASE_SEVEN_TEST_EXECUTION_REPORT.md) | Phase 7 live stack E2E, requirements matrix, and regression report (`203 passed`) | READY FOR REVIEW |
| [PHASE_TWO_AUDIT_REPORT.md](PHASE_TWO_AUDIT_REPORT.md) | Comprehensive Phase 2 technical, consistency, contract, and documentation audit report | Audited |
| [PHASE_THREE_AUDIT_REPORT.md](PHASE_THREE_AUDIT_REPORT.md) | Comprehensive Phase 3 hardware, GPIO, power, circuit, simulation, and Git audit report | Closed / Approved |
| [PHASE_FOUR_AUDIT_REPORT.md](PHASE_FOUR_AUDIT_REPORT.md) | Comprehensive Phase 4 acquisition, validation, scheduler, API/transport, test (`62 passed`), and Git audit report | Closed / Approved |
| [PHASE_FIVE_AUDIT_REPORT.md](PHASE_FIVE_AUDIT_REPORT.md) | Comprehensive Phase 5 classification, AQI readiness trust-boundary, API integration, test (`132 passed`), and Git audit report | Closed / Approved |
| [PHASE_SIX_AUDIT_REPORT.md](PHASE_SIX_AUDIT_REPORT.md) | Comprehensive Phase 6 alert rules, lifecycle, FastAPI integration, test (`167 passed`), and Git audit report | Closed / Approved |
| [PHASE_SEVEN_AUDIT_REPORT.md](PHASE_SEVEN_AUDIT_REPORT.md) | Comprehensive Phase 7 dashboard integration, isolation, live lifecycle, compatibility, and test (`203 passed`) audit report | READY FOR OWNER APPROVAL |
| [PHASE_EIGHT_AUDIT_REPORT.md](PHASE_EIGHT_AUDIT_REPORT.md) | Comprehensive Phase 8 SQLite persistence, alert lifecycle, historical API, restart recovery, integrity, and test (`223 passed`) audit report | READY FOR OWNER APPROVAL |
| [PHASE_NINE_AUDIT_REPORT.md](PHASE_NINE_AUDIT_REPORT.md) | Comprehensive Phase 9 CSV/TXT reporting, API endpoints, dashboard downloads, E2E verification, and test (`243 passed`) audit report | READY FOR OWNER APPROVAL |
| [PROJECT_SCREENSHOT_INVENTORY.md](PROJECT_SCREENSHOT_INVENTORY.md) | Final inventory of `assets/` evidence (`12/14` captured & verified `1920×1080` PNGs, `2` unavailable) | Active |
| [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md) | Debugging records, known issues register, hardware constraints, and resolutions | Active |

---

## Ten-Phase Development Tracker

| Phase | Phase Name | Status | Primary Docs Updated |
| --- | --- | --- | --- |
| Phase 1 | Environment Setup | READY FOR REVIEW (Simulation-First) | `CONFIGURATION_AND_DEPENDENCIES.md`, `EXECUTION_LOG.md`, `TESTING_AND_VALIDATION_REPORTS.md`, `DEBUGGING_AND_KNOWN_ISSUES.md`, `PROJECT_CONTEXT.md`, `PROJECT_OVERVIEW.md`, `README.md`, `GIT_WORKFLOW.md` |
| Phase 2 | Sensor and Component Selection | Audited (`PHASE_TWO_AUDIT_REPORT.md`) | `SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md`, `SELECTED_SENSORS_AND_SPECIFICATIONS.md`, `CONTROLLER_AND_COMMUNICATION_ARCHITECTURE.md`, `SOFTWARE_COMPONENT_SELECTION.md`, `SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md`, `PHASE_TWO_AUDIT_REPORT.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 3 | Circuit Design and Simulation | Closed / Approved (`PHASE_THREE_AUDIT_REPORT.md`) | `ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md`, `ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md`, `SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md`, `COMPLETE_CIRCUIT_ARCHITECTURE.md`, `CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md`, `PHASE_THREE_AUDIT_REPORT.md`, `HARDWARE_AND_CIRCUIT_DESIGN.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 4 | Sensor Data Reading | Closed / Approved (`PHASE_FOUR_AUDIT_REPORT.md`) | `VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md`, `SENSOR_READING_VALIDATION.md`, `SENSOR_SAMPLING_AND_SCHEDULING.md`, `BACKEND_API_SENSOR_INTEGRATION.md`, `PHASE_FOUR_TEST_EXECUTION_REPORT.md`, `PHASE_FOUR_AUDIT_REPORT.md`, `API_REFERENCE.md`, `BACKEND_MODULES.md`, `TESTING_AND_VALIDATION_REPORTS.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 5 | AQI and Pollution Threshold Logic | READY FOR OWNER REVIEW (`PHASE_FIVE_AUDIT_REPORT.md`) | `POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md`, `POLLUTION_CLASSIFICATION_ENGINE.md`, `OFFICIAL_AQI_DATA_READINESS.md`, `POLLUTION_CLASSIFICATION_API_INTEGRATION.md`, `PHASE_FIVE_TEST_EXECUTION_REPORT.md`, `PHASE_FIVE_AUDIT_REPORT.md`, `API_REFERENCE.md`, `BACKEND_MODULES.md`, `TESTING_AND_VALIDATION_REPORTS.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 6 | Alert Generation | Closed / Approved (`PHASE_SIX_AUDIT_REPORT.md`) | `ALERT_RULES_AND_LIFECYCLE.md`, `POLLUTION_ALERT_ENGINE.md`, `ALERT_API_INTEGRATION.md`, `PHASE_SIX_TEST_EXECUTION_REPORT.md`, `PHASE_SIX_AUDIT_REPORT.md`, `API_REFERENCE.md`, `BACKEND_MODULES.md`, `TESTING_AND_VALIDATION_REPORTS.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 7 | Dashboard Integration | Closed / Approved (`PHASE_SEVEN_AUDIT_REPORT.md`) | `DASHBOARD_ARCHITECTURE_AND_UI_SPECIFICATION.md`, `TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md`, `DASHBOARD_API_CLIENT_AND_FORMATTING.md`, `DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md`, `DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md`, `PHASE_SEVEN_TEST_EXECUTION_REPORT.md`, `PHASE_SEVEN_AUDIT_REPORT.md`, `FRONTEND_DASHBOARD.md`, `CONFIGURATION_AND_DEPENDENCIES.md`, `API_REFERENCE.md`, `BACKEND_MODULES.md`, `TESTING_AND_VALIDATION_REPORTS.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 8 | Data Logging | Task 4 IMPLEMENTED – TESTED | `SQLITE_DATABASE_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_REFERENCE.md`, `CONFIGURATION_AND_DEPENDENCIES.md`, `TESTING_AND_VALIDATION_REPORTS.md`, `README.md`, `DOCUMENTATION_INDEX.md`, `EXECUTION_LOG.md` |
| Phase 9 | Visualization and Report Generation | Not Started | Pending |
| Phase 10 | GitHub Upload | Not Started | Pending |

---

## Maintenance Rules

1. Keep all technical documentation files strictly inside the `docs/` folder.
2. Name every documentation file in **FULL CAPITAL LETTERS** using descriptive names without numerical prefixes or numbering.
3. Update the relevant document whenever a module, feature, API, database model, sensor integration, circuit connection, GPIO mapping, dashboard component, or configuration changes.
4. Record every implementation milestone in [EXECUTION_LOG.md](EXECUTION_LOG.md), every verification result in [TESTING_AND_VALIDATION_REPORTS.md](TESTING_AND_VALIDATION_REPORTS.md), and every defect or hardware constraint in [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md).
5. Clearly distinguish **Planned** specifications from **Implemented & Verified** behavior.
