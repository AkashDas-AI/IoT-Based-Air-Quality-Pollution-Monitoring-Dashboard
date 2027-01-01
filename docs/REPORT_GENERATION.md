# Air Quality Report Generation

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 9 – Task 6 End-to-End Reporting Workflow **VERIFIED** (`243/243` passing; Task 7 final audit pending; manual browser visual inspection not performed in sandbox)
- **Last Updated:** 2027-01-01

---

## Overview

This document defines the planned air-quality report generation feature for the **IoT-Based Air Quality & Pollution Monitoring Dashboard**. Reports convert actual stored readings from the SQLite database into structured, downloadable files for analysis, academic evaluation, and audit evidence.

> **Accuracy Rule:** All generated CSV and TXT reports must be derived strictly from **actual stored readings**—never fabricated example rows. Missing values must be clearly distinguished from numeric zero (`0`). If an official AQI value cannot be validly calculated under the applicable CPCB National AQI methodology, the report must mark it as **unavailable** (e.g., blank / `N/A`) rather than inventing a value.

---

## Required Report Fields

Every air-quality report record must support the following fields:

| Field | Unit / Type | Meaning & Rules |
| --- | --- | --- |
| **Timestamp** | ISO 8601 (UTC / documented local offset) | Time of measurement capture (and receipt where applicable) |
| **Device / Source ID** | String | Identifies the ESP32 node or virtual simulator instance and `source_type` (`"esp32"` or `"simulated"`) |
| **Air-Quality Value** | Numeric or `N/A` | Exact meaning and unit must be labeled; official AQI only when valid, otherwise marked unavailable or explicitly labeled as an educational/project-defined indicator |
| **PM2.5 Concentration** | µg/m³ | Particulate matter ≤ 2.5 µm estimate from PMS5003 or simulator |
| **PM10 Concentration** | µg/m³ | Particulate matter ≤ 10 µm estimate from PMS5003 or simulator |
| **Temperature** | °C | Ambient temperature from DHT22 or simulator |
| **Relative Humidity** | %RH | Relative humidity from DHT22 or simulator |
| **Pollution Category** | String | Configured category/band (educational vs. official clearly labeled) |
| **Alert Status** | String | Active/triggered alert state and severity at the time of reading |

---

## Supported Report Formats

### Required Formats (Baseline)
- **CSV (`.csv`):** Machine-readable tabular export with consistent column headers, explicit units, ISO 8601 timestamps, empty/null-safe missing values (distinct from `0`), and `source_type` tagging.
- **Plain-Text TXT (`.txt`):** Human-readable summary report containing report metadata (author/project, generation timestamp, selected time range, device/source filter), summary statistics (min, max, average, valid sample count, missing count), alert summary, and tabular/key-value highlights.

### Optional Future Enhancement
- **PDF (`.pdf`):** Printable formatted report combining summary tables and optional chart snapshots. Not required for the initial baseline.

---

## Implementation Status (Phase 9 – Task 2)

