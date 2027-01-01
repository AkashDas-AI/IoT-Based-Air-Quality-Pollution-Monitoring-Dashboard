# Dashboard Architecture and UI Specification

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 7 – Task 1 (Dashboard Architecture & UI Design Specification)
- **Status:** Pre-Phase 10 Visual Polish Applied (`.streamlit/config.toml` dark theme, bordered KPI/status/report cards, dark transparent Plotly styling, compact alert history `ID` + `Full Alert ID`, minimal spacing CSS; zero backend/API/logic changes)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the technical architecture, directory layout, UI design, backend API integration mapping, data freshness policy, configuration keys, error-handling rules, testing plan, and task breakdown for **Phase 7 – Dashboard Integration**.

- **Current Operating Mode:** Simulation-first (`Python Virtual Sensor Simulator → HTTP REST → FastAPI Backend → Validation → Classification → Alert Engine → Streamlit Dashboard`).
- **Scope Boundary:** Documentation and design only. Zero Streamlit application code, backend endpoint additions, or `.env.example` modifications are made in Task 1.
- **Explicit Distinctions:** Every section distinguishes **(a) Existing Implemented Capabilities**, **(b) Proposed Dashboard Features**, **(c) Missing Backend Capabilities**, and **(d) Deferred Phase 8+ Dependencies**.

---

## 2. Existing Repository and Frontend Inspection Findings

Actual repository inspection confirmed:

- **No `frontend/` directory exists.** The repository already contains a **`dashboard/`** directory (created in Phase 1) holding only an empty `.gitkeep` placeholder — **zero Streamlit code exists yet**.
- **Dependencies already installed in `.venv/`** (from `requirements.txt`): `streamlit 1.69.0`, `plotly 6.9.0`, `pandas 2.3.3`, `httpx 0.29.0`, `pydantic 2.14.4`, `python-dotenv 1.2.5`, `pytest 9.2.0`.
- **Environment conventions** (`.env.example`, `backend/app/core/config.py`): Uppercase `KEY=value` keys loaded via `python-dotenv` (`APP_NAME`, `APP_VERSION`, `API_HOST`, `API_PORT`, `SIMULATOR_*`).
- **Backend state:** FastAPI `v1` endpoints exist with app-owned in-memory `PollutionAlertEngine` (`app.state.alert_engine`); **no SQLite database**, **no external notifications**, and **no latest-telemetry query endpoint** exist yet.

> **Directory Decision:** Reuse the existing Phase 1 **`dashboard/`** directory rather than creating a competing `frontend/` directory.

---

## 3. Existing Backend API Capabilities & Identified Gaps

| Endpoint | Method | Status | Dashboard Usability |
| --- | --- | --- | --- |
| `/api/v1/health` | `GET` | **Implemented & Tested** | Backend connection indicator, service version, `persistence_implemented: false`, `database_status: "not_implemented"` |
| `/api/v1/readings` | `POST` | **Implemented & Tested** | Ingestion only (simulator/ESP32); dashboard does **not** post readings |
| `/api/v1/alerts` | `GET` | **Implemented & Tested** | Open (`active` & `acknowledged`) alerts, optional `?device_id=`, `storage_mode: "in_memory_only"` |
| `/api/v1/alerts/history` | `GET` | **Implemented & Tested** | Bounded resolved alerts (`oldest_to_newest`), optional `?device_id=`, `max_history_entries` |
| `/api/v1/alerts/{alert_id}/acknowledge` | `POST` | **Implemented & Tested** | Active alert acknowledgement (`200`/`400`/`404`/`409`) |
| `/api/v1/readings/latest` | `GET` | **Implemented & Tested (Task 2, in-memory)** | Returns latest accepted snapshot (`found`, `storage_mode`, `data`) for KPI cards & status panel |
| `/api/v1/readings/recent` | `GET` | **Implemented & Tested (Task 2, in-memory)** | Bounded (`limit` `1..100`, `oldest_to_newest`) buffer for session-scoped Plotly charts prior to Phase 8 SQLite |
| `/api/v1/readings/history` (persistent) | `GET` | **Deferred (Phase 8 SQLite)** | Persistent multi-day historical queries |

---

## 4. Proposed Dashboard Architecture

Streamlit handles **presentation and user interaction only**. FastAPI remains the single authoritative API layer.

```mermaid
flowchart LR
    Sim["Python Virtual Simulator"] -->|"POST /api/v1/readings"| API["FastAPI Backend"]
    API --> Val["Validator + Classifier + AQI Readiness + Alert Engine"]
    UI["Streamlit Dashboard (dashboard/)"] -->|"HTTP REST (HTTPX, timeout)"| API
    UI -.->|"NO direct access"| NoDB["SQLite (Phase 8 - Not Implemented)"]
```

