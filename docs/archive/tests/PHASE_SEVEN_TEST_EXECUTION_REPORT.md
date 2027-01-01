# Phase 7 Test Execution Report

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 7 – Task 6 (End-to-End Dashboard Verification & Validation)
- **Test Status:** **203 passed, 0 failed, 0 skipped** (`15` upstream `StarletteDeprecationWarning` warnings)
- **Execution Date:** `2027-01-01`
- **Last Updated:** 2027-01-01

---

## 1. Environment & Verification Modes

| Verification Layer | Method | Executed? | Result |
| --- | --- | --- | --- |
| **Focused Dashboard Automated Tests** | `pytest` (9 dashboard unit/integration files) | **Yes** | **`26 passed in 2.91s`** (`0` warnings) |
| **Full Automated Regression Suite** | `.\.venv\Scripts\python.exe -m pytest tests -q` | **Yes** | **`203 passed, 15 warnings in 6.06s`** |
| **Live Localhost Stack Integration** | Real `uvicorn` + `simulator.cli` + `DashboardApiClient` + `AppTest` against `http://127.0.0.1:8000` | **Yes** | **PASS** (all 5 scenarios, empty state, recovery, clean shutdown) |
| **Manual Browser Visual Inspection / Screenshots** | Interactive browser UI session (`outputs/screenshots/`) | **No** | **Not available in headless sandbox** (no screenshots captured or fabricated) |
| **Physical ESP32 / Sensor Testing** | Hardware bench | **No** | **Deferred / Not Tested** |

All `15` pytest warnings are existing upstream **`StarletteDeprecationWarning`** notices (`fastapi/testclient.py:1` × `1`, `httpx/_client.py:1144` × `14`).

**Minor Non-Functional Observation (Live Run):** Streamlit `1.69.0` emits a console deprecation notice for `use_container_width=True` (suggesting `width='stretch'`). Zero exceptions or rendering failures occurred; no code edits were made to keep Task 6 minimal.

---

## 2. Live Localhost Simulator-to-Dashboard Observations

Real `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` started, probed, streamed with `simulator.cli --count 2 --interval 0.1 --allow-fast-interval --seed 42 --api-url http://127.0.0.1:8000/api/v1/readings`, queried via `DashboardApiClient`, rendered via `AppTest`, and terminated cleanly:

- **Health Check:** `status=ok`, `version=0.1.0`, `persistence_implemented=False`, `database_status=not_implemented`.
- **Empty Store Check:** `found=False`, `recent_count=0`.
- **All 5 Scenarios Observed:**

| Scenario | PM2.5 (`µg/m³`) | PM10 (`µg/m³`) | Temp (`°C`) | Humidity (`%`) | Category (Educational) | Official AQI Available? |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `normal` | `11.9` | `18.7` | `24.1` | `47.1` | `Good` | `False` |
| `moderate` | `70.0` | `106.7` | `26.5` | `52.8` | `Moderate` | `False` |
| `hazardous` | `265.1` | `391.0` | `29.4` | `58.5` | `Hazardous` | `False` |
| `smoke_event` | `73.7` | `108.7` | `26.0` | `48.9` | `Moderate` | `False` |
| `temp_humidity_variation` | `16.3` | `24.9` | `29.2` | `72.4` | `Good` | `False` |

- **Recent Window:** `RECENT_TOTAL=10`, `ordering=oldest_to_newest`.
- **Live `AppTest` KPI Cards:** `PM2.5=16.3 µg/m³`, `PM10=24.9 µg/m³`, `PM1.0=11.0 µg/m³`, `Temperature=29.2 °C`, `Relative Humidity=72.4 %`, `Pollution Classification=Good`, `Alert Status=No Alert`, `APPTEST_ERRORS=[]`.
- **Recovery Verified:** `AFTER_RECOVERY_ACTIVE=0`, `AFTER_RECOVERY_HISTORY=1` (previous pollution alert moved to resolved history on `Good` reading).

---

## 3. Requirements-to-Evidence Matrix

| Requirement | Expected Behavior | Verification Method | Actual Result | Status |
| --- | --- | --- | --- | --- |
| Dashboard startup | Loads `DashboardConfig` & renders cleanly | Live `AppTest` + `test_dashboard_overview.py` | Zero exceptions | **PASS** |
| Backend health | Reflects actual `GET /api/v1/health` | Live stack + `test_dashboard_status_panel.py` | `ok`, `v0.1.0`, `not_implemented` | **PASS** |
| Telemetry ingestion & display | Simulator → API → KPI cards match exactly | Live `uvicorn` + `simulator.cli` + `AppTest` | Exact match (`16.3 µg/m³`, `29.2 °C`, `72.4 %`) | **PASS** |
| Freshness calculation | UTC `received_at` vs. `stale_after_seconds` | `test_dashboard_status_panel.py` | Fresh, stale, missing, invalid all distinct | **PASS** |
| Measurement formatting | Units explicit; missing=`N/A`; no MQ ppm | `test_dashboard_formatting.py`, `test_dashboard_metric_cards.py` | All verified | **PASS** |
| Pollution classification | Backend `project_defined_educational` only | Live stack + `test_dashboard_metric_cards.py` | Zero local threshold math | **PASS** |
| Official CPCB AQI unavailable | Always `False` / `Unavailable` | Live stack (`aqi_avail=False`) + unit tests | Confirmed | **PASS** |
| Active alerts & history | Separate open & resolved tables | `test_dashboard_alert_panel.py` + `test_dashboard_alerts_and_charts.py` | Confirmed | **PASS** |
| Acknowledgement workflow | Button only on `active`; triggers API + rerun | `test_dashboard_alerts_and_charts.py` | Confirmed (`1` button, `ack_calls=['alert-active-1']`) | **PASS** |
| Plotly charts | Chronological, units, `connectgaps=False`, in-memory label | `test_dashboard_charts.py` + live stack (`10` records) | Confirmed | **PASS** |
| Nullable values | Kept as `None`/gaps, never `0` | `test_telemetry_store.py`, `test_dashboard_charts.py` | Confirmed | **PASS** |
| API failure handling | Graceful banners, no crashes | `test_dashboard_api_client.py`, `test_dashboard_alerts_and_charts.py` | Confirmed | **PASS** |
| Refresh & client lifecycle | Single `@st.cache_resource` client, `st.fragment`, no `while True` | Code inspection + `AppTest` | Confirmed | **PASS** |
| Dashboard/backend isolation | Zero `backend` imports in `dashboard/` | Static regex scan across `dashboard/**/*.py` | `backend_imports=[]` | **PASS** |
| Documentation & Git checks | Uppercase filenames, zero broken/missing links | Python link audit | `55` docs, `0` broken, `0` missing | **PASS** |
| Manual browser screenshots | Visual capture under `outputs/screenshots/` | Interactive browser | **Not available in headless sandbox** | **NOT TESTED** |

---

## 4. Remaining Limitations

- **No Manual Browser Screenshots:** Interactive visual inspection in a browser could not be run in this headless sandbox; run `.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py` locally to capture final report screenshots.
- **In-Memory Backend Only:** Recent telemetry and alert history clear on backend restart (Phase 8 SQLite pending).
- **Non-Breaking Streamlit Deprecation:** `use_container_width=True` logs a deprecation notice in Streamlit `1.69.0`.
- **No External Notifications / No Official CPCB AQI / No Hardware Testing.**
