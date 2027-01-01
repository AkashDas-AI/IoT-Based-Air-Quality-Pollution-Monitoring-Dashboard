# Phase 8 Final Audit Report — Data Logging and SQLite Persistence

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase Audited:** Phase 8 – Data Logging (Tasks 1–7)
- **Status:** **READY FOR OWNER APPROVAL** (No critical defects remaining; Phase 9 not started)
- **Audit Date:** 2027-01-01
- **Full Test Baseline:** `223 passed, 15 warnings in 9.62s` (`0 failed`, `0 skipped`)

---

## 1. Phase Overview

Phase 8 replaced the bounded in-memory telemetry and alert stores with durable, local-first **SQLite** persistence using Python's standard-library `sqlite3` driver — preserving the flat 10-field REST telemetry contract, Phase 5 project-defined pollution classification, Phase 6 alert lifecycle rules, Phase 7 Streamlit + Plotly dashboard HTTP REST contract, and both simulator modes (`--count` and `--continuous`).

| Task | Scope | Commit | Status |
| --- | --- | --- | --- |
| Task 1 | SQLite architecture & DDL design (`docs/SQLITE_DATABASE_ARCHITECTURE.md`) | `9ef5b5a` | Approved / Intact |
| Task 2 | `DatabaseManager`, WAL/FK PRAGMAs, `schema_migrations` runner, config & lifespan | `002de0f` | Implemented & Tested |
| Task 3 | `TelemetryRepository`, SQLite persistence for `/api/v1/readings`, latest & recent | `25f51fa` | Implemented & Tested |
| Task 4 | `AlertRepository`, `alert_events`, atomic transactions, startup `restore_state()` | `29d5214` | Implemented & Tested |
| Task 5 | `GET /api/v1/readings/history` + UTC timestamp & validation audit | `4830ec9`, `e935069` | Implemented & Tested |
| Task 6 | E2E data logging tests, live continuous simulator probe & dashboard label fixes | `45accd1`, `955d7e3` | Implemented & Tested |
| Task 7 | Final comprehensive audit, documentation sync & Git checkpoint | Pending final commit | Ready for Review |

---

## 2. Architecture Implemented

```text
Python Virtual Sensor Simulator (--count | --continuous)
        │  HTTP REST (POST /api/v1/readings)
        ▼
FastAPI Ingestion & Validation (400 non-finite JSON | 422 contract/bounds)
        │
        ▼
Single Atomic SQLite Transaction (DatabaseManager.transaction() + RLock)
   ├── TelemetryRepository.insert_in_tx()  ──► telemetry_readings
   ├── PollutionAlertEngine evaluation
   ├── AlertRepository.upsert_alert_in_tx() ─► alerts
   └── AlertRepository.append_event_in_tx() ─► alert_events
        │
        ▼  (on sqlite3.Error: ROLLBACK + _resync_alert_engine() + HTTP 500)
Persistent SQLite DB (data/runtime/air_quality.db, WAL + foreign_keys=ON)
        │  HTTP REST (GET /api/v1/readings/{latest,recent,history}, /api/v1/alerts{,/history})
        ▼
Streamlit + Plotly Dashboard (zero backend imports; dynamic storage_mode)
```

- **Default DB Path:** `data/runtime/air_quality.db` (Git-ignored; configurable via `DATABASE_PATH`).
- **Connection Strategy:** Short-lived context-managed connections per call for file-backed SQLite (no shared mutable global connections across threads). `:memory:` keeps an internal anchor connection solely for test lifespan isolation and closes it cleanly on shutdown.
- **Health Honesty:** `GET /api/v1/health` returns `persistence_implemented: true` and `database_status: "sqlite_operational"` when both repositories answer lightweight pings.

---

## 3. Database Schema Summary

Verified on a fresh temporary SQLite database via `apply_migrations()` (`migrations_applied=[1]`, `migrations_rerun=[]` idempotent):