Architectural rules:
- Dashboard **never** imports or mutates backend internal objects (`app.state`, `PollutionAlertEngine`, `thresholds.py`).
- Dashboard **never** duplicates pollution classification thresholds or alert lifecycle rules.
- Dashboard **never** accesses SQLite directly.
- All HTTP calls use `HTTPX` with configurable timeouts and graceful error results (never freezing indefinitely).

---

## 5. Proposed Directory and Module Responsibilities

Keeping the layout simple and aligned with the existing `dashboard/` directory:

```text
dashboard/
├── app.py                   # Streamlit entry point, layout, navigation & refresh controls
├── config.py                # Immutable DashboardConfig loaded from env vars
├── services/
│   ├── __init__.py
│   └── api_client.py        # HTTPX REST client returning typed success/error results
├── components/
│   ├── __init__.py
│   ├── status_panel.py      # Header, backend health badge, device/source & freshness
│   ├── metric_cards.py      # PM2.5, PM10, PM1.0, temp, humidity, classification, alert
│   ├── alert_panel.py       # Active alerts, ack controls, resolved history table
│   └── charts.py            # Plotly charts (only from actual returned backend data)
└── utils/
    ├── __init__.py
    └── formatting.py        # UTC timestamp formatting, N/A handling, freshness labels
```

---

## 6. Main Dashboard Layout

Clean, professional academic/engineering layout readable on laptop and desktop screens:

1. **Top Header & System Status Bar:** Project title, subtitle (*Simulation-First IoT Air Quality Monitoring*), backend health badge (driven strictly by `GET /api/v1/health`), active `device_id`, `source_type` (`simulated` | `esp32`), last successful update timestamp, and manual/auto refresh control.
2. **Row 1 – Key Measurement Cards:** 7 concise KPI cards (`PM2.5`, `PM10`, `PM1.0`, `Temperature`, `Relative Humidity`, `Pollution Classification`, `Alert Status`).
3. **Row 2 – Pollution Status Panel & Active Alert Summary:** Full backend classification explanation (`project_defined_educational`), severity rank, `official_aqi_available: false` note, and current open alert banner.
4. **Row 3 – Charts Section (Tabbed or 2-Column Grid):** Plotly charts built strictly from actual available backend data (never synthetic placeholder series).
5. **Row 4 – Alerts & History Section:** Active/acknowledged alerts with eligible `Acknowledge` button, followed by a separate resolved-alert history table.
6. **Footer:** Clear disclosure that storage is in-memory only, external notifications are not implemented, and physical ESP32 hardware is deferred.

---

## 7. Measurement Cards and Units

| # | Card | Unit | Missing Value | Accuracy Rule |
| --- | --- | --- | --- | --- |
| 1 | `PM2.5` | `µg/m³` | `N/A` | Never replace `null` with `0` |
| 2 | `PM10` | `µg/m³` | `N/A` | Never replace `null` with `0` |
| 3 | `PM1.0` | `µg/m³` | `N/A` | Never replace `null` with `0` |
| 4 | `Temperature` | `°C` | `N/A` | Show exact unit and value |
| 5 | `Relative Humidity` | `%RH` | `N/A` | Show exact unit and value |
| 6 | `Pollution Classification` | Category label | `Insufficient Data` | Explicitly labeled *Project-Defined Educational Classification* (NOT official CPCB AQI) |
| 7 | `Alert Status` | Severity / `Normal` | `Unavailable` | Driven by `GET /api/v1/alerts`, never invented |

Broad-response MQ signals (`mq135_signal`, `mq2_signal`), if shown in a diagnostic expander, must be labeled **uncalibrated broad-response signal** — never ppm or AQI.

---

## 8. Pollution Status Panel

Displays directly from the backend classification object (no local threshold math):
- `category` (`Good`–`Hazardous`, or `Insufficient Data` / `Invalid Input`)
- `severity_rank` (`1`–`5` or `N/A`)
- `pm2_5` and `pm10` observed values (`µg/m³`)
- `message` explanation
- `evaluated_at` UTC timestamp
- Explicit badge: **`Project-Defined Educational`** · **`Official CPCB AQI: Unavailable`**

---

## 9. Live Monitoring Design

