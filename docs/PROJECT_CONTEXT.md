# Project Context

- **Project Title:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Project Author:** Akash Das
- **Category:** Internet of Things (IoT), Environmental Monitoring, Embedded Systems, Python Development, Data Analytics, and Dashboard Development
- **Current Phase:** Phase 1 – Environment Setup (Completed – Ready for Review; Phase 2 Not Started)
- **Last Updated:** 2026-12-31

---

## Project Objective

Develop an end-to-end IoT-based air quality and pollution monitoring system that collects environmental measurements through physical ESP32-connected sensors or a Python virtual sensor simulator, processes measurements through a FastAPI backend, evaluates configured pollution thresholds, generates alerts, stores historical readings in SQLite, and presents live insights, trends, and downloadable reports through a Streamlit and Plotly dashboard.

---

## Mandatory Ten-Phase Roadmap

1. **Phase 1 – Environment Setup:** Python, VS Code, Arduino IDE/ESP32 support, Git/GitHub, app directory structure, Python dependencies, environment verification. *(Completed – Ready for Review; see `EXECUTION_LOG.md` & `DEBUGGING_AND_KNOWN_ISSUES.md` for Arduino/ESP32 verification notes)*
2. **Phase 2 – Sensor and Component Selection:** ESP32, MQ-135, DHT22, PMS5003, optional MQ-2, optional OLED/LEDs/buzzer, specs, compatibility, virtual equivalents. *(Not Started)*
3. **Phase 3 – Circuit Design and Simulation:** Circuit architecture, GPIO pin assignments, wiring diagrams, voltage/power specs, UART/ADC/digital interfaces, simulation where supported. *(Not Started)*
4. **Phase 4 – Sensor Data Reading:** ESP32 firmware, sensor initialization and acquisition, Python virtual sensor simulator, validation, standardized payload, backend communication. *(Not Started)*
5. **Phase 5 – AQI and Pollution Threshold Logic:** Data validation, threshold configuration, PM2.5/PM10 interpretation, CPCB National AQI methodology where valid, educational vs. official classification separation, invalid-reading handling. *(Not Started)*
6. **Phase 6 – Alert Generation:** Threshold alerts, warning levels, alert history, dashboard warnings, optional LED/buzzer alerts, cooldowns, duplicate prevention. *(Not Started)*
7. **Phase 7 – Dashboard Integration:** Streamlit dashboard, current readings, PM2.5/PM10, temperature/humidity, gas sensor response, pollution status, alerts, device status, auto-refresh. *(Not Started)*
8. **Phase 8 – Data Logging:** SQLite database, schema, timestamps, device ID, historical readings, alert history, validation and integrity. *(Not Started)*
9. **Phase 9 – Visualization and Report Generation:** Plotly charts, historical trends, min/max/avg statistics, CSV export, daily summaries, optional PDF reports. *(Not Started)*
10. **Phase 10 – GitHub Upload:** Repository organization, Git history, README, architecture/circuit diagrams, screenshots, installation/simulation/testing docs, final presentation. *(Not Started)*

---

## Locked Baseline Technology Stack

| Layer | Baseline Technology | Status |
| --- | --- | --- |
| **Hardware** | ESP32, MQ-135, DHT22, PMS5003, optional MQ-2, optional OLED/LEDs/buzzer | Planned |
| **Firmware** | Arduino IDE, C/C++, ESP32 libraries, HTTP initially (MQTT optional later) | Planned |
| **Virtual Simulation** | Python synthetic time-varying sensor simulator via HTTP API | Planned |
| **Backend** | Python, FastAPI REST API, input validation, data processing | Planned |
| **Database** | SQLite | Planned |
| **Dashboard** | Streamlit, Plotly | Planned |
| **Version Control** | Git, GitHub | Planned |

---

## Operating Modes & Deployment Scope

- **Mode A – Virtual Simulation Mode:** Full software-only workflow using the Python simulator (repeatable Scenarios A–E) feeding the **same** FastAPI backend, SQLite database, threshold/alert engine, and Streamlit dashboard.
- **Mode B – Physical Hardware Mode:** Real ESP32 sensor node transmitting via Wi-Fi/HTTP to the **same** backend API, database, and dashboard.
- **Deployment Scope:** Local Streamlit + Plotly dashboard operation is part of the baseline implementation. Cloud hosting/deployment is an optional future enhancement; ThingSpeak and Blynk are **not** mandatory dependencies. The app must never be described as cloud-hosted until deployed and tested.
- **Report Generation:** Planned baseline exports in **CSV** and plain-text **TXT** from actual stored SQLite readings (PDF optional future enhancement). See [REPORT_GENERATION.md](REPORT_GENERATION.md).

---

## Mandatory Engineering & Accuracy Rules

- **Sensor Accuracy:** MQ-135 and MQ-2 are broad-response gas sensors; raw ADC values must **never** be reported as calibrated ppm without a validated calibration method. DHT22 measures temperature and relative humidity. PMS5003 estimates PM1.0, PM2.5, and PM10. Document warm-up and calibration limits.
- **Electrical Safety:** ESP32 GPIO is **3.3V logic and not 5V tolerant**. Verify sensor outputs, apply voltage scaling where needed, size power rails properly, and share common ground.
- **AQI Accuracy:** Follow CPCB National AQI methodology when computing official Indian AQI. Never invent official AQI values or compute official AQI from MQ ADC values. Clearly distinguish educational threshold classifications from official AQI.
- **Honest Status:** Never claim planned features are implemented or physical sensors are tested when only documentation or simulation exists.
- **Continuity & Documentation:** Keep all technical documentation inside `docs/`, maintain `docs/README.md` and `docs/DOCUMENTATION_INDEX.md`, attribute authorship to **Akash Das**, and wait for explicit approval before starting each phase.

---

## Current Execution Boundary

- **Completed:** Phase 1 (environment inspection, `.venv`, `requirements.txt`, baseline Python packages, 18 organizational directories with `.gitkeep`, root `README.md`, `.gitignore` hygiene, and local Git commits).
- **Not Authorized Yet:** Phase 2 (sensor & component selection) and any application code implementation.
- **Code Status:** Zero firmware, simulator, backend, database, or dashboard source code exists yet.
