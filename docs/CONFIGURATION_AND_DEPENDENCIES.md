# Configuration and Dependencies

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Final Baseline Verified** (Phases 1–9 Completed and Approved; Hardware Tools Deferred)
- **Last Updated:** 2027-01-01

---

## Verified Development Environment

| Tool | Verified Version / Notes | Status |
| --- | --- | --- |
| **Python** | `3.11.0` (project-local `.venv/`) | Verified |
| **SQLite (stdlib)** | `sqlite3 3.38.4` (WAL + `foreign_keys=ON`) | Verified |
| **Git** | `2.56.1.windows.2` (branch `main`, local only, `0` remotes) | Verified |
| **Arduino IDE / ESP32 Core** | Deferred for future hardware phase (`ENV-001`, `ENV-002`) | **Deferred** |

---

## Installed Python Dependencies (`requirements.txt`)

| Component | Package | Verified Version | Purpose |
| --- | --- | --- | --- |
| Backend | `fastapi` | `0.170.8` | HTTP REST API & OpenAPI 3.1 |
| ASGI Server | `uvicorn` | `0.58.0` | Local FastAPI server |
| Dashboard | `streamlit` | `1.69.0` | Interactive dark-theme web dashboard |
| Charts | `plotly` | `6.9.0` | Interactive historical trend charts |
| Data | `pandas` | `2.3.3` | Tabular analytics support |
| Validation | `pydantic` | `2.14.4` | Request/response schema validation |
| Config | `python-dotenv` | `1.2.5` | `.env` configuration loading |
| HTTP Client | `httpx` | `0.29.0` | Simulator & dashboard HTTP client |
| Testing | `pytest` | `9.2.0` | Automated unit/integration/E2E test runner |
| Database | `sqlite3` (stdlib) | `3.38.4` | Persistent local database |

---

## Actual Runtime Configuration Keys (`backend/app/core/config.py`, `dashboard/config.py`, `.env.example`)

| Variable | Default | Component | Purpose |
| --- | --- | --- | --- |
| `APP_NAME` | `IoT Air Quality & Pollution Monitoring API` | Backend | API title |
| `APP_VERSION` | `0.1.0` | Backend | API version string |
| `API_HOST` / `API_PORT` | `127.0.0.1` / `8000` | Backend | FastAPI bind host & port |
| `TELEMETRY_MAX_RECORDS` | `1000` | Backend | Legacy bounded store setting |
| `DATABASE_PATH` | `data/runtime/air_quality.db` | Backend | SQLite file path (or `:memory:` for tests) |
| `DATABASE_BUSY_TIMEOUT_MS` | `5000` | Backend | SQLite busy wait timeout (ms) |
| `DATABASE_WAL_ENABLED` | `true` | Backend | Enable WAL journal mode |
| `DATABASE_FOREIGN_KEYS` | `true` | Backend | Enforce `PRAGMA foreign_keys = ON` |
| `MAX_REPORT_ROWS` | `50000` | Backend | CSV/TXT export limit (HTTP `413` if exceeded) |
| `API_BASE_URL` | `http://127.0.0.1:8000` | Dashboard | FastAPI backend base URL |
| `REQUEST_TIMEOUT_SECONDS` | `5.0` | Dashboard | Dashboard HTTPX request timeout |
| `STALE_AFTER_SECONDS` | `30` | Dashboard | Telemetry freshness threshold |

*Security hygiene:* Never commit `.env`, API keys, Wi-Fi passwords, or `data/runtime/*.db` files.