- **Tables (`4`):**
  1. `telemetry_readings` — flat telemetry fields, `sensor_timestamp`, `received_at`, classification & official AQI readiness fields, `idempotency_key`, column `CHECK` bounds.
  2. `alerts` — durable alert records with `status` (`active` / `acknowledged` / `resolved`), `severity`, `severity_rank`, timestamps, suppression count.
  3. `alert_events` — append-only lifecycle audit log referencing `alerts(alert_id) ON DELETE CASCADE`.
  4. `schema_migrations` — tracks applied forward-only migration versions and timestamps.
- **Indexes (`9`):**
  - `idx_telemetry_received_id`, `idx_telemetry_device_received_id`, `idx_telemetry_source_type`
  - `idx_alerts_one_open_per_device` (partial unique index enforcing at most one open alert per device), `idx_alerts_status_triggered`, `idx_alerts_device_status`, `idx_alerts_resolved_at`
  - `idx_alert_events_alert_time`, `idx_alert_events_device_time`
- **Integrity Verification:** `PRAGMA integrity_check == "ok"`, `PRAGMA foreign_key_check == []` (`0` violations), `0` orphan `alert_events` rows.

---

## 4. Telemetry Persistence Verification

- Valid flat 10-field payloads persist with `202 Accepted`, `persisted: true`, `storage_status: "persisted_sqlite"`.
- Server `received_at` (whole-second UTC) is stored separately from verbatim `sensor_timestamp` (`timestamp`).
- Omitted/`null` sensor measurements persist strictly as SQL `NULL` (never coerced to `0`).
- Multiple devices remain strictly isolated; duplicate `sensor_timestamp` values are preserved rather than silently discarded.
- `GET /api/v1/readings/latest` and `/recent` return consistent SQLite-backed records (`storage_mode: "sqlite"`).

---

## 5. Alert Lifecycle Persistence Verification

- All lifecycle states (`created`, `suppressed`, `acknowledged`, `escalated`, `updated_deescalated`, `resolved`) persist inside `alerts` and append to `alert_events`.
- Deterministic `rowid` tie-breaking resolves same-second alert ordering cleanly.
- Partial unique index `idx_alerts_one_open_per_device` guarantees at most one open alert per device.
- On `sqlite3.Error` inside `POST /api/v1/readings`, SQLite rolls back atomically and `_resync_alert_engine(alert_engine, alert_repo)` restores the in-memory engine from committed DB state.

---

## 6. Historical Query API Verification

- `GET /api/v1/readings/history` supports optional `device_id`, inclusive UTC `start_time`/`end_time` (`Z` or `+00:00`), `limit` (`1..500`, default `100`), `offset` (`>= 0`, default `0`), deterministic `oldest_to_newest` ordering (`ORDER BY received_at ASC, id ASC`), `total`, and `has_more`.
- **Timestamp semantics explicitly documented:** filters and orders by server-normalized `received_at` (`"time_field": "received_at"`), matching existing indexes and avoiding mixed ISO 8601 text-sorting defects on verbatim `sensor_timestamp`.
- Invalid query bounds, naive/non-UTC offsets, malformed timestamps, and `start_time > end_time` return `422`. `sqlite3.Error` returns `500` without leaking SQL details.

---

## 7. Dashboard Integration Verification

- AST import scan across all files under `dashboard/`: `dashboard_backend_imports=[]` (strict HTTP REST isolation).
- `dashboard/components/charts.py` labels charts `"Persisted Telemetry History"`, x-axis `"Measurement Timestamp (UTC)"` (noting fallback to `received_at`), and displays dynamic backend-reported `storage_mode`.
- `dashboard/components/alert_panel.py` removes outdated `"In-Memory Only"` labels and displays dynamic `storage_mode`.
- **Manual Browser Verification:** Not performed in this terminal sandbox; verified via Streamlit `AppTest` and Plotly figure/data helper tests.

---

## 8. Simulator Integration Verification

- Finite `--count` mode and continuous `--continuous --interval 5 --seed 42` mode both remain supported using `normalize_ingestion_url()`.
- Live local subprocess verification (`uvicorn` + `simulator.cli --continuous --interval 5 --seed 42` against a temp DB in Task 6): `2` rows ingested and persisted (`integrity_check=ok`, `fk_violations=0`, `sim_stderr_len=0`).
- Localhost probe timings (single-process temp DB): `recent=23.91ms`, `history=32.54ms`, `alerts=13.44ms`, `alert_history=32.23ms`.

