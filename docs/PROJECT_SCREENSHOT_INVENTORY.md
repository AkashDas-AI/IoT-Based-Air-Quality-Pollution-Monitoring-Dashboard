# Project Screenshot Inventory

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Evidence Folders:** `assets/images/` (`11` PNGs) and `assets/circuit_diagrams/` (`1` PNG)
- **Date:** 2027-01-01
- **Summary:** **12 / 14 evidence items captured & verified**, **2 / 14 unavailable / not implemented** (no Wokwi/Tinkercad project; no physical buzzer/LED firmware or hardware).

> **Simulated vs. Physical Hardware Evidence:** All telemetry, alert, dashboard, CSV, TXT, and database screenshots reflect **Python Virtual Sensor Simulator (`source_type: "simulated"`)** data — **not** physical ESP32 Serial Monitor output, calibrated gas ppm measurements, official CPCB AQI values, or real sensor hardware testing. `circuit-diagram.png` is a **planned reference design only**, not a physically assembled or tested circuit.

---

## Captured Evidence (`12` Verified `1920×1080` PNGs)

| # | Evidence Item | Filename & Location | Dimensions / Size | Capture Method | Status | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Project folder | `assets/images/project-folder.png` | `1920×1080` · `70,408 B` | Automated (Pillow tree render) | **captured** | Organized modular repository layout |
| 2 | Circuit diagram | `assets/circuit_diagrams/circuit-diagram.png` | `1920×1080` · `167,825 B` | Automated (Phase 3 spec render) | **captured** | **Planned reference design only** — not physically assembled or tested |
| 3 | Sensor readings | `assets/images/sensor-readings.png` | `1920×1080` · `41,262 B` | Automated (`simulator.cli` stdout) | **captured** | Virtual simulator JSON Lines (`source_type: "simulated"`) — **NOT ESP32 Serial Monitor** |
| 4 | Pollution alert | `assets/images/pollution-alert.png` | `1920×1080` · `94,806 B` | Automated (FastAPI JSON response) | **captured** | Simulated hazardous classification & critical alert creation |
| 5 | Dashboard overview & live measurements | `assets/images/dashboard-overview.png` | `1920×1080` · `360,900 B` | Owner browser capture | **captured** | Shows title, sidebar, `Backend Online`, `DB: sqlite_operational`, `Telemetry Live`, 5 KPI cards, `Good`, `No Alert`, and Pollution Classification (`Official CPCB AQI: Unavailable`) |
| 6 | Dashboard alert history | `assets/images/dashboard-alert-history.png` | `1920×1080` · `666,679 B` | Owner browser capture | **captured** | Shows Pollution Classification, Active Alerts panel, and resolved Alert History table (`ID` + `Full Alert ID`) |
| 7 | Dashboard historical charts & reports | `assets/images/dashboard-historical-charts.png` | `1920×1080` · `315,186 B` | Owner browser capture | **captured** | Shows dark-mode Plotly PM2.5 chart (`Persisted Telemetry History`) and **Reports & Exports** CSV/TXT panel |
| 8 | CSV telemetry log | `assets/images/csv-telemetry-log.png` | `1920×1080` · `63,554 B` | Automated (actual CSV endpoint output) | **captured** | Real exported CSV rows (`13/17` columns shown cleanly; full CSV has all `17`) |
| 9 | TXT summary report | `assets/images/txt-summary-report.png` | `1920×1080` · `109,774 B` | Automated (actual TXT endpoint output) | **captured** | UTF-8 6-section TXT summary with `Official CPCB AQI: UNAVAILABLE` |
| 10 | API documentation | `assets/images/api-documentation.png` | `1920×1080` · `91,148 B` | Automated (`GET /openapi.json` render) | **captured** | Live FastAPI OpenAPI 3.1 endpoint schema |
| 11 | Database records | `assets/images/database-records.png` | `1920×1080` · `88,373 B` | Automated (read-only SQLite snapshot) | **captured** | Real `telemetry_readings`, `alerts`, and `alert_events` rows (isolated temp DB) |
| 12 | System architecture | `assets/images/system-architecture.png` | `1920×1080` · `143,777 B` | Automated (architecture diagram) | **captured** | Simulation-first architecture (deferred ESP32 clearly dashed) |

---

## Unavailable / Not Implemented (`2` Items)

| # | Evidence Item | Status | Reason |
| --- | --- | --- | --- |
| 1 | Wokwi / Tinkercad simulation (`wokwi-simulation.png`) | **unavailable** | No genuine `.wokwi`, `diagram.json`, or Tinkercad project exists in the repository |
| 2 | Buzzer / LED hardware demonstration (`buzzer-led-alert.png`) | **unavailable** | `firmware/esp32/` is empty; no buzzer/LED hardware or firmware implementation exists |

---

## Directory Retention Note

- `assets/screenshots/.gitkeep` is **retained** because it is referenced in `docs/CIRCUIT_SIMULATION_AND_VERIFICATION_STRATEGY.md` as a reserved directory for future circuit/simulation verification captures.