- Displays latest sensor readings, `device_id`, `source_type` (`simulated` | `esp32`), `timestamp`, backend health, and freshness badge (`Live` / `Stale` / `No Data` / `Backend Unavailable`).
- **Refresh Strategy:** Configurable manual refresh button **plus** optional periodic rerun (e.g., Streamlit `st.fragment(run_every=...)` or bounded refresh control) — **no** uncontrolled `while True` polling loop.
- **Sampling vs. Refresh Distinction:** The **simulator sampling interval** controls how often telemetry is *generated and posted* to FastAPI (default `5s`). The **dashboard refresh interval** controls how often the UI *queries* FastAPI for display updates (default `5s`). They operate independently.

---

## 10. Alert Panel and Acknowledgement

Backed directly by existing Phase 6 APIs:
- **`GET /api/v1/alerts`** → Active & acknowledged alerts table/cards showing `severity`, `pollution_category`, `device_id`, `triggering_pollutant_values`, `triggered_at`, `status`, `acknowledged_at`, and `notification_status` (`"not_sent"`).
- **`POST /api/v1/alerts/{alert_id}/acknowledge`** → `Acknowledge` button rendered **only** for `status == "active"` alerts. UI displays exact backend result (`200` success / `already_acknowledged`, `404` not found, `409` already resolved, `400` invalid).
- **`GET /api/v1/alerts/history`** → Separate resolved-alerts table (`oldest_to_newest`), clearly noting `storage_mode: "in_memory_only"` and `"External notifications: Not implemented"`.
- Handles empty active lists and empty history cleanly with informative messages (never fabricating alerts).

---

## 11. Plotly Chart Requirements

Proposed Plotly visualizations (clearly labeled axes, units, UTC timestamps, legends):
- `PM2.5` concentration (`µg/m³`)
- `PM10` concentration (`µg/m³`)
- `PM1.0` concentration (`µg/m³`)
- `Temperature` (`°C`)
- `Relative Humidity` (`%RH`)
- Pollution category / alert severity activity (built from `GET /api/v1/alerts` & `GET /api/v1/alerts/history` when non-empty)

**Critical Data-Availability Rule:** Because Phase 8 SQLite telemetry persistence does **not** exist yet, persistent multi-day telemetry trend charts cannot be backed by current APIs. Prior to Phase 8, telemetry charts may plot **only** real samples obtained from a future bounded in-memory `GET /api/v1/readings/recent` endpoint or accumulated live during the dashboard session. Empty states must say `"No telemetry history available yet (in-memory only — SQLite persistence is Phase 8)"`.

---

## 12. API Integration Mapping

| HTTP Method | URL | Status | Params | Key Response Fields Used | Expected Codes | Consuming Component |
| --- | --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Implemented | — | `status`, `version`, `persistence_implemented`, `database_status`, `timestamp` | `200` | `status_panel.py` |
| `GET` | `/api/v1/alerts` | Implemented | `device_id?` | `alerts[]`, `count`, `storage_mode` | `200` | `metric_cards.py`, `alert_panel.py`, `charts.py` |
| `GET` | `/api/v1/alerts/history` | Implemented | `device_id?` | `alerts[]`, `count`, `ordering`, `max_history_entries`, `storage_mode` | `200` | `alert_panel.py`, `charts.py` |
| `POST` | `/api/v1/alerts/{alert_id}/acknowledge` | Implemented | Path `alert_id` | `status`, `alert`, `message`, `processed_at` | `200`, `400`, `404`, `409` | `alert_panel.py` |
| `GET` | `/api/v1/readings/latest` | Implemented (Task 2) | `device_id?` | `found`, `storage_mode`, `data` | `200` | `metric_cards.py`, `status_panel.py` |
| `GET` | `/api/v1/readings/recent` | Implemented (Task 2) | `device_id?`, `limit?` (`1..100`) | `items[]`, `count`, `limit`, `storage_mode`, `ordering` | `200`, `422` | `charts.py` |

`POST /api/v1/readings` remains strictly for simulator/ESP32 ingestion and is **not** called by the dashboard.

---

## 13. Data Freshness and Unavailable-State Behavior

| State | Condition | UI Display |
| --- | --- | --- |
| **Backend Online** | `GET /api/v1/health` returns `200` (`status="ok"`) | Green status badge + API version |
| **Backend Unavailable** | Connection refused / timeout / `5xx` | Red banner; KPIs show `N/A` / last known timestamp labeled *Offline* |
| **Recently Received (Fresh)** | Latest telemetry age `<= DASHBOARD_STALE_AFTER_SECONDS` (default `30s`) | Fresh/Live badge with UTC timestamp |
| **Stale** | Latest telemetry age `> 30s` | Amber *Stale Data* warning showing exact elapsed age |
| **No Telemetry Received** | `GET /api/v1/readings/latest` returns `404` (or missing endpoint) | Neutral *Waiting for telemetry* message; no invented readings |
| **Invalid Response** | Bad JSON or unexpected schema | User-friendly warning; diagnostic logged safely |

