# Debugging and Known Issues

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Active
- **Last Updated:** 2026-12-31

---

## Known Issues Register

| Issue ID | Phase | Component | Description | Severity | Status | Resolution / Workaround |
| --- | --- | --- | --- | --- | --- | --- |
| `ENV-001` | Phase 1 | Arduino IDE | Folder `C:\Users\rishi\AppData\Local\Programs\Arduino IDE` is empty. No executable, Uninstall Registry entry, Start Menu/Desktop shortcut, Appx package, or `arduino-cli` binary was found (prior logs from `2026-08-19` exist in `.arduinoIDE\logs`). | High (for hardware workflow) | Open | Manually reinstall Arduino IDE 2.x from https://www.arduino.cc/en/software (or approve PlatformIO IDE in VS Code as firmware toolchain) |
| `ENV-002` | Phase 1 | ESP32 Board Package | `Arduino15\packages\esp32\tools` and staged `esp32-core-3.3.11.zip` (46.9 MB) exist, but `packages\esp32\hardware` is missing (`False`), `package_esp32_index.json` is absent, and `arduino-cli.yaml` has `additional_urls: []`. Cannot run Boards Manager without Arduino IDE / `arduino-cli`. | High (for hardware workflow) | Open | After installing Arduino IDE (or `arduino-cli`), add the Espressif board index URL (`https://espressif.github.io/arduino-esp32/package_esp32_index.json`) and install/repair `esp32` via Boards Manager, then verify board selection |
| `ENV-003` | Phase 1 | Windows `py` Launcher | `py -0p` reports no installed Pythons in sandboxed view | Low | Mitigated | Direct `python` (`3.11.0`) and `.venv\Scripts\python.exe` work reliably |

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
