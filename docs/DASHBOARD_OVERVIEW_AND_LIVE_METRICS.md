# Dashboard Overview and Live Metrics

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 7 – Task 4 (Streamlit Dashboard Foundation & Live Measurement Cards)
- **Status:** IMPLEMENTED – TESTED (`6` new tests; `197` total tests passing; **no charts/full alert widgets yet**)
- **Last Updated:** 2027-01-01

---

## 1. Entry Point & Startup Command

```powershell
.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py
```

- Entry point: `dashboard/app.py` (wide layout, title, sidebar controls, error-safe config loading).
- Communicates strictly with FastAPI over HTTP REST via `DashboardApiClient` (**zero** `backend/` imports).

---

## 2. Component Structure

```text
dashboard/
├── app.py                        # Main Streamlit entry point & refresh orchestration
├── config.py                     # Immutable DashboardConfig (Task 3)
├── services/api_client.py        # Reusable HTTPX client (Task 3)
├── utils/formatting.py           # Pure Python formatters (Task 3)
└── components/
    ├── __init__.py
    ├── status_panel.py           # Backend health, freshness & device/source panel
    ├── metric_cards.py           # 7 live KPI cards (missing values shown as N/A)
    └── pollution_panel.py        # Project-defined educational classification panel
```

---

## 3. Client Lifecycle & Refresh Behavior

- **`@st.cache_resource`:** Reuses one `DashboardApiClient` across Streamlit reruns (registered with `atexit.register(client.close)`). API response payloads are **never** cached indefinitely.
- **Single Fetch per Cycle:** `_fetch_overview_data(client)` calls `get_health()` and `get_latest_reading()` **once** per refresh cycle and passes results to all panels.
- **Refresh Strategy:** Manual **Refresh Now** button plus an optional **Auto-refresh** toggle (`st.fragment(run_every=config.refresh_interval_seconds)` — no `while True` loops, no `time.sleep`).

---

## 4. Status Panel & Freshness Logic

- **Backend Status:** Driven strictly by `GET /api/v1/health` (`Backend Online`, `Backend Unavailable`, `Backend Status: <non-ok>`, or `Invalid Backend Response`).
- **Telemetry Freshness:** Computed strictly from backend `received_at` UTC ISO 8601 timestamp against `stale_after_seconds` (default `30s`): `Telemetry Live`, `Telemetry Stale`, `No Telemetry Received`, `Telemetry Unavailable`, or `Invalid Telemetry Timestamp`/`Invalid Telemetry Response`.
- **Device & Source:** Displays `device_id`, `source_type` (`simulated (Virtual Simulator)` vs. `esp32 (Physical Hardware)`), original sensor `timestamp`, and backend `received_at`.

---

## 5. Measurement Cards & Pollution Classification Panel

- **7 KPI Cards:** `PM2.5` (`µg/m³`), `PM10` (`µg/m³`), `PM1.0` (`µg/m³`), `Temperature` (`°C`), `Relative Humidity` (`%`), `Pollution Classification`, and `Alert Status` summary (full active/resolved alert panel deferred to Task 5).
- Missing values display **`N/A`** (never `0`); non-finite/booleans display **`Invalid`**; no MQ-to-ppm conversion.
- **Pollution Classification Panel:** Displays backend `category`, `severity_rank`, `status`, `pm2_5`/`pm10` used, `message`, `evaluated_at`, explicit **`Project-Defined Educational Classification`**, and **`Official CPCB AQI: Unavailable`**. Never recalculates thresholds.

---

## 6. Test & Verification Results

- `tests/unit/test_dashboard_status_panel.py` + `tests/unit/test_dashboard_metric_cards.py` + `tests/integration/test_dashboard_overview.py` (`streamlit.testing.v1.AppTest`): **`6 passed in 1.83s`** (`0` warnings, zero real network calls).
- Complete suite `.\.venv\Scripts\python.exe -m pytest tests -q`: **`197 passed, 15 warnings in 4.76s`** (`0 failed`, `0 skipped`; all `15` warnings are existing upstream `StarletteDeprecationWarning` notices).
- **Manual Browser Verification Note:** Visual browser inspection and screenshots were **not** captured in this sandboxed turn; automated verification was executed via `streamlit.testing.v1.AppTest`.

---

## 7. Remaining Scope & Limitations

- **Deferred to Task 5:** Full active alert widget, acknowledgement UI, resolved alert history table, and Plotly charts.
- **Deferred to Phase 8:** SQLite persistent storage (current backend storage is in-memory only).
- **Not Implemented:** External notifications and physical ESP32/sensor integration.