All backend timestamps are **UTC ISO 8601 (`Z`)**. Display format shows UTC explicitly (e.g., `2027-01-01 08:30:00 UTC`), never silently shifting to an unlabeled local timezone.

---

## 14. Configuration Requirements

Aligned with `.env.example` conventions (no secrets or credentials required):

```env
DASHBOARD_API_BASE_URL=http://127.0.0.1:8000
DASHBOARD_REQUEST_TIMEOUT_SECONDS=5.0
DASHBOARD_REFRESH_INTERVAL_SECONDS=5.0
DASHBOARD_STALE_AFTER_SECONDS=30.0
```

- **Validation:** `DASHBOARD_API_BASE_URL` must be a valid `http://` or `https://` URL; timeout, refresh, and stale thresholds must be positive finite numbers (booleans rejected).
- **Failure Handling:** Invalid config fails explicitly with a readable configuration error message (no stack trace in normal UI).
- **Display Safety:** All four values are non-secret and safe to display in an optional diagnostics expander.

---

## 15. Error Handling and Resilience

| Failure Scenario | Expected Dashboard Behavior |
| --- | --- |
| FastAPI unavailable / connection refused | Friendly banner: *"Backend API unreachable at `<url>`. Verify Uvicorn is running."* |
| Request timeout | Friendly timeout notice; other panels remain responsive |
| Invalid JSON / unexpected schema | Safe parse failure banner; raw details logged via Python `logging` |
| HTTP `4xx` / `5xx` | Display concise status code & backend `detail`/`message` (never raw tracebacks) |
| Empty active alerts / empty history | Clear empty-state info boxes (*"No active pollution alerts"*) |
| Missing PM / temp / humidity (`null`) | Render `N/A`, never `0` |
| Stale telemetry | Amber warning banner with last received UTC timestamp |
| Failed acknowledgement (`404`/`409`/`400`) | Inline warning reflecting backend response; refresh alerts list |
| Backend restart (in-memory loss) | Gracefully show empty alerts/history with in-memory notice |

---

## 16. Testing Strategy (For Later Implementation Tasks)

- **Unit Tests:** `DashboardConfig` validation, `api_client.py` success/timeout/connection-refused/invalid-JSON/schema-error handling, missing `null` → `N/A` formatting, UTC timestamp formatting, freshness classification.
- **Integration Tests:** `api_client.py` against FastAPI `TestClient` (health, active alerts, resolved history, ack `200`/`404`/`409`, and future `GET /api/v1/readings/latest` once added), empty history, and unreachable-host handling.
- **Manual UI Verification:** Startup via `streamlit run dashboard/app.py`, layout & readability on laptop/desktop, missing-data `N/A` rendering, alert acknowledge workflow, Plotly chart rendering, backend-down banner, and real screenshots for project report evidence. *(No UI tests have been run yet.)*

---

## 17. Proposed Phase 7 Task Breakdown

1. **Task 1 (This Task):** Dashboard architecture and UI specification *(READY FOR REVIEW)*.
2. **Task 2:** Add minimal in-memory latest/recent telemetry query endpoints in FastAPI (`GET /api/v1/readings/latest` and optional `/recent`, `storage_mode: "in_memory_only"`) + tests.
3. **Task 3:** Implement `dashboard/config.py`, `dashboard/utils/formatting.py`, and `dashboard/services/api_client.py` + unit/integration tests.
4. **Task 4:** Implement `dashboard/app.py`, `status_panel.py`, `metric_cards.py`, and pollution status display.
5. **Task 5:** Implement `alert_panel.py` (active alerts, acknowledge action, resolved history) and `charts.py` (Plotly charts from real backend data).
6. **Task 6:** End-to-end dashboard validation, manual UI verification / screenshots, and regression test run.
7. **Task 7:** Final Phase 7 audit report and closure checkpoint.

---

## 18. Current Limitations and Dependencies

- **Missing Backend Endpoint:** `GET /api/v1/readings/latest` (and optional `/recent`) does not exist yet — required before KPI cards and telemetry charts can render live data.
- **No SQLite Persistence:** Phase 8 dependency; all alert and proposed recent-reading buffers are in-memory only and lost on backend restart.
- **No External Notifications:** `notification_status` remains `"not_sent"`.
- **No Official CPCB AQI:** Dashboard shows project-defined educational classification only.
- **Hardware Deferred:** Works simulation-first without physical ESP32/sensors.