---

## 9. Restart Recovery Verification

- Verified across two separate `create_app(database_path=db_file)` lifespans using a dedicated temporary `.db` file (never `:memory:` alone):
  - Telemetry history survived restart (`total == 4`).
  - Both `acknowledged` and `active` alerts were restored with exact IDs and statuses; zero duplicates created on restart.
  - Subsequent recovery reading resolved the restored acknowledged alert and appended `resolved` to `alert_events`.

---

## 10. Transaction & Integrity Verification

- Parameterized SQL (`?` placeholders) used exclusively across `telemetry_repository.py` and `alert_repository.py`.
- Rollback verified under injected `sqlite3.OperationalError` during `POST /api/v1/readings` (telemetry row count unchanged).
- `PRAGMA integrity_check == "ok"`, `PRAGMA foreign_key_check == []`, `0` orphan `alert_events`.

---

## 11. Test Results

- **Focused Phase 8 Audit Suite (10 files):** `39 passed, 3 warnings in 5.91s` (`0 failed`, `0 skipped`).
- **Full Regression Suite (`pytest tests -q`):** **`223 passed, 15 warnings in 9.62s`** (`0 failed`, `0 skipped`).
- **Warnings:** All `15` warnings are existing upstream `StarletteDeprecationWarning` notices (`fastapi/testclient.py:1` × `1`, `httpx/_client.py:1144` × `14`).

---

## 12. Security and Reliability Findings

- **Strong:** Parameterized SQL; strict `400` (`NaN`/`Infinity`/`-Infinity`) and `422` validation before persistence; safe `500` responses without leaking SQL error text; `PRAGMA foreign_keys = ON`; Git-ignored `data/runtime/`; zero `.db` files tracked.
- **Noted Guardrail:** SQLite `CHECK (humidity <= 100.0)` is slightly looser than the application DHT22 ceiling (`<= 99.9`). Acceptable defense-in-depth.
- **Single-process scope:** SQLite WAL + `RLock` fits local single-process usage; multi-worker deployment would require an external database.

---

## 13. Known Limitations

- Live visual browser inspection was not performed inside this terminal sandbox.
- Interactive `Ctrl+C` keyboard shutdown of `--continuous` mode was not simulated (terminated programmatically via `Popen.terminate()` during the live subprocess check).
- `GET /api/v1/readings/history` filters by `received_at`; measurement-time (`sensor_timestamp`) filtering would require a canonical UTC column and index migration.
- Dashboard charts plot `data["timestamp"]` (falling back to `received_at`), distinct from the history API's `received_at` filter field.

---

## 14. Deferred Features

- Physical ESP32 firmware, Arduino IDE/board-core setup, and real PMS5003/MQ-135/MQ-2/DHT22 hardware testing.
- Official CPCB National Air Quality Index calculation (requires validated multi-pollutant averaged windows).
- CSV/TXT report generation (planned for Phase 9).
- External notifications (email/SMS/webhook), cloud deployment, MQTT, WebSocket, and GitHub remote publishing (Phase 10).

---

## 15. Final Readiness Assessment

- **Implemented:** SQLite infrastructure, migrations, telemetry & alert persistence, atomic transactions, rollback resync, restart recovery, historical query API, updated dashboard SQLite labels, and E2E tests.
- **Automated-test verified:** `223/223` passing (`39/39` focused Phase 8 audit suite); `0` broken docs links across `57`+ Markdown files; `0` backend imports in `dashboard/`.
- **Live verified:** Local `uvicorn` + `simulator.cli --continuous --interval 5 --seed 42` probe on temporary SQLite DB passed integrity and query checks.
- **Manually inspected:** Browser UI visual inspection unavailable in sandbox; not claimed.
- **Verdict:** **READY FOR OWNER APPROVAL** — Phase 8 may be formally closed upon Akash Das's sign-off, opening **Phase 9 (Visualization & Report Generation)**.
