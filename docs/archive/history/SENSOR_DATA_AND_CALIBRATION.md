# Sensor Data and Calibration

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Planned
- **Last Updated:** 2026-12-31

---

## Overview

This document explains how environmental measurements are collected from connected sensors, converted from raw electrical signals into standard engineering units, filtered for noise, compensated for environmental conditions, and calibrated over time.

> **Sensor Accuracy Rule:** MQ-135 is a broad-response gas sensor (not a selective or calibrated CO2 device), and MQ-2 is a broad-response combustible gas/smoke sensor. Raw MQ ADC values must **never** be reported as gas concentrations in ppm without a validated calibration method. DHT22 provides temperature and relative humidity. PMS5003 provides particulate matter estimates (PM1.0, PM2.5, PM10).

---

## Environmental Measurement Acquisition

| Parameter | Unit | Source Signal | Sampling Strategy (Planned) | Notes |
| --- | --- | --- | --- | --- |
| PM2.5 | µg/m³ | Optical scattering (UART frame) | Periodic burst / rolling average | Validate frame checksum before accepting |
| PM10 | µg/m³ | Optical scattering (UART frame) | Periodic burst / rolling average | Validate frame checksum before accepting |
| CO2 | ppm | NDIR / photoacoustic (I2C/UART) | Periodic sample | Track baseline auto-calibration status |
| CO / VOCs / Gas | ppm or index | Analog resistance / voltage (ADC) | Multisampling + median filter | Requires warm-up period and divider scaling |
| Temperature | °C | Digital / I2C sensor | Periodic sample | Used for environmental compensation |
| Relative Humidity | %RH | Digital / I2C sensor | Periodic sample | Used for environmental compensation |
| Barometric Pressure (Optional) | hPa | I2C sensor | Periodic sample | Optional ambient context |

---

## Signal Processing Pipeline

1. **Raw Capture:** Read raw ADC integer, UART packet, or I2C register values from the sensor driver.
2. **Integrity Check:** Verify checksums (UART/I2C), physical range bounds, and sensor warm-up completion flags.
3. **Noise Reduction:** Apply multisampling, trimmed mean, or moving median filtering to suppress transient spikes.
4. **Unit Conversion:** Convert raw readings into calibrated engineering units (µg/m³, ppm, °C, %RH).
5. **Compensation:** Apply temperature and humidity compensation factors where applicable.
6. **Quality Tagging:** Attach data quality flags (`valid`, `warming_up`, `suspect`, `fault`, or `simulated`).

---

## Calibration Procedure (Planned)

### Baseline / Zero Calibration
- Place sensors in a stable, known clean-air reference environment.
- Allow full electrical and thermal warm-up before capturing baseline samples.
- Record baseline voltage/resistance (`R0` or zero offset) and store it in calibration metadata.

### Span / Reference Comparison
- Compare sensor output against a reference meter or trusted ambient baseline where available.
- Calculate slope (`scale_factor`) and intercept (`offset`) correction terms:
  - `calibrated_value = (raw_engineering_value * scale_factor) + offset`
- Verify post-calibration readings across typical operating ranges before committing values to production configuration.

---

## Calibration Records Register

> No sensors have been physically calibrated yet. Record each calibration session below during hardware execution.

| Date | Sensor ID | Parameter | Baseline / Reference | Offset | Scale Factor | Operator | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | Akash Das | Pending hardware integration |
