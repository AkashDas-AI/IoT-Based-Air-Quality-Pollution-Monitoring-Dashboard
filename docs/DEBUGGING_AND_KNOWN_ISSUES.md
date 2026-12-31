# Debugging and Known Issues

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Active
- **Last Updated:** 2026-12-30

---

## Known Issues Register

> No application issues exist yet because implementation has not started. Track every defect, bug, or anomaly here as development progresses.

| Issue ID | Phase | Component | Description | Severity | Status | Resolution / Workaround |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | No application issues logged yet | — | — | Pre-implementation baseline |

---

## Hardware Limitations & Constraints Watchlist

| Area | Constraint | Impact | Mitigation Plan |
| --- | --- | --- | --- |
| ESP32 ADC2 | Conflicts with active Wi-Fi driver | Unreliable analog reads while connected to Wi-Fi | Assign analog sensors strictly to ADC1 pins |
| Logic Levels | ESP32 GPIO is 3.3V-only | Potential pin damage from 5V sensor signals | Use voltage dividers or level shifters |
| Sensor Warm-Up | Heater/optical sensors stabilize over time | Noisy or invalid startup readings | Gate telemetry validity behind warm-up timer |
| Power Delivery | Peak current from Wi-Fi + fans/heaters | Brownouts or resets | Use regulated 5V supply and proper decoupling |
| Drift & Aging | Environmental wear impacts sensor accuracy | Gradual bias in pollutant measurements | Track calibration logs in [SENSOR_DATA_AND_CALIBRATION.md](SENSOR_DATA_AND_CALIBRATION.md) |

---

## Debugging Session Log

| Date (IST) | Phase | Component | Symptom | Root Cause | Fix Applied | Verified |
| --- | --- | --- | --- | --- | --- | --- |
| — | — | — | None recorded yet | — | — | — |
