# Report Generation Architecture and Requirements

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 9 – Task 1 (Report Generation Architecture & Requirements)
- **Status:** **Tasks 2–6 IMPLEMENTED & END-TO-END VERIFIED** (Task 7 final Phase 9 audit pending; PDF export deferred)
- **Last Updated:** 2027-01-01

---

## 1. Introduction and Objectives

This document defines the implementation-ready architecture, data contracts, formatting rules, API design, dashboard integration, testing strategy, and non-functional requirements for **Phase 9 – Visualization and Report Generation**.

The design builds strictly on the approved and audited **Phase 8** SQLite persistence layer (`07cc481`) and supports:

1. Machine-readable **CSV telemetry exports**.
2. Human-readable **plain-text TXT summary reports**.
3. Dedicated **FastAPI REST report endpoints** backed by SQLite repositories.
4. **Streamlit dashboard download controls** that consume backend endpoints strictly over HTTP REST.

> **Core Integrity Principle:** Every report value must come from actual persisted SQLite rows or deterministic derivations from those rows. Missing readings must remain empty/NULL (`""` in CSV, `N/A` in TXT) — never replaced with `0`. Project-defined pollution classifications must never be labeled as official CPCB AQI, and raw MQ-135 / MQ-2 signals must never be labeled as calibrated gas concentrations in ppm.

---

## 2. Existing Architecture and Integration Points

Verified against the current repository (`main` at `07cc481`):

| Layer | Existing Module | Current Role | Phase 9 Integration Role |
| --- | --- | --- | --- |
| **Database Infrastructure** | `backend/app/db/database.py` | `DatabaseManager` (short-lived context-managed file connections, WAL, `foreign_keys=ON`, `RLock`) | Provides read connections for report queries without schema changes |
| **Schema & Migrations** | `backend/app/db/migrations.py` | `telemetry_readings`, `alerts`, `alert_events`, `schema_migrations` (`4` tables, `9` indexes) | Authoritative read-only source; no migration required |
| **Telemetry Persistence** | `backend/app/db/telemetry_repository.py` | `get_latest()`, `get_recent()`, `get_history()` (`limit` `1..500`, `received_at` inclusive filtering) | Extend with bounded/streaming read helper for export & summary queries |
| **Alert Persistence** | `backend/app/db/alert_repository.py` | `get_open_alerts()`, `get_resolved_alerts()`, `get_events()` | Extend with filtered query helper for alerts & lifecycle events in reporting period |
| **REST API** | `backend/app/api/routes.py` | `/api/v1/health`, `/api/v1/readings{,/latest,/recent,/history}`, `/api/v1/alerts{,/history,/{id}/acknowledge}` | Host new `/api/v1/reports/telemetry.csv` and `/api/v1/reports/summary.txt` routes |
| **Dashboard Client** | `dashboard/services/api_client.py` | `DashboardApiClient` (HTTPX, zero backend imports, explicit typed errors) | Add raw byte/text download methods returning `(content, filename, media_type)` |
| **Dashboard UI** | `dashboard/app.py`, `dashboard/components/` | Status, KPI cards, pollution panel, alert panel, Plotly charts (`Persisted Telemetry History`) | Add Report Export section with filters and `st.download_button` controls |

---

## 3. Report Data Sources

All reports read exclusively from the existing Phase 8 SQLite tables (`backend/app/db/migrations.py`).

### 3.1 Telemetry Fields (`telemetry_readings`)

