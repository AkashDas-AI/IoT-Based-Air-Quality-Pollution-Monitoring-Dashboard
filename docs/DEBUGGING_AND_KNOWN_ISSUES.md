# Debugging and Known Issues

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Active
- **Last Updated:** 2026-12-31

---

## Known Issues Register

| Issue ID | Phase | Component | Description | Severity | Status | Resolution / Workaround |
| --- | --- | --- | --- | --- | --- | --- |
| `ENV-001` | Phase 1 | Arduino IDE | Folder `C:\Users\rishi\AppData\Local\Programs\Arduino IDE` is empty. No executable, Uninstall Registry entry, Start Menu/Desktop shortcut, Appx package, or `arduino-cli` binary was found (prior logs from `2026-08-19` exist in `.arduinoIDE\logs`). | Deferred | Deferred (Future Hardware) | Not required for simulation-first Phase 1; reinstall Arduino IDE 2.x (or use PlatformIO IDE in VS Code) if/when physical hardware integration begins |
| `ENV-002` | Phase 1 | ESP32 Board Package | `Arduino15\packages\esp32\tools` and staged `esp32-core-3.3.11.zip` (46.9 MB) exist, but `packages\esp32\hardware` is missing (`False`), `package_esp32_index.json` is absent, and `arduino-cli.yaml` has `additional_urls: []`. | Deferred | Deferred (Future Hardware) | Not required for simulation-first Phase 1; install/repair official Espressif `esp32` core via Boards Manager before physical ESP32 firmware work |
| `ENV-003` | Phase 1 | Windows `py` Launcher | `py -0p` reports no installed Pythons in sandboxed view | Low | Mitigated | Direct `python` (`3.11.0`) and `.venv\Scripts\python.exe` work reliably |

---

## Hardware Limitations & Constraints Watchlist

| Area | Constraint | Impact | Mitigation Plan |
| --- | --- | --- | --- |
| ESP32 ADC2 | Conflicts with active Wi-Fi driver | Unreliable analog reads while connected to Wi-Fi | Assign analog sensors strictly to ADC1 pins |
| Logic Levels | ESP32 GPIO is 3.3V-only | Potential pin damage from 5V sensor signals | Use voltage dividers or level shifters |
| Sensor Warm-Up | Heater/optical sensors stabilize over time | Noisy or invalid startup readings | Gate telemetry validity behind warm-up timer |
| Power Delivery | Peak current from Wi-Fi + fans/heaters | Brownouts or resets | Use regulated 5V supply and proper decoupling |
| Drift & Aging | Environmental wear impacts sensor accuracy | Gradual bias in pollutant measurements | Track calibration logs in [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md) |

---

## Debugging Session Log

| Date (IST) | Phase | Component | Symptom | Root Cause | Fix Applied | Verified |
| --- | --- | --- | --- | --- | --- | --- |
| 2027-01-01 | Pre-Phase 8 | `simulator/transport.py` | Simulator sent `POST / 404 Not Found` when passed base URL `--api-url http://127.0.0.1:8000` | Transport did not append `/api/v1/readings` | Added `normalize_ingestion_url()` (`b87cd48`) | Yes (`pytest`) |
| 2027-01-01 | Phase 7 – Task 7 | `dashboard/` | Streamlit `1.69.0` deprecation warning for `use_container_width=True` | Deprecated kwarg across 5 widget calls | Replaced with `width="stretch"` (`2f1b9b5`) | Yes (`pytest`) |
| 2027-01-01 | Phase 8 – Task 4 | `backend/app/db/alert_repository.py` | Non-deterministic ordering of alerts resolved within the same second | UUID string tie-break in `ORDER BY resolved_at` | Added `rowid AS _rid` deterministic tie-breaker (`29d5214`) | Yes (`pytest`) |
| 2027-01-01 | Phase 8 – Task 4 | `backend/app/api/routes.py` | Potential in-memory alert state drift if SQLite write failed mid-transaction | Alert engine mutated before DB commit | Caught `sqlite3.Error`, rolled back SQLite, and called `_resync_alert_engine()` (`29d5214`) | Yes (`pytest`) |
