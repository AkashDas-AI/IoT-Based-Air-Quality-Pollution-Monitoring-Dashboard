# System Architecture

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 8 – Task 6 Implemented & Verified (Simulation-First + FastAPI + SQLite + Streamlit + Plotly; Hardware Deferred)
- **Last Updated:** 2027-01-01

---

## Architectural Overview

The platform follows a layered IoT architecture separating physical/virtual data acquisition, network transport, backend processing, persistent storage, and interactive visualization.

```mermaid
flowchart LR
    subgraph Edge["Edge / Source Layer"]
        Sensors["Environmental Sensors"]
        ESP32["ESP32 Microcontroller"]
        Sim["Virtual Sensor Simulator"]
        Sensors --> ESP32
    end

    subgraph Backend["Backend & Processing Layer (FastAPI)"]
        API["FastAPI REST Gateway"]
        Validate["Validation & Normalization"]
        AQI["AQI & Threshold Engine"]
        Alerts["Alert Generation Service"]
        Logger["Data Logging System"]
        Reports["Report Generator"]
    end

    subgraph Storage["Persistence Layer"]
        DB["SQLite Database"]
        Logs["Log Files / Audit Store"]
    end

    subgraph Presentation["Presentation Layer"]
        Dashboard["Streamlit + Plotly Dashboard"]
    end

    ESP32 -->|"HTTP REST"| API
    Sim -->|"HTTP REST"| API
    API --> Validate
    Validate --> DB
    Validate --> AQI
    Validate --> Logger
    Logger --> Logs
    AQI --> DB
    AQI --> Alerts
    Alerts --> DB
    Dashboard <-->|"HTTP REST (auto-refresh)"| API
    API --> Reports
    Reports --> DB
```

---

## Architectural Layers

| Layer | Responsibilities | Related Documentation |
| --- | --- | --- |
| **Edge / Source Layer** | Physical sensor sampling on ESP32 and software-based virtual telemetry generation | [HARDWARE_AND_CIRCUIT_DESIGN.md](HARDWARE_AND_CIRCUIT_DESIGN.md), [VIRTUAL_SENSOR_SIMULATION.md](VIRTUAL_SENSOR_SIMULATION.md) |
| **Communication Layer** | Secure, reliable transport of telemetry packets and device health heartbeats (protocol to be finalized) | [DATA_FLOW_AND_LOGGING.md](DATA_FLOW_AND_LOGGING.md), [API_REFERENCE.md](API_REFERENCE.md) |
| **Backend & Processing Layer** | Schema validation, unit calibration, AQI computation, threshold evaluation, alerting, logging, and report generation | [BACKEND_MODULES.md](BACKEND_MODULES.md), [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md) |
| **Persistence Layer** | Structured storage of devices, sensors, time-series readings, AQI snapshots, alerts, and calibration logs | [DATABASE_DESIGN.md](DATABASE_DESIGN.md) |
| **Presentation Layer** | Real-time KPIs, historical charts, alert feed, device status, and report exports | [FRONTEND_DASHBOARD.md](FRONTEND_DASHBOARD.md) |

---

## High-Level Module Map

- **Device & Firmware Module:** Reads environmental sensors on ESP32, applies local smoothing/calibration offsets, and transmits structured payloads.
- **Virtual Simulator Module:** Generates realistic and fault-scenario telemetry matching the exact ingestion contract used by ESP32 nodes.
- **Ingestion & Validation Module:** Authenticates sources, validates payloads, attaches server timestamps, and routes readings downstream.
- **AQI & Alert Engine:** Translates raw pollutant concentrations into AQI values, classifies air quality bands, and raises deduplicated alerts.
- **Data Logging Module:** Captures telemetry audit trails, system events, error traces, and operational diagnostics.
- **Report Generation Module:** Aggregates time-range readings into downloadable summaries and structured exports.
- **Dashboard Frontend Module:** Connects to backend APIs to display live readings, trends, active alerts, and device health.

---

## Design Decisions Log

| Decision Area | Current Selection | Status | Notes |
| --- | --- | --- | --- |
| Edge Microcontroller | ESP32 | Planned | Programmed via Arduino IDE / C++ |
| Sensors | MQ-135, DHT22, PMS5003 (optional MQ-2, OLED, LEDs, buzzer) | Planned | Broad-response MQ sensors are not calibrated ppm devices |
| Sensor Transport Protocol | HTTP REST (initially) | Planned | MQTT deferred as an optional later enhancement |
| Virtual Simulation | Python HTTP simulator | Planned | Uses the exact same ingestion contract as ESP32 |
| Backend Framework | Python + FastAPI | Planned | REST API with validation and processing |
| Database Engine | SQLite | Planned | Stores historical readings, alerts, and device metadata |
| Frontend Framework | Streamlit + Plotly | Planned | Interactive monitoring dashboard and visualizations |
| Version Control | Git + GitHub | Planned | Configured in Phase 1 / published in Phase 10 |