| SQLite Column | Type | Nullable | Used in CSV | Used in TXT | Notes |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | No | Yes (`reading_id`) | No | Stable tie-breaker & row identifier |
| `device_id` | `TEXT` | No | Yes | Yes | Node identifier |
| `source_type` | `TEXT` | No | Yes | Yes | `'simulated'` or `'esp32'` |
| `sensor_timestamp` | `TEXT` | No | Yes | Noted | Verbatim measurement UTC timestamp |
| `received_at` | `TEXT` | No | Yes | Yes (filter field) | Normalized server UTC `YYYY-MM-DDTHH:MM:SSZ` |
| `pm1_0` | `REAL` | Yes | Yes | Yes (stats) | Particulate estimate (µg/m³) |
| `pm2_5` | `REAL` | Yes | Yes | Yes (stats) | Particulate estimate (µg/m³) |
| `pm10` | `REAL` | Yes | Yes | Yes (stats) | Particulate estimate (µg/m³) |
| `mq135_signal` | `REAL` | Yes | Yes | Yes (stats) | Raw/broad-response 12-bit scale indicator (NOT ppm) |
| `mq2_signal` | `REAL` | Yes | Yes | Yes (stats) | Raw/broad-response 12-bit scale indicator (NOT ppm) |
| `temperature` | `REAL` | Yes | Yes | Yes (stats) | Ambient temperature (°C) |
| `humidity` | `REAL` | Yes | Yes | Yes (stats) | Relative humidity (%RH) |
| `classification_status` | `TEXT` | No | Yes | Yes | `'classified'` / `'insufficient_data'` |
| `classification_category` | `TEXT` | Yes | Yes | Yes (counts) | Project-defined educational band |
| `classification_severity_rank` | `INTEGER` | Yes | Yes | No | `1` (Good) – `5` (Hazardous) |
| `official_aqi_available` | `INTEGER` | No | Yes (`false`/`true`) | Yes | Always `0` / `false` currently |
| `official_aqi_status` | `TEXT` | No | Yes | Yes | Data-readiness status string |

### 3.2 Alert Fields (`alerts` and `alert_events`)

| Table | Columns Used | Purpose in TXT Report |
| --- | --- | --- |
| `alerts` | `alert_id`, `device_id`, `source_type`, `rule_id`, `severity`, `severity_rank`, `pollution_category`, `trigger_pm2_5`, `trigger_pm10`, `status`, `suppression_count`, `triggered_at`, `last_observed_at`, `acknowledged_at`, `resolved_at`, `updated_at` | Alert totals by status (`active`, `acknowledged`, `resolved`), severity breakdown, device association, suppression totals |
| `alert_events` | `event_id`, `alert_id`, `device_id`, `event_type`, `previous_status`, `new_status`, `previous_severity`, `new_severity`, `event_timestamp` | Lifecycle transition counts (`created`, `suppressed`, `escalated`, `updated_deescalated`, `acknowledged`, `resolved`) |

### 3.3 Explicitly Unavailable Fields (Must Not Be Fabricated)

- **Official numeric CPCB AQI value:** Unavailable — no validated multi-pollutant 24-hour / 8-hour averaged windows exist.
- **Calibrated gas concentrations (`CO2`, `NH3`, `LPG`, `CO`, `NO2`, `SO2`, `O3`, `Pb` in ppm):** Unavailable — MQ-135/MQ-2 provide uncalibrated broad-response signals only.
- **Direct per-reading `alert_id` foreign key in `telemetry_readings`:** Not stored in Phase 8 schema; alert summaries are queried separately from `alerts` / `alert_events`.
- **External notification delivery logs / timestamps:** Not implemented (`notification_status` remains `'not_sent'`).

---

## 4. CSV Export Specification

### 4.1 Exact Column Order and Metadata

```text
reading_id,device_id,source_type,sensor_timestamp,received_at,pm1_0_ug_m3,pm2_5_ug_m3,pm10_ug_m3,mq135_raw_signal,mq2_raw_signal,temperature_c,humidity_rh,classification_status,classification_category,classification_severity_rank,official_aqi_available,official_aqi_status
```

- **Encoding:** UTF-8 (no BOM by default; standard RFC 4180 CSV with `\r\n` or `\n` via Python stdlib `csv.writer`).
- **Units embedded in headers** so exported spreadsheets are self-describing (`_ug_m3`, `_c`, `_rh`, `_raw_signal`).
- **Both timestamps included:** `sensor_timestamp` (verbatim measurement time) and `received_at` (server ingestion time).
- **Sorting order:** Deterministic chronological `ORDER BY received_at ASC, id ASC`.
- **NULL representation:** Empty CSV field (`""`) — never `"0"`, `"null"`, or `"None"`.
- **Numeric precision:** Preserve SQLite `REAL` numeric value formatted cleanly without artificial zero-padding or scientific notation where avoidable (e.g., `16.5`, `24.0`); do not round beyond stored precision.
- **Boolean representation:** `official_aqi_available` serialized as lowercase `true` / `false`.
- **Empty dataset behavior:** Return HTTP `200 OK` with the exact header row and zero data rows (valid CSV, never an error).
- **Filename convention:**
  - All devices: `air_quality_telemetry_<start>_to_<end>.csv` (or `air_quality_telemetry_all_<generated_utc>.csv` when bounds omitted).
  - Single device (sanitized `[A-Za-z0-9_-]`): `air_quality_telemetry_<device_id>_<start>_to_<end>.csv`.
  - Timestamp tokens in filenames use compact UTC `YYYYMMDDTHHMMSSZ` (Windows-safe — no colons `:`!).