- **Implemented & Tested:**
  - `backend/app/core/config.py` — `MAX_REPORT_ROWS` setting (default `50,000`, positive int validation).
  - `backend/app/db/telemetry_repository.py` — read-only `count_for_export()` and batched streaming `iter_for_export()` (parameterized SQL, `received_at` inclusive bounds, `ORDER BY received_at ASC, id ASC`).
  - `backend/app/services/report_generator.py` — exact 17-column UTF-8 CSV generator (`CSV_COLUMNS`), `""` for SQL `NULL`, lowercase `true`/`false`, formula-injection protection on text fields (`'` prefix for `=`, `+`, `-`, `@`, `\t`, `\r` without altering numeric columns), upfront `ReportSizeLimitExceededError` overflow rejection (no silent truncation), Windows-safe filename builder, and Phase 5 `classify_pollution()` fallback when classification fields are absent.
  - `tests/unit/test_csv_report_generator.py` — `7` unit test functions covering all 20 required verification scenarios.
  - `backend/app/db/telemetry_repository.py` — read-only SQLite aggregation `get_summary_stats()` (`COUNT(col)`, `MIN`, `MAX`, `AVG` ignoring `NULL`, plus persisted vs. blank-classification provenance split).
  - `backend/app/db/alert_repository.py` — read-only `get_summary_for_report()` counting distinct alerts from `alerts` (`triggered_at`) separately from lifecycle events in `alert_events` (`event_timestamp`) to prevent double-counting.
  - `backend/app/services/report_generator.py` — `generate_telemetry_summary_txt()` producing UTF-8 6-section plain-text summary reports (`A–F`) with explicit `Persisted`/`Derived`/`Unavailable` classification provenance and `Official CPCB AQI: UNAVAILABLE`.
  - `tests/unit/test_txt_report_generator.py` — `5` unit test functions covering empty datasets, NULL/`N/A` stats, provenance derivation, alert filtering without double-counting, `MAX_REPORT_ROWS`, and DB error handling.
  - `backend/app/api/routes.py` — `GET /api/v1/reports/telemetry.csv` (`StreamingResponse`, `text/csv; charset=utf-8`) and `GET /api/v1/reports/summary.txt` (`text/plain; charset=utf-8`), with centralized `422` / `413` / safe `500` mapping and `Content-Disposition`, `X-Content-Type-Options: nosniff`, `X-Report-Time-Field: received_at`, `X-Report-Record-Count` headers.
  - `tests/integration/test_report_api.py` — `3` integration test functions covering empty/populated CSV & TXT downloads, headers, formula protection over HTTP, filename sanitization, `422` / `413` / safe `500`, and existing API compatibility.
  - `dashboard/services/api_client.py` — `ReportDownload`, `extract_safe_filename()`, `download_telemetry_csv()`, and `download_summary_txt()` (strict HTTP REST; zero backend imports).
  - `dashboard/components/report_panel.py` — `render_report_panel()` with device filter (`All devices` + observed IDs), optional inclusive UTC date range (`received_at`), on-demand CSV/TXT generation & `st.download_button` controls, stale-cache guard on filter changes, record-count metadata, empty-data notes, and `413`/`422`/`500`/connection/timeout error messages.
  - `tests/integration/test_dashboard_report_panel.py` — `4` unit & `AppTest` integration tests + AST backend-import isolation check.
- **Not Yet Implemented:** Optional PDF export and cloud deployment. Manual browser verification has not been performed in this sandbox.

### Manual Browser Verification Steps (For Project Owner)

1. Start FastAPI backend: `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
2. Start Streamlit dashboard: `.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py`
3. Scroll to **Reports & Exports** below Historical Telemetry Charts.
4. Choose **All devices** or an observed device ID, optionally enable **Filter by UTC date range**.
5. Click **Generate CSV Report** → **Download Telemetry CSV** (`text/csv`).
6. Click **Generate TXT Report** → **Download Summary Report** (`text/plain`).
7. Inspect both downloaded files for exact headers, timestamps, statistics, and alert totals.
8. Stop the backend or test empty filters to confirm clear error/empty-data feedback.

---

## Report Generation Behaviour (Planned)

1. **Historical Selection:** Filter by date/time range, `device_id`, and `source_type` (`"esp32"`, `"simulated"`, or `all` with clear separation).
2. **Consistent Schema:** Use standardized column/field names and explicit units across CSV and TXT outputs.
3. **Missing-Data Handling:** Represent missing/invalid measurements as empty cells (CSV) or `N/A` (TXT) — never coerce missing readings to `0`.
4. **AQI Integrity:** Leave official AQI unavailable whenever required pollutant inputs, averaging windows, or valid breakpoints are absent. Never derive official AQI from raw MQ-135/MQ-2 ADC counts.
5. **Export & Download:** Expose export through the FastAPI backend (`GET /api/reports/export`) and trigger file downloads directly from the Streamlit dashboard.
6. **Report Validation:** Verify row counts, header consistency, timestamp ordering, unit labels, and agreement with underlying SQLite records before marking the feature tested.

---

## Required Evidence & Screenshots (For Final Review)

> All screenshots must come from actual implemented output during testing.

- Report generation interface in the Streamlit dashboard (filters, format selector, download button).
- CSV download confirmation or generated `.csv` file listing.
- Actual CSV file contents showing headers, units, timestamps, and stored values.
- Actual plain-text `.txt` report contents showing summary metadata, stats, and alert state.
- Optional PDF report output (if implemented as an enhancement).
- Matching stored sensor readings in SQLite/dashboard history to confirm report fidelity.
