# AQI and Alert Engine

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Planned
- **Last Updated:** 2026-12-31

---

## Overview

This document defines how raw pollutant concentrations are transformed into standardized Air Quality Index (AQI) scores, classified into severity bands, and evaluated by the alert generation system.

---

## AQI Calculation Methodology (Planned)

The standard sub-index linear interpolation formula will be used for each pollutant:

$$I_p = \frac{I_{\text{high}} - I_{\text{low}}}{C_{\text{high}} - C_{\text{low}}} (C_p - C_{\text{low}}) + I_{\text{low}}$$

Where:
- $C_p$ is the measured (or averaged) concentration of pollutant $p$.
- $C_{\text{low}}$ and $C_{\text{high}}$ are the breakpoint concentrations bounding $C_p$.
- $I_{\text{low}}$ and $I_{\text{high}}$ are the corresponding index values.
- Overall AQI is taken as the maximum sub-index across all valid monitored pollutants: $\text{AQI} = \max(I_p)$.
- The pollutant producing the highest sub-index is recorded as the **dominant pollutant**.

> **AQI Accuracy Rule:** When implementing Indian AQI, follow the applicable **CPCB National AQI** methodology, including pollutant-specific breakpoints, averaging periods, and data validity requirements. Do **not** invent official AQI values using arbitrary thresholds, and do **not** calculate official AQI from MQ-135/MQ-2 raw ADC values. Always clearly distinguish **educational/simulated threshold classifications** from **official AQI** values.

---

## Pollution Severity Bands (Baseline Reference)

| State | Severity Level | Dashboard Indicator | Alert Eligibility |
| --- | --- | --- | --- |
| **Normal** | Good / Normal | Green | No alert |
| **Warning** | Moderate / Elevated | Yellow / Orange | Warning alert when configured threshold exceeded |
| **High** | Poor / Very Poor | Red | High-priority alert |
| **Hazardous** | Severe / Hazardous | Maroon / Purple | Critical/Hazardous alert + high-priority banner |

> Educational or project-defined threshold classifications must always be labeled clearly so they are never confused with official CPCB National AQI categories.

---

## Alert Generation System Design (Planned)

Each recorded alert must capture:
- Alert status (`ACTIVE`, `ACKNOWLEDGED`, `RESOLVED`)
- Severity (`Normal`, `Warning`, `High`, `Hazardous`)
- Triggering measurement (parameter name, observed value, and unit)
- Threshold or rule that triggered the alert
- Trigger timestamp (and resolution timestamp when cleared)
- Device/source identifier (`hardware` vs. `simulated`)

### Alert Types
- **Pollutant Threshold Alert:** Triggered when a pollutant concentration or computed AQI exceeds configured warning/critical limits.
- **Sustained Breach Alert:** Optional persistence rule requiring a threshold breach across consecutive readings or a time window before alerting.
- **Sensor Fault Alert:** Triggered by repeated invalid packets, checksum failures, stuck values, or out-of-bounds readings.
- **Device Offline Alert:** Triggered when no heartbeat or telemetry arrives within the configured timeout period.

### Deduplication & Cooldown
- Prevent alert flooding by enforcing a per-device, per-rule cooldown window.
- Track alert lifecycle states: `ACTIVE` -> `ACKNOWLEDGED` -> `RESOLVED`.
- Auto-resolve threshold alerts once readings return safely below recovery hysteresis thresholds.

### Alert Processing Flow

```mermaid
flowchart LR
    Reading["Validated Reading / AQI"] --> Eval["Evaluate Rules & Hysteresis"]
    Eval --> Breach{"Threshold Breached?"}
    Breach -- "No" --> CheckClear{"Active Alert Exists?"}
    CheckClear -- "Yes" --> Resolve["Mark Alert RESOLVED"]
    CheckClear -- "No" --> Done["No Action"]
    Breach -- "Yes" --> Cooldown{"In Cooldown / Duplicate?"}
    Cooldown -- "Yes" --> Suppress["Update Count & Suppress"]
    Cooldown -- "No" --> Create["Create Alert & Dispatch Notification"]
```

### Notification Channels (Planned)
- In-dashboard live alert banner and alert history table.
- Optional future channels (email, webhook, SMS, or push notifications) as decided in later phases.