- **Error handling:** Invalid query parameters → `422 Unprocessable Content` (`ValidationErrorResponse`). Database errors → `500 Internal Server Error` with generic message (no SQL text leakage).

---

## 5. TXT Report Specification

A structured, fixed-section plain-text report encoded in **UTF-8**.

### 5.1 Planned Section Layout

1. **Header & Metadata**
   - Project title: `IoT-Based Air Quality & Pollution Monitoring Dashboard`
   - Author: `Akash Das`
   - Report type: `Persisted Air Quality Summary Report (Plain Text)`
   - Generated at (UTC): `YYYY-MM-DDTHH:MM:SSZ`
   - Reporting window (`received_at`, inclusive UTC): explicit `start_time` / `end_time` or `All available records`
   - Device filter: specific `device_id` or `All devices`
   - Source types present: e.g., `simulated` / `esp32` / `None`
   - Total telemetry records included
2. **Sensor Measurement Summary**
   - Table showing for each of `pm1_0` (µg/m³), `pm2_5` (µg/m³), `pm10` (µg/m³), `mq135_signal` (raw signal), `mq2_signal` (raw signal), `temperature` (°C), `humidity` (%RH):
     - Valid count, Missing count (`NULL`), Minimum, Maximum, Average (mean over valid non-NULL values only, formatted to 2 decimal places).
   - If valid count is `0`: Min / Max / Avg display `N/A`.
3. **Project-Defined Pollution Classification Summary**
   - Counts and percentage share per category (`Good`, `Moderate`, `Poor`, `Very Poor`, `Hazardous`, and `Insufficient Data`).
   - Explicit label: `Project-defined educational classification (PM2.5/PM10 only) — NOT official CPCB AQI.`
4. **Official AQI Data-Readiness Status**
   - Explicitly states: `Official CPCB AQI: UNAVAILABLE` (no official AQI value calculated or fabricated).
5. **Alert & Lifecycle Summary** (for matching `device_id` and `received_at` / `triggered_at` window)
   - Total alerts, breakdown by status (`active`, `acknowledged`, `resolved`), breakdown by severity (`low`, `medium`, `high`, `critical`), total suppression count, and lifecycle event counts from `alert_events`.
6. **Data Quality & Interpretation Notes**
   - States that missing sensor readings were excluded from min/max/avg calculations and never coerced to `0`.
   - States that MQ-135 / MQ-2 values are uncalibrated broad-response indicators (not ppm or CO₂ measurements).
   - Notes whether filtering used `received_at` (server ingestion time) rather than `sensor_timestamp`.
   - Clearly handles empty datasets (`No telemetry records matched the selected filters.`).

### 5.2 Filename Convention

- `air_quality_report_<device_or_all>_<YYYYMMDDTHHMMSSZ>.txt` (Windows-safe, sanitized `[A-Za-z0-9_-]`).

---

## 6. Filtering and Timestamp Semantics

Consistent with **Phase 8** (`GET /api/v1/readings/history`):

- **`sensor_timestamp`:** Measurement timestamp supplied by simulator / future ESP32 (stored verbatim; may contain `Z`, `+00:00`, or fractional seconds).
- **`received_at`:** Server-side ingestion time (always normalized to whole-second UTC `YYYY-MM-DDTHH:MM:SSZ`, covered by `idx_telemetry_received_id` and `idx_telemetry_device_received_id`).
- **Report Date-Range Filter Field:** **`received_at`** (inclusive bounds: `received_at >= start_time AND received_at <= end_time`).
  - **Rationale:** Matches existing historical query API semantics, leverages existing SQLite indexes, and avoids lexicographical misordering on mixed ISO 8601 `sensor_timestamp` formats.
  - **Alert Window Alignment:** Alerts in TXT reports are filtered using `triggered_at >= start_time AND triggered_at <= end_time` (and `event_timestamp` for `alert_events`) — both of which are server-generated whole-second UTC strings matching `received_at`.
