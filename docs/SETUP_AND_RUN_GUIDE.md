# Setup and Run Guide

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Operating Mode:** Simulation-First (Python Virtual Sensor Simulator + FastAPI + SQLite + Streamlit + Plotly)
- **Last Updated:** 2027-01-01

---

## 1. Prerequisites

- **Python 3.11** (tested on `Python 3.11.0`)
- **Git** (local repository on `main`)
- **Windows PowerShell** (commands below use PowerShell syntax; adapt `.venv/bin/python` on Linux/macOS)
- No physical ESP32 board, sensors, or Arduino IDE are required to run the software-based monitoring system.

---

## 2. Environment Setup

```powershell
# Create and activate virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install baseline dependencies
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Optional: copy environment template
Copy-Item .env.example .env
```

---

## 3. Running the Full Stack Locally

Open **three** PowerShell terminals in the repository root.

### Terminal 1 — FastAPI Backend (port `8000`)

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

- Health check: `http://127.0.0.1:8000/api/v1/health`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`
- SQLite DB created automatically at `data/runtime/air_quality.db` (Git-ignored; WAL + `foreign_keys=ON`).

### Terminal 2 — Python Virtual Sensor Simulator

**Finite run (example: 10 readings, 5 s interval):**
```powershell
.\.venv\Scripts\python.exe -m simulator.cli --api-url http://127.0.0.1:8000 --count 10 --interval 5 --seed 42
```

**Continuous run (Ctrl+C to stop):**
```powershell
.\.venv\Scripts\python.exe -m simulator.cli --api-url http://127.0.0.1:8000 --continuous --interval 5 --seed 42
```

**Available scenarios:** `normal`, `moderate`, `hazardous`, `smoke_event`, `temp_humidity_variation` (pass `--scenario <name>`). Minimum interval is `2` seconds (matching the DHT22 hardware timing constraint).

### Terminal 3 — Streamlit + Plotly Dashboard (port `8501`)

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

Open `http://localhost:8501` in your browser to inspect:
- Backend health, SQLite status, telemetry freshness, and device/source details
- Live KPI cards (`PM2.5`, `PM10`, `PM1.0`, `Temperature`, `Relative Humidity`, `Pollution Classification`, `Alert Status`)
- Project-defined educational classification panel (`Official CPCB AQI: Unavailable`)
- Active alerts + **Acknowledge** button + resolved Alert History table
- Historical Plotly charts (`Persisted Telemetry History`)
- **Reports & Exports** (on-demand UTF-8 CSV & TXT downloads)

---

## 4. Direct Report Downloads (Optional CLI)

```powershell
# Export persisted telemetry as 17-column UTF-8 CSV
Invoke-WebRequest "http://127.0.0.1:8000/api/v1/reports/telemetry.csv" -OutFile "telemetry.csv"

# Download 6-section UTF-8 plain-text summary report
Invoke-WebRequest "http://127.0.0.1:8000/api/v1/reports/summary.txt" -OutFile "summary.txt"
```

Optional query filters: `device_id`, `start_time`, `end_time` (inclusive UTC `Z` or `+00:00`, filtered by `received_at`).

---

## 5. Running Automated Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

Verified baseline: **`243 passed, 15 warnings in 11.85s`** (`0 failed`, `0 skipped`; warnings are existing upstream `StarletteDeprecationWarning` notices). All tests use isolated temporary or `:memory:` SQLite databases and never touch `data/runtime/air_quality.db`.

---

## 6. Key Configuration Keys

| Variable | Default | Purpose |
| --- | --- | --- |
| `API_HOST` / `API_PORT` | `127.0.0.1` / `8000` | FastAPI bind host and port |
| `DATABASE_PATH` | `data/runtime/air_quality.db` | SQLite database file path (or `:memory:`) |
| `DATABASE_BUSY_TIMEOUT_MS` | `5000` | SQLite lock wait timeout (ms) |
| `DATABASE_WAL_ENABLED` | `true` | Enable SQLite Write-Ahead Logging |
| `DATABASE_FOREIGN_KEYS` | `true` | Enforce `PRAGMA foreign_keys = ON` |
| `MAX_REPORT_ROWS` | `50000` | Upper bound for CSV/TXT exports (HTTP `413` if exceeded) |
| `DASHBOARD_API_BASE_URL` | `http://127.0.0.1:8000` | Backend base URL for Streamlit dashboard |
| `DASHBOARD_REQUEST_TIMEOUT_SECONDS` | `5.0` | HTTP timeout for dashboard API client |
| `DASHBOARD_REFRESH_INTERVAL_SECONDS` | `5` | Dashboard refresh interval (s) |
| `DASHBOARD_STALE_AFTER_SECONDS` | `30` | Telemetry freshness threshold in dashboard |

---

## 7. Important Technical Notes

- All telemetry from the simulator is tagged `source_type: "simulated"` — **not** physical ESP32 hardware data.
- Project-defined pollution categories (`Good`, `Moderate`, `Poor`, `Very Poor`, `Hazardous`) are **educational** classifications based on PM2.5/PM10 only — **not** official CPCB National AQI.
- Raw `MQ-135` / `MQ-2` signals are broad-response 12-bit indicators — **not** calibrated gas concentrations in ppm.
