# Configuration and Dependencies

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 1 Complete – READY FOR REVIEW (Simulation-First Environment Verified; Hardware Tools Deferred)
- **Last Updated:** 2026-12-31

---

## Verified Development Environment (Phase 1)

| Tool | Verified Version / Path | Status |
| --- | --- | --- |
| **Python** | `3.11.0` (`C:\Users\rishi\AppData\Local\Programs\Python\Python311\python.exe`) | Verified |
| **Virtual Environment** | `.venv/` (`Python 3.11.0`, `pip 22.3` inside `.venv`; system `pip 26.1.1`) | Verified |
| **SQLite (built-in)** | `sqlite3 3.38.4` | Verified |
| **Git** | `2.56.1.windows.2` (branch `main`, local only, author `Akash Das`) | Verified |
| **Visual Studio Code** | `1.151.1` (x64) with Python, Pylance, Debugpy, Python Envs, and PlatformIO IDE extensions | Verified |
| **Arduino IDE** *(Deferred — Future Hardware)* | Empty folder `C:\Users\rishi\AppData\Local\Programs\Arduino IDE`; no registry/Start Menu/Appx/PATH exe found | **Deferred / Not Installed (`ENV-001`)** |
| **ESP32 Arduino Package** *(Deferred — Future Hardware)* | `Arduino15\packages\esp32\tools` and staged `esp32-core-3.3.11.zip` exist; `packages\esp32\hardware` missing | **Deferred / Incomplete (`ENV-002`)** |

---

## Python Virtual Environment Setup

Create, activate, install, and verify from the repository root (PowerShell):

```powershell
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Install baseline dependencies
python -m pip install -r requirements.txt

# Verify core imports
python -c "import sqlite3, fastapi, uvicorn, streamlit, plotly, pandas, pydantic, dotenv, pytest, httpx; print('All imports OK')"
```

---

## Installed Dependencies Inventory (Verified in `.venv`)

> Direct baseline dependencies are declared in [../requirements.txt](../requirements.txt). No MQTT packages are installed.

| Component | Package / Library | Verified Version | Purpose | Status |
| --- | --- | --- | --- | --- |
| Backend | `fastapi` | `0.170.8` | HTTP REST API framework | Installed & Verified |
| Backend Server | `uvicorn` | `0.58.0` | ASGI server for FastAPI | Installed & Verified |
| Dashboard | `streamlit` | `1.69.0` | Interactive web dashboard | Installed & Verified |
| Visualization | `plotly` | `6.9.0` | Interactive environmental charts | Installed & Verified |
| Data Processing | `pandas` | `2.3.3` | Tabular analytics & report export | Installed & Verified |
| Validation | `pydantic` | `2.14.4` | Request/response schema validation | Installed & Verified |
| Configuration | `python-dotenv` | `1.2.5` | `.env` configuration loading | Installed & Verified |
| Testing | `pytest` | `9.2.0` | Unit and integration test runner | Installed & Verified |
| HTTP Client | `httpx` | `0.29.0` | Simulator/test HTTP client | Installed & Verified |
| Database | `sqlite3` (stdlib) | `3.38.4` | Built-in SQLite persistence | Verified |
| Firmware (ESP32) | Arduino/ESP32 libraries | — | Deferred to Phase 4 | Pending |

---

## Planned Configuration Areas

| Variable / Setting (Planned) | Category | Purpose | Default / Note |
| --- | --- | --- | --- |
| `APP_ENV` | Runtime | Environment mode (`development`, `testing`, `production`) | TBD |
| `API_HOST` / `API_PORT` | Backend | Bind host and port for FastAPI server | TBD |
| `DATABASE_URL` | Database | Connection string / file path for SQLite database | SQLite baseline (never commit secrets) |
| `MQTT_BROKER_URL` *(optional future)* | Messaging | Optional future broker URL (not used in initial HTTP baseline) | Not used initially |
| `DEVICE_API_KEY` | Security | Shared/per-device authentication token for ingestion | TBD (secret) |
| `LOG_LEVEL` / `LOG_DIR` | Logging | Logging verbosity and output directory | `outputs/logs/` |
| `SIMULATOR_ENABLED` | Simulation | Toggle virtual sensor generator on/off | TBD |
| `SIMULATOR_INTERVAL_SEC` | Simulation | Sampling period for virtual telemetry | TBD |
| `AQI_STANDARD` | AQI Engine | Selected official breakpoint standard | CPCB National AQI (where valid data is available) |
| `ALERT_COOLDOWN_SEC` | Alert Engine | Minimum cooldown window per rule/device | TBD |
| `DEVICE_OFFLINE_TIMEOUT_SEC` | Monitoring | Inactivity duration before marking a node offline | TBD |

---

## Security Hygiene

- Never commit real API keys, Wi-Fi credentials, database passwords, or tokens into source control or documentation.
- Document only placeholder names and descriptions inside `docs/`.
- Maintain a `.env.example` template when backend configuration is implemented. *(Updated in Phase 8 – Task 2: [../.env.example](../.env.example) covering `APP_NAME`, `APP_VERSION`, `API_HOST`, `API_PORT`, `SIMULATOR_*`, `DASHBOARD_*`, and `DATABASE_*` defaults — no secrets. Run UI with `.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py`.)*