- **Query Input Validation:** Reuse `_parse_utc_query_timestamp()` rules (`Z` or `+00:00` required; naive, local-offset, empty, or malformed timestamps rejected with `422`; `start_time > end_time` rejected with `422`).
- **Defaults when omitted:** Export all matching records up to a configurable safety cap (e.g., `MAX_REPORT_ROWS = 50_000` for CSV streaming / summary queries; reject or warn cleanly if exceeded rather than silently truncating without notice).

---

## 7. Proposed FastAPI Endpoint Architecture

> **Planned Only — Not Implemented in Task 1.**

| Method | Path | Purpose | Response `Content-Type` |
| --- | --- | --- | --- |
| `GET` | `/api/v1/reports/telemetry.csv` | Stream CSV export of persisted telemetry readings | `text/csv; charset=utf-8` |
| `GET` | `/api/v1/reports/summary.txt` | Return plain-text summary report of telemetry & alerts | `text/plain; charset=utf-8` |

### 7.1 Common Query Parameters

| Parameter | Type | Default | Validation |
| --- | --- | --- | --- |
| `device_id` | `str \| None` | `None` (all devices) | Non-empty after trim if supplied; sanitized before filename use |
| `start_time` | `str \| None` | `None` | Strict UTC ISO 8601 (`Z` or `+00:00`), inclusive |
| `end_time` | `str \| None` | `None` | Strict UTC ISO 8601 (`Z` or `+00:00`), inclusive; `start_time <= end_time` |

### 7.2 Response Headers

- `Content-Disposition: attachment; filename="<safe_filename>"`
- `X-Content-Type-Options: nosniff`
- `X-Report-Time-Field: received_at`
- `X-Report-Record-Count: <integer>` (for quick client verification)

### 7.3 Planned Module Boundaries

- `backend/app/services/report_generator.py` — pure formatting & statistics helpers (CSV row iterator, TXT builder, filename sanitizer).
- `backend/app/db/telemetry_repository.py` — read-only iterator/batch query for export (`iter_for_export()`), avoiding loading entire datasets into Python lists.
- `backend/app/db/alert_repository.py` — filtered alert & event read query for TXT reports (`get_alerts_for_report()`).
- `backend/app/api/routes.py` — thin HTTP layer validating query params, streaming CSV (`StreamingResponse`), returning TXT (`PlainTextResponse`), and mapping `sqlite3.Error` to safe `500` JSON responses.

---

## 8. Dashboard Integration Design

> **Planned Only — Not Implemented in Task 1.**

The Streamlit dashboard remains strictly isolated from backend modules and SQLite — all report downloads pass through `DashboardApiClient` over HTTP REST.

- **Placement:** Dedicated **"Reports & Exports"** section below Historical Telemetry Charts in `dashboard/app.py` (implemented as reusable `dashboard/components/report_panel.py`).
- **Controls:**
  - Device selector (`All devices` or specific device IDs observed in recent/history data).
  - UTC date/time range picker (optional; defaults to all persisted records or recent UTC day window).
  - **"Generate CSV Export"** / **"Download CSV"** (`st.download_button`, `mime="text/csv"`).
  - **"Generate TXT Report"** / **"Download TXT"** (`st.download_button`, `mime="text/plain"`).
- **Feedback & Error Handling:**
  - Display record count, selected `received_at` window, and filename before/after generation.
  - Handle empty datasets honestly (still allow downloading header-only CSV or empty-summary TXT with clear note).
  - Show clear Streamlit error messages on backend connection, timeout, `422`, or `500` failures — never fabricate sample files.

---

## 9. Testing Strategy Matrix

