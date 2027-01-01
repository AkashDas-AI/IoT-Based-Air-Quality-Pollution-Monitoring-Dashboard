# Frontend Dashboard

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 7 – Task 4 Implemented (`dashboard/app.py`, status panel, 7 KPI cards, pollution panel — [DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md](DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md); charts & full alert widgets deferred to Task 5)
- **Last Updated:** 2027-01-01

---

## Overview

This document describes the architecture of the **Streamlit + Plotly** monitoring dashboard, how it connects to the FastAPI backend via HTTP REST, required display fields, Plotly visualizations, alert widget behavior, report export integration, deployment scope, and required screenshot evidence.

---

## Cloud & Deployment Clarification

- **Baseline Architecture:** The approved primary dashboard is a **local** Streamlit + Plotly web application connected to FastAPI and SQLite.
- **No Third-Party IoT Cloud Lock-In:** ThingSpeak and Blynk are **not** mandatory dependencies.
- **Optional Future Enhancement:** Cloud hosting or remote deployment may be added in the future, but the application must **never** be described as cloud-hosted until deployment is actually completed and tested.

---

## Backend Connectivity Plan

- **HTTP REST Client:** Fetches dashboard state, device registry, historical time-series data, alert history, calibration records, and report exports from the FastAPI backend.
- **Live Updates:** Uses periodic auto-refresh over HTTP REST within Streamlit. *(Optional future enhancement: WebSocket push streaming is not part of the initial baseline.)*
- **Source Clarity:** Clearly labels `esp32` (physical hardware) vs. `simulated` (virtual) readings across KPIs, charts, tables, and exported reports.
- **Resilience:** Displays connection health indicators, loading states, stale-data warnings, and graceful error banners on API loss.

---

## Required Dashboard Fields

| # | Field | Unit / Format | Technical & Accuracy Rule |
| --- | --- | --- | --- |
| 1 | Air quality value | Index or educational score / `N/A` | Display official AQI **only** when valid inputs and CPCB National AQI methodology apply. Label any educational score explicitly as project-defined. Never label raw MQ-135 ADC values as AQI or calibrated ppm. |
| 2 | PM2.5 concentration | µg/m³ | Particulate concentration estimate (PMS5003 or simulated) |
| 3 | PM10 concentration | µg/m³ | Particulate concentration estimate (PMS5003 or simulated) |
| 4 | Temperature | °C | Ambient temperature (DHT22 or simulated) |
| 5 | Relative humidity | %RH | Relative humidity (DHT22 or simulated) |
| 6 | Pollution category / status | Label (e.g., Normal, Warning, High, Hazardous) | Clearly distinguish educational threshold bands from official AQI categories |
| 7 | Alert status | Active / None + Severity | Indicates current triggered rule and severity |
| 8 | Device or data-source status | Online/Offline + `esp32` / `simulated` | Separates physical ESP32 nodes from virtual simulation |
| 9 | Latest measurement timestamp | ISO 8601 / readable local time | Identifies freshness of the displayed reading |

---

## Planned Plotly Visualizations

All charts should support historical time-range selection and display **clearly labeled axes, units, timestamps, and legends**:

- **PM2.5 Historical Trend** (µg/m³ over time with optional threshold lines)
- **PM10 Historical Trend** (µg/m³ over time with optional threshold lines)
- **Temperature Trend** (°C over time)
- **Humidity Trend** (%RH over time)
- **Air-Quality Indicator Trend** (displayed only when valid inputs exist; clearly labeled official vs. educational)
- **Pollution Category and Alert History** (timeline/bar or summary view of triggered categories and alerts)

---

## Alert Widget Setup (Planned)

The dashboard alert section must display:

- **Current alert status** (Normal / active alert state)
- **Alert severity** (`Normal`, `Warning`, `High`, `Hazardous` where supported by configured classification)
- **Triggering measurement** (parameter name and observed value with unit)
- **Threshold or rule** that triggered the alert
- **Timestamp** of trigger (and resolution when cleared)
- **Alert history** table with filtering

Repeated misleading alerts must be prevented via cooldown windows and duplicate-alert handling managed by the backend alert engine (see [AQI_AND_ALERT_ENGINE.md](AQI_AND_ALERT_ENGINE.md)).

---

## Planned Dashboard Views & Components

| View / Component | Purpose | Backend Source (Planned) |
| --- | --- | --- |
| **Overview / Live Monitor** | All 9 required fields, status banner, active alert widget | `/api/aqi/current`, `/api/telemetry/latest` (auto-refresh) |
| **Pollutant Trends & Charts** | Plotly historical graphs with range filters and threshold overlays | `/api/telemetry/history`, `/api/aqi/trends` |
| **Alerts Center** | Current alert status, severity, rule, triggering value, alert history, acknowledge action | `/api/alerts`, `PATCH /api/alerts/{id}` |
| **Devices & Sensors** | Connected ESP32 and virtual node status, last seen timestamps, health diagnostics | `/api/devices` |
| **Virtual Simulator Panel** | Optional control/status view for Scenarios A–E | `/api/simulator/status`, `/api/simulator/control` |
| **Calibration View** | View/record sensor calibration offsets and history | `/api/calibration/{sensor_id}` |
| **Reports & Exports** | Select range/device/source and export **CSV** or **TXT** (PDF optional) | `/api/reports/export` |

---

## Report Generation Integration

The dashboard will connect to the report generation workflow documented in [REPORT_GENERATION.md](REPORT_GENERATION.md), enabling downloads of **CSV** and plain-text **TXT** reports (PDF optional future enhancement) built exclusively from stored SQLite readings.

---

## Required Dashboard Screenshots (Final Project Evidence)

> Screenshots must capture **actual running application output**. Never use mockups as proof of implemented functionality.

- Full dashboard overview
- Current sensor readings (all 9 required fields visible)
- Pollution status and alert widget (normal and triggered states)
- PM2.5 and PM10 historical graphs
- Temperature and humidity graphs
- Historical data view / table
- Report / export interface (CSV and TXT download workflow)
