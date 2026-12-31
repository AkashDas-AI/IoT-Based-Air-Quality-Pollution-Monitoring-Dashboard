# Project Overview

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 1 In Progress (Blocked on `ENV-001` & `ENV-002`; Phase 2 Not Started)
- **Last Updated:** 2026-12-31

---

## Summary

The **IoT-Based Air Quality & Pollution Monitoring Dashboard** is an end-to-end Internet of Things platform designed to collect, simulate, ingest, store, analyze, and visualize real-time air quality and pollution telemetry. It bridges embedded edge sensing (ESP32 and environmental sensors) and software-based virtual simulation with a backend ingestion/processing layer, persistent database, automated AQI and alerting engine, and an interactive monitoring dashboard with reporting capabilities.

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
No application code has been written, no dependencies have been installed, and Phase 1 has **not** started. This repository currently contains only the `docs/` technical documentation baseline.

---

## Ten-Phase Development Roadmap

| Phase | Phase Name | Scope Summary | Status |
| --- | --- | --- | --- |
| Phase 1 | Environment Setup | Python, VS Code, Arduino IDE/ESP32 support, Git/GitHub, app directory structure, Python dependencies, verification | Blocked (`ENV-001`, `ENV-002`) |
| Phase 2 | Sensor and Component Selection | ESP32, MQ-135, DHT22, PMS5003, optional MQ-2/OLED/LEDs/buzzer, specs, compatibility, virtual equivalents | Not Started |
| Phase 3 | Circuit Design and Simulation | Circuit architecture, GPIO pins, wiring diagrams, voltage/power specs, UART/ADC/digital interfaces, simulation | Not Started |
| Phase 4 | Sensor Data Reading | ESP32 firmware, sensor acquisition, Python virtual simulator, validation, standardized format, backend comms | Not Started |
| Phase 5 | AQI and Pollution Threshold Logic | Validation, thresholds, PM2.5/PM10 interpretation, CPCB National AQI where valid, educational vs. official labels | Not Started |
| Phase 6 | Alert Generation | Threshold alerts, warning levels, alert history, dashboard warnings, optional LED/buzzer, cooldowns | Not Started |
| Phase 7 | Dashboard Integration | Streamlit dashboard, live readings, PM/temp/humidity/gas status, alerts, device status, auto-refresh | Not Started |
| Phase 8 | Data Logging | SQLite database, schema, timestamps, device ID, historical readings, alert history, data integrity | Not Started |
| Phase 9 | Visualization and Report Generation | Plotly charts, historical trends, min/max/avg stats, CSV export, daily summaries, optional PDF reports | Not Started |
| Phase 10 | GitHub Upload | Repo organization, Git history, README, diagrams, screenshots, setup/simulation/test docs, presentation | Not Started |
