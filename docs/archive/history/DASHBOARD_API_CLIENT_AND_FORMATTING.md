# Dashboard API Client and Formatting Utilities

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 7 – Task 3 (Dashboard Configuration, Formatting Utilities & HTTPX API Client)
- **Status:** IMPLEMENTED – TESTED (`14` new unit tests; `191` total tests passing; **No Streamlit UI implemented yet**)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

Implements the foundational, backend-independent modules inside `dashboard/` that prepare the upcoming Streamlit UI:
- `dashboard/config.py` — immutable validated `DashboardConfig` loaded from environment variables.
- `dashboard/utils/formatting.py` — pure Python presentation-only formatters (no Streamlit or backend imports).
- `dashboard/services/api_client.py` — reusable synchronous `HTTPX` REST client with typed error handling and schema checks.

**Not implemented in Task 3:** `dashboard/app.py`, metric cards, page layouts, Plotly charts, alert widgets, auto-refresh UI, SQLite persistence, external notifications, or physical hardware integration.

---

## 2. Package Structure

```text
dashboard/
├── __init__.py
├── config.py                # DashboardConfig (immutable, validated)
├── services/
│   ├── __init__.py
│   └── api_client.py        # DashboardApiClient + typed exception hierarchy
└── utils/
    ├── __init__.py
    └── formatting.py        # Presentation-only formatters (units, UTC, labels)
```

---

## 3. Configuration (`dashboard/config.py`)

Added to `.env.example` (no secrets):

```env
DASHBOARD_API_BASE_URL=http://127.0.0.1:8000
DASHBOARD_REQUEST_TIMEOUT_SECONDS=5
DASHBOARD_REFRESH_INTERVAL_SECONDS=5
DASHBOARD_STALE_AFTER_SECONDS=30
```

Validation rules:
- `api_base_url`: non-empty `http://` or `https://` URL with hostname (whitespace and trailing slash stripped).
- `request_timeout_seconds`: positive finite float (booleans rejected).
- `refresh_interval_seconds` & `stale_after_seconds`: positive integers (booleans rejected).
- Supports explicit construction and `DashboardConfig.from_env(env=...)` for isolated testing.

---

## 4. API Client (`dashboard/services/api_client.py`)

- **Lifecycle:** Single reusable `httpx.Client` supporting `with DashboardApiClient(...) as api:` and `.close()`. Supports injecting `client=` or `transport=` (`httpx.MockTransport` in tests).
- **Zero Retries:** Requests are sent once; non-idempotent `acknowledge_alert()` is never automatically retried.
- **Supported Methods:**
  - `get_health()` → `GET /api/v1/health`
  - `get_latest_reading(device_id=None)` → `GET /api/v1/readings/latest`
  - `get_recent_readings(limit=50, device_id=None)` → `GET /api/v1/readings/recent`
  - `get_active_alerts(device_id=None)` → `GET /api/v1/alerts`
  - `get_alert_history(device_id=None)` → `GET /api/v1/alerts/history`
  - `acknowledge_alert(alert_id)` → `POST /api/v1/alerts/{alert_id}/acknowledge` (accepts `200`, `400`, `404`, `409` JSON outcomes and includes `http_status`).
- **Typed Error Hierarchy:** `DashboardApiError` → `ApiConnectionError`, `ApiTimeoutError`, `ApiHttpError` (`status_code`, `payload`), `ApiInvalidJsonError`, `ApiSchemaError`. Failed requests are **never** converted into empty lists or fabricated readings.

---

## 5. Formatting Utilities (`dashboard/utils/formatting.py`)

- **Measurements:** `format_pm1_0`, `format_pm2_5`, `format_pm10` (`µg/m³`), `format_temperature` (`°C`), `format_humidity` (`%`). Missing (`None`) → `"N/A"`; booleans/non-finite → `"Invalid"`.
- **MQ Signals:** `format_mq_signal` displays `"(raw-equiv. signal)"` — never ppm or AQI.
- **UTC Timestamps:** `format_utc_timestamp` accepts `Z` and `+00:00`, outputs `"YYYY-MM-DD HH:MM:SS UTC"`, marks missing `"N/A"`, and marks naive/non-UTC `"Invalid"`.
- **Classification & Alerts:** `format_classification` labels `project_defined_educational` explicitly (never official CPCB AQI). `format_alert_severity`, `format_alert_status`, `format_acknowledgement_status`, and `format_triggering_pm` format API values without duplicating backend rules.

---

## 6. Test Results

- `tests/unit/test_dashboard_config.py`: **`8 passed in 0.05s`** (`0` warnings)
- `tests/unit/test_dashboard_formatting.py`: **`3 passed in 0.09s`** (`0` warnings)
- `tests/unit/test_dashboard_api_client.py`: **`3 passed in 0.12s`** (`0` warnings)
- Complete suite `.\.venv\Scripts\python.exe -m pytest tests -q`: **`191 passed, 15 warnings in 3.12s`** (`0 failed`, `0 skipped`; all `15` warnings are existing upstream `StarletteDeprecationWarning` notices).
- **Zero real network calls** used (`httpx.MockTransport` only).
- **Zero dependencies changed** (`requirements.txt` untouched).

---

## 7. Remaining Limitations

- No Streamlit UI (`app.py`, KPI cards, status panel, charts, alert widgets) implemented yet — deferred to Tasks 4–5.
- Backend storage remains in-memory only (Phase 8 SQLite pending).
