# Project Screenshot Inventory

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Evidence Folder:** `assets/images/`
- **Date:** 2027-01-01
- **Summary:** **8 / 15 captured automatically**, **4 / 15 manually required (live browser Streamlit WebSocket render)**, **3 / 15 unavailable (no physical hardware / Wokwi / schematic image yet)**.

> **Simulated vs. Physical Hardware Evidence:** All captured telemetry, alert, CSV, TXT, and database images were generated using the **Python Virtual Sensor Simulator (`source_type: "simulated"`)** against an **isolated temporary SQLite database**. None of these images represent physical ESP32 Serial Monitor output, calibrated gas ppm measurements, official CPCB AQI values, or real sensor hardware testing.

---

## Inventory Table

| # | Filename | Location | Dimensions / Size | Capture Method | Status | Description & Limitations |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `project-folder.png` | `assets/images/project-folder.png` | `1920×1080` · `70,408 B` | Automated (Pillow render of live repo tree) | **captured** | Organized modular repository layout (`.venv`, `.git`, caches excluded) |
| 2 | `circuit-diagram.png` | `assets/circuit_diagrams/` (empty) | — | N/A | **unavailable** | No schematic image/PDF exists yet (only Markdown/Mermaid planning in `docs/COMPLETE_CIRCUIT_ARCHITECTURE.md`) |
| 3 | `wokwi-simulation.png` | — | — | N/A | **unavailable** | No `.wokwi`, `diagram.json`, or Tinkercad project exists in this repository |
| 4 | `sensor-readings.png` | `assets/images/sensor-readings.png` | `1920×1080` · `41,262 B` | Automated (actual `simulator.cli` stdout) | **captured** | Real virtual simulator JSON Lines telemetry (`--count 4 --interval 2 --seed 42`); **NOT ESP32 Serial Monitor** |
| 5 | `pollution-alert.png` | `assets/images/pollution-alert.png` | `1920×1080` · `94,806 B` | Automated (real FastAPI `POST /api/v1/readings` JSON) | **captured** | Actual hazardous classification & critical alert creation payload (`PM2.5=325.0`, `PM10=465.0`) |
| 6 | `buzzer-led-alert.png` | — | — | N/A | **unavailable** | `firmware/esp32/` is empty; no buzzer/LED hardware or simulation implementation exists |
| 7 | `dashboard-overview.png` | — | — | Manual browser capture required | **manually required** | Headless Chrome `--virtual-time-budget` exited before Streamlit WebSocket hydration completed (incomplete blank/loading slices were deleted) |
| 8 | `dashboard-live-measurements.png` | — | — | Manual browser capture required | **manually required** | Requires interactive browser session after Streamlit WebSocket hydration |
| 9 | `dashboard-historical-charts.png` | — | — | Manual browser capture required | **manually required** | Requires interactive browser session to render live Plotly WebGL/SVG canvas |
| 10 | `dashboard-alert-history.png` | — | — | Manual browser capture required | **manually required** | Requires interactive browser session to render resolved alert table |
| 11 | `csv-telemetry-log.png` | `assets/images/csv-telemetry-log.png` | `1920×1080` · `63,554 B` | Automated (actual `GET /api/v1/reports/telemetry.csv` output) | **captured** | Real exported CSV rows (`13` of `17` columns shown cleanly at `1920×1080`; full CSV contains all `17` columns) |
| 12 | `txt-summary-report.png` | `assets/images/txt-summary-report.png` | `1920×1080` · `109,774 B` | Automated (actual `GET /api/v1/reports/summary.txt` output) | **captured** | Real UTF-8 6-section TXT summary report with `Official CPCB AQI: UNAVAILABLE` |
| 13 | `api-documentation.png` | `assets/images/api-documentation.png` | `1920×1080` · `91,148 B` | Automated (actual live `GET /openapi.json` render) | **captured** | Live FastAPI OpenAPI 3.1 endpoint schema (Swagger UI CDN assets blocked in offline sandbox) |
| 14 | `database-records.png` | `assets/images/database-records.png` | `1920×1080` · `88,373 B` | Automated (read-only SQLite `SELECT` snapshot) | **captured** | Actual rows from `telemetry_readings`, `alerts`, and `alert_events` on isolated temp DB |
| 15 | `system-architecture.png` | `assets/images/system-architecture.png` | `1920×1080` · `143,777 B` | Automated (architecture diagram generated from verified components) | **captured** | Simulation-first architecture diagram (dashed box clearly marks deferred ESP32 hardware) |

---

## Capturing the 4 Manual Streamlit Browser Screenshots

When ready, launch the backend and dashboard locally in two terminals and capture the 4 views at `1920×1080`:

```powershell
# Terminal 1: FastAPI backend
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Streamlit dashboard
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Save captures to `assets/images/`:
- `dashboard-overview.png`
- `dashboard-live-measurements.png`
- `dashboard-historical-charts.png`
- `dashboard-alert-history.png`