| Scenario | Test Level | Verification Focus |
| --- | --- | --- |
| Normal CSV export | Unit + Integration | Exact 17 column headers, ordering, values match SQLite |
| Empty CSV export | Integration | `200 OK`, header row only, `X-Report-Record-Count: 0` |
| NULL sensor readings | Unit + Integration | Empty CSV fields (`""`), excluded from TXT avg/min/max, never `0` |
| Multiple devices | Integration | Unfiltered includes all; `device_id` filter isolates strictly |
| Inclusive UTC boundaries | Integration | Exact `start_time` and `end_time` boundary rows included |
| Invalid date ranges / offsets | Integration | Naive, `+05:30`, malformed, `start_time > end_time` → `422` |
| Invalid / unsafe `device_id` | Unit + Integration | Filename sanitized (no path traversal or colons); unknown device yields empty valid report |
| TXT summary statistics | Unit + Integration | Verified exact min, max, mean, valid/missing counts & category shares |
| Alert statistics | Integration | Status/severity counts, suppression total, lifecycle event counts match DB |
| UTC timestamp consistency | Unit | Both `sensor_timestamp` and `received_at` preserved accurately |
| Large dataset memory safety | Integration | Batched/streaming CSV cursor works cleanly without unbounded list buffering |
| Database / API failure | Integration | Injected `sqlite3.Error` returns safe `500` without SQL text leakage |
| Dashboard download behavior | Integration (`AppTest`) | Mocked `DashboardApiClient` download bytes, errors, and zero backend imports |
| End-to-end DB consistency | E2E | Simulator → FastAPI → SQLite → CSV/TXT exports match DB rows 1:1 |

---

## 10. Security, Reliability, and Non-Functional Requirements

- **SQL Parameterization:** All report SQL queries use `?` placeholders exclusively.
- **Read-Only Guarantee:** Report queries must never mutate, insert, or delete SQLite rows.
- **Memory Efficiency:** CSV export streams rows in chunks via generator/`StreamingResponse` rather than buffering full tables in memory.
- **CSV Injection Awareness:** Document formula-prefix risk for `device_id` strings starting with `=`, `+`, `-`, `@` (neutralize or document strict validation policy during implementation).
- **Safe Filenames:** Allow only `[A-Za-z0-9_-]` in filename segments; reject/strip slashes, colons, quotes, and control characters; never expose local filesystem paths or secrets.
- **Deterministic Output:** `ORDER BY received_at ASC, id ASC` ensures repeatable CSV row ordering and stable TXT statistics for identical snapshots.
- **No Error Leakage:** Log `sqlite3.Error` server-side; return generic `500` JSON errors to clients.

---

## 11. Known Limitations and Deferred Features

- **PDF export:** Deferred optional enhancement (baseline is CSV and TXT only).
- **Official CPCB AQI values:** Unavailable until validated multi-pollutant averaged windows exist.
- **Measurement-time (`sensor_timestamp`) range filtering:** Deferred (requires canonical UTC normalization column and index migration).
- **Direct reading-to-alert join:** Not stored in Phase 8 schema; TXT report summarizes alerts independently over the matching window.
- **External delivery / scheduled email reports:** Out of scope for Phase 9.

---

## 12. Recommended Phase 9 Implementation Sequence

1. **Task 1 (This Task):** Report generation architecture and requirements (`docs/REPORT_GENERATION_ARCHITECTURE.md`).
2. **Task 2:** Pure Python report-generation service (`report_generator.py`) + unit tests for CSV/TXT formatting, statistics, NULL handling, and filename sanitization.
3. **Task 3:** Repository export helpers (`TelemetryRepository`, `AlertRepository`) + FastAPI report endpoints (`/api/v1/reports/telemetry.csv`, `/api/v1/reports/summary.txt`) + integration tests.
4. **Task 4:** Dashboard API client download methods + Streamlit `report_panel.py` integration + `AppTest` verification.
5. **Task 5:** End-to-end verification (simulator → SQLite → CSV/TXT consistency) + final Phase 9 audit report and Git checkpoint.

---

## 13. Manual Browser Verification Checklist (CSV & TXT Downloads)

*(Consolidated from `REPORT_GENERATION.md`.)*

1. Start FastAPI backend: `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
2. Start Streamlit dashboard: `.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py`
3. Scroll to **Reports & Exports** below Historical Telemetry Charts.
4. Select **All devices** or an observed device ID, optionally enable **Filter by UTC date range**.
5. Click **Generate CSV Report** → **Download Telemetry CSV** (`text/csv`).
6. Click **Generate TXT Report** → **Download Summary Report** (`text/plain`).
7. Inspect both downloaded files for exact 17-column headers, timestamps, statistics, `Official CPCB AQI: UNAVAILABLE`, and alert totals.
8. Stop the backend or filter an empty window to confirm clear error / empty-data feedback.
