# Dashboard Alerts and Historical Charts

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 7 – Task 5 (Alert Panel, Acknowledgement Controls & Historical Plotly Charts)
- **Status:** IMPLEMENTED – TESTED (`6` new tests; `203` total tests passing; **in-memory backend only**)
- **Last Updated:** 2027-01-01

---

## 1. Alert Panel (`dashboard/components/alert_panel.py`)

- **Data Sources:** Reuses existing `DashboardApiClient.get_active_alerts()` (`GET /api/v1/alerts`) and `DashboardApiClient.get_alert_history()` (`GET /api/v1/alerts/history`). No backend modules imported; no API client changes required.
- **Active Alerts:** Displays `alert_id`, `device_id`, `severity` & `severity_rank` (with color-coded indicator: `critical` → error, `high`/`medium` → warning, `low` → info), `pollution_category`, triggering `PM2.5`/`PM10` values, `triggered_at`, `last_observed_at`, `message`, lifecycle `status`, acknowledgement timestamp, and `notification_status` (`"not_sent"`).
- **Acknowledgement Controls:** Rendered **only** for `status == "active"` alerts (never for `acknowledged` or `resolved`). On click: calls `client.acknowledge_alert(alert_id)` once, stores typed feedback (`success`/`info`/`warning`/`error`) in `st.session_state["alert_ack_feedback"]`, and triggers `st.rerun()` to refresh active alerts and history cleanly.
- **Resolved History:** Separate table (`st.dataframe`) showing `storage_mode: "in_memory_only"`, `ordering: "oldest_to_newest"`, and `max_history_entries`. External notifications are explicitly noted as **not implemented**.

---

## 2. Historical Plotly Charts (`dashboard/components/charts.py`)

- **Data Source:** `DashboardApiClient.get_recent_readings(limit=recent_limit)` (`GET /api/v1/readings/recent`; sidebar slider bounded strictly to `10..100`, default `50`).
- **Visualizations (Tabbed):**
  - `PM2.5 Concentration` (`µg/m³`)
  - `PM10 Concentration` (`µg/m³`)
  - `PM1.0 Concentration` (`µg/m³`)
  - `Temperature` (`°C`)
  - `Relative Humidity` (`%`)
  - `Classification History` (backend-provided `pollution_classification.category` & rank `1..5` — zero local threshold math)
- **Honest Data Handling:**
  - Sorts valid UTC-timestamped records chronologically; skips malformed/missing timestamps cleanly.
  - Missing/non-finite readings stay `None` and plot with `connectgaps=False` (never replaced with `0`).
  - Single valid point renders in `markers` mode; zero valid observations display an informational message instead of an empty chart.
  - Clearly labeled as the **retained in-memory telemetry window** (`storage_mode: in_memory_only`) — **not** durable SQLite storage.

---

## 3. Dashboard Layout Integration (`dashboard/app.py`)

Page order:
1. Header & backend/telemetry status panel (`status_panel.py`).
2. 7 Live KPI cards (`metric_cards.py`).
3. Pollution classification panel (`pollution_panel.py`).
4. Active alerts & acknowledgement controls (`alert_panel.py`).
5. Resolved alert history table (`alert_panel.py`).
6. Historical Plotly charts (`charts.py`).

All five API calls execute **once per refresh cycle** inside `_fetch_overview_data()` (no uncontrolled `while True` loops; compatible with optional `st.fragment(run_every=...)` auto-refresh).

---

## 4. Test & Verification Results

- `tests/unit/test_dashboard_alert_panel.py` + `tests/unit/test_dashboard_charts.py` + `tests/integration/test_dashboard_alerts_and_charts.py` + `tests/integration/test_dashboard_overview.py`: **`8 passed in 5.58s`** (`0` warnings, zero real network calls).
- Complete suite `.\.venv\Scripts\python.exe -m pytest tests -q`: **`203 passed, 15 warnings in 7.13s`** (`0 failed`, `0 skipped`; all `15` warnings are existing upstream `StarletteDeprecationWarning` notices).
- **Manual Browser Verification Note:** Live browser inspection/screenshots were **not** captured in this sandboxed turn; UI behavior was verified via `streamlit.testing.v1.AppTest`.

---

## 5. Remaining Limitations & Scope Boundaries

- **In-Memory Backend Only:** Recent telemetry and alert history are cleared on backend restart. Durable SQLite storage is **Phase 8**.
- **Not Implemented:** New backend endpoints, external notifications (email/SMS/push/webhook), official CPCB AQI calculation, cloud deployment, and physical ESP32/sensor testing.
