# Virtual Sensor Simulation

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 4 – Task 1 Implemented & Tested (Standalone Acquisition Only; Backend/UI Pending)
- **Last Updated:** 2027-01-01

---

## Purpose

The Python virtual sensor simulator enables full end-to-end development, testing, dashboard validation, threshold verification, and report testing **without requiring physical ESP32 hardware**. It sends telemetry over **HTTP REST** to the **FastAPI** backend using the exact same data contract as physical ESP32 nodes.

> **Implementation Status (Phase 4 – Tasks 1–3):** Standalone virtual sensor acquisition (`simulator/`), telemetry validation (`simulator/validation.py`), and monotonic sampling scheduler (`simulator/scheduler.py` + CLI) are **implemented and unit-tested**. See [VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md](VIRTUAL_SENSOR_ACQUISITION_IMPLEMENTATION.md), [SENSOR_READING_VALIDATION.md](SENSOR_READING_VALIDATION.md), and [SENSOR_SAMPLING_AND_SCHEDULING.md](SENSOR_SAMPLING_AND_SCHEDULING.md). HTTP transmission to FastAPI, SQLite persistence, alerts, and dashboard integration remain pending subsequent tasks/phases.

---

## Operating Principle

- Generates synthetic, time-varying environmental measurements (PM2.5, PM10, gas-response index, temperature, humidity).
- Tags every generated payload with `source_type: "simulated"` so synthetic readings remain strictly distinguishable from physical hardware telemetry in SQLite, logs, the dashboard, and exported reports.
- Supports configurable sampling intervals and repeatable scenario activation.

---

## Required Simulation Scenarios

### Scenario A – Normal Air Quality
- Generate normal baseline environmental measurements.
- Maintain relatively stable temperature and relative humidity.
- Display normal pollution status on the dashboard.
- Do **not** trigger an alert unless configured rules require one.

### Scenario B – Moderate Pollution
- Increase particulate (PM2.5 / PM10) or configured pollution-related measurements.
- Display the corresponding project-defined pollution category.
- Trigger warnings when configured thresholds are exceeded.

### Scenario C – Smoke or Gas Leakage Simulation
- Simulate a sudden spike in pollution-related readings.
- Demonstrate gas sensor response and/or particulate increases.
- Trigger the appropriate configured alert.
- Clearly label the event as a **simulated scenario**.
- *Accuracy note:* Do **not** claim that a simulated gas reading identifies a specific gas or accurately measures its concentration.

### Scenario D – Hazardous Pollution Simulation
- Generate substantially elevated pollution-related measurements.
- Demonstrate hazardous classification according to configured project thresholds.
- Display a high-priority warning on the dashboard.
- Record the event in alert history and sensor logs.
- *Accuracy note:* Do **not** present educational/project thresholds as official AQI classifications.

### Scenario E – Temperature and Humidity Variation
- Simulate rising and falling temperatures.
- Simulate changing relative humidity.
- Display the variations on the Streamlit + Plotly temperature and humidity trend graphs.
- Persist the corresponding readings in SQLite.

---

## End-to-End Simulation Output Checklist

Every scenario must eventually demonstrate all nine stages:

1. Scenario selection or activation.
2. Generation of sensor measurements.
3. Transmission to the FastAPI backend via HTTP REST.
4. Data validation and processing.
5. Storage in the SQLite database.
6. Streamlit dashboard update.
7. Alert generation where applicable.
8. Historical Plotly graph update.
9. Sensor log availability (and exportable CSV/TXT data).

---

## Required Evidence & Screenshots

### Virtual Simulation Evidence
- Normal simulation output (Scenario A)
- Moderate pollution output (Scenario B)
- Smoke/gas leakage simulation output (Scenario C)
- Hazardous pollution simulation output (Scenario D)
- Temperature and humidity variation output (Scenario E)
- Alert generation output
- Updated Streamlit dashboard
- Historical Plotly graphs
- Saved CSV / TXT / log files

### Physical vs. Virtual Evidence Separation
- For **physical hardware testing**, capture **ESP32 Serial Monitor** screenshots showing actual sensor output.
- For **virtual simulation testing**, capture **simulator console/log output** instead.
- Never present virtual simulator output as physical ESP32 Serial Monitor evidence.
