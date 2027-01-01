# Testing and Validation Reports

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Active (Phase 8 – Task 4 SQLite Alert Persistence Executed: `218 passed, 15 warnings`)
- **Last Updated:** 2027-01-01

---

## Testing Strategy (Planned)

| Test Category | Scope | Validation Focus |
| --- | --- | --- |
| **Documentation Verification** | `docs/` structure and naming | Files exist inside `docs/`, use full capital letters without numeric prefixes, and cover required technical topics |
| **Unit Tests** | AQI engine, calibration math, validators, alert rules | Boundary conditions, interpolation accuracy, invalid inputs, cooldown logic |
| **Integration Tests** | Ingestion API, database persistence, logging, report exports | Payload lifecycle, DB reads/writes, error responses, report accuracy |
| **Virtual Simulation Tests** | Scenarios A–E | Normal, Moderate, Smoke/Gas Leakage, Hazardous, Temp/Humidity Variation; 9-step output pipeline; `source_type` tagging |
| **Report Generation Tests** | CSV & TXT (PDF optional) | Required fields, missing values distinct from `0`, official AQI marked unavailable if invalid, match with SQLite |
| **Hardware & Sensor Tests** | ESP32 wiring, GPIO reads, Wi-Fi reconnect, calibration | Stable readings, power integrity, checksum verification, warm-up handling, real Serial Monitor evidence |
| **End-to-End (E2E) Tests** | Source -> FastAPI -> SQLite -> Streamlit Dashboard | Live auto-refresh, alert widget states, Plotly trend charts, CSV/TXT export downloads |

---

## Required Screenshot & Evidence Checklist (For Final Review)

> All screenshots must show **actual implemented output**. Never use mockups or present simulator logs as physical ESP32 Serial Monitor evidence.

- **Dashboard:** Full overview, 9 required sensor readings, pollution status & alert widget, PM2.5/PM10 graphs, temperature/humidity graphs, historical data view, report/export interface.
- **Virtual Simulation (Console/Log Output):** Scenario A (Normal), Scenario B (Moderate), Scenario C (Smoke/Gas Leakage), Scenario D (Hazardous), Scenario E (Temp/Humidity Variation), alert trigger, updated dashboard & graphs, saved CSV/TXT/log files.
- **Physical Hardware (When Available):** ESP32 Serial Monitor screenshots showing actual sensor output.
- **Reports:** Report generation UI, CSV download/file listing, CSV contents, TXT report contents, optional PDF output, and matching stored SQLite readings.

---

## Validation Reports Log

| Date (IST) | Phase | Test Suite / Check | Result | Evidence / Summary |
| --- | --- | --- | --- | --- |
| 2026-12-30 | Pre-Phase 1 | `docs/` baseline structure check | PASS | Verified only `docs/` exists in workspace, all 16 files use full capital letters without numeric prefixes, no application code modified, no dependencies installed |
| 2026-12-31 | Phase 1 | Python, `.venv`, pip, and SQLite check | PASS | `Python 3.11.0`, `.venv` created (`pip 22.3` in venv; system `pip 26.1.1`), `sqlite3 3.38.4` |
| 2026-12-31 | Phase 1 | Baseline package import verification | PASS | Imported `fastapi 0.170.8`, `uvicorn 0.58.0`, `streamlit 1.69.0`, `plotly 6.9.0`, `pandas 2.3.3`, `pydantic 2.14.4`, `python-dotenv 1.2.5`, `pytest 9.2.0`, `httpx 0.29.0` |
| 2026-12-31 | Phase 1 | Git & VS Code verification | PASS | `git 2.56.1.windows.2` on `main` (local only); VS Code `1.151.1` with Python/Pylance/Debugpy/PlatformIO extensions |
| 2026-12-31 | Phase 1 | Arduino IDE & ESP32 board package check *(Deferred)* | DEFERRED (NOT INSTALLED) | Confirmed outside sandbox: Arduino IDE exe missing and `packages\esp32\hardware` missing. Under the simulation-first Phase 1 policy, hardware/firmware tools are deferred and do not block Phase 1. |
| 2027-01-01 | Phase 4 – Task 1 | Virtual sensor acquisition unit tests (`pytest`) | PASS | `7 passed in 0.11s` — verified 10-field flat contract, UTC timestamps, bounds, PM ordering, 5 scenarios, deterministic seeding, `None`/`null` missing values, invalid inputs, and CLI output |
| 2027-01-01 | Phase 4 – Task 2 | Sensor validation + full unit test suite (`pytest tests/unit`) | PASS | `26 passed in 0.09s` (19 new validation cases + 7 preserved Task 1 acquisition tests) — verified metadata, UTC timestamps, `None` preservation, type/bool/NaN/Inf rejection, bounds, PM ordering & partial missing PM, non-mutation, and batch validation |
| 2027-01-01 | Phase 4 – Task 3 | Sampling scheduler + full unit test suite (`pytest tests/unit`) | PASS | `35 passed in 0.21s` (9 new scheduler/CLI cases + 19 Task 2 validation + 7 Task 1 acquisition) — verified intervals, DHT22 2 s policy, UTC timestamps, validation gating, exception handling, overrun detection, start/stop lifecycle, seeding, and CLI scheduled mode |
| 2027-01-01 | Phase 4 – Task 4 | Backend API, HTTPX transport & E2E integration (`pytest tests`) | PASS | `51 passed, 3 warnings in 1.00s` (15 new API/transport/E2E integration tests + 36 preserved unit tests) — verified `GET /api/v1/health`, `POST /api/v1/readings`, `202`/`400`/`422`, `NaN`/`Infinity` rejection, `null` preservation, HTTPX 4xx no-retry / 5xx/timeout/connection bounded retry, and full simulator→scheduler→HTTPX→FastAPI pipeline (no DB persistence yet) |
| 2027-01-01 | Phase 4 – Task 5 | Full scenario, failure & scheduling validation (`pytest tests`) | PASS | `62 passed, 9 warnings in 2.03s` (`0 failed`, `0 skipped`) — added `tests/integration/test_sensor_scenario_validation.py` validating all 5 scenarios E2E, missing `null` matrix, mixed batch isolation, HTTP/network failure stats, bounded retry, and serialized HTTP requests; see [PHASE_FOUR_TEST_EXECUTION_REPORT.md](archive/tests/PHASE_FOUR_TEST_EXECUTION_REPORT.md) |
| 2027-01-01 | Phase 4 – Task 6 | Final Phase 4 audit suite re-run (`pytest tests -v`) | PASS | `62 passed, 9 warnings in 1.84s` (`0 failed`, `0 skipped`, 9 upstream `StarletteDeprecationWarning` warnings) — see [PHASE_FOUR_AUDIT_REPORT.md](archive/audits/PHASE_FOUR_AUDIT_REPORT.md) |
| 2027-01-01 | Phase 5 – Task 2 | Pollution classifier unit tests + full suite (`pytest tests`) | PASS | Classifier: `35 passed in 0.10s`; Full suite: `97 passed, 9 warnings in 2.03s` — verified exact PM2.5/PM10 boundaries, worst-of-two, single/both missing, invalid inputs, UTC/naive timestamps, JSON output, and contract stability |
| 2027-01-01 | Phase 5 – Task 3 | Official AQI readiness evaluator + full suite (`pytest tests`) | PASS | Readiness: `15 passed in 0.07s`; Full suite: `112 passed, 9 warnings in 2.03s` — verified CPCB prerequisites, 16h/24h & 8h averaging, 3-pollutant + PM rule, MQ rejection, instantaneous rejection, `null`/invalid handling, and `official_aqi_available: false` |
| 2027-01-01 | Phase 5 – Task 4 | Classification & readiness API integration (`pytest tests`) | PASS | Integration: `7 passed, 1 warning in 0.78s`; Full suite: `119 passed, 9 warnings in 2.11s` — verified `pollution_classification` & `official_aqi_readiness` in `202` responses, MQ exclusion, missing PM handling, `422` rejection without classification, and `persisted: false` |
| 2027-01-01 | Phase 5 – Task 5 | Comprehensive Phase 5 E2E validation (`pytest tests -v`) | PASS | `132 passed, 15 warnings in 2.61s` (`0 failed`, `0 skipped`) — added `tests/integration/test_phase_five_end_to_end.py` (`13` new tests); see [PHASE_FIVE_TEST_EXECUTION_REPORT.md](archive/tests/PHASE_FIVE_TEST_EXECUTION_REPORT.md) |
| 2027-01-01 | Phase 5 – Task 6 | Final Phase 5 audit suite re-run (`pytest tests -v`) | PASS | `132 passed, 15 warnings in 2.59s` (`0 failed`, `0 skipped`, 15 upstream `StarletteDeprecationWarning` warnings) — see [PHASE_FIVE_AUDIT_REPORT.md](archive/audits/PHASE_FIVE_AUDIT_REPORT.md) |
| 2027-01-01 | Phase 6 – Task 2 | Pollution alert engine unit tests + full suite (`pytest tests -v`) | PASS | Alert engine: `17 passed in 0.15s`; Full suite: `149 passed, 15 warnings in 2.72s` (`0 failed`, `0 skipped`) — see [POLLUTION_ALERT_ENGINE.md](archive/history/POLLUTION_ALERT_ENGINE.md) |
| 2027-01-01 | Phase 6 – Task 3 | FastAPI alert API integration + full suite (`pytest tests -v`) | PASS | Focused: `10 passed, 1 warning in 0.76s`; Full suite: `159 passed, 15 warnings in 2.96s` (`0 failed`, `0 skipped`) — see [ALERT_API_INTEGRATION.md](archive/history/ALERT_API_INTEGRATION.md) |
| 2027-01-01 | Phase 6 – Task 4 | Comprehensive Phase 6 alert validation (`pytest tests -v`) | PASS | Unit: `17 passed in 0.08s`; API integration: `10 passed in 0.97s`; E2E validation: `8 passed in 0.74s`; Full suite: `167 passed, 15 warnings in 2.90s` (`0 failed`, `0 skipped`) — see [PHASE_SIX_TEST_EXECUTION_REPORT.md](archive/tests/PHASE_SIX_TEST_EXECUTION_REPORT.md) |
| 2027-01-01 | Phase 6 – Task 5 | Final Phase 6 audit suite re-run (`pytest tests -v`) | PASS | `167 passed, 15 warnings in 3.04s` (`0 failed`, `0 skipped`, 15 upstream `StarletteDeprecationWarning` warnings) — see [PHASE_SIX_AUDIT_REPORT.md](archive/audits/PHASE_SIX_AUDIT_REPORT.md) |
| 2027-01-01 | Phase 7 – Task 2 | In-memory telemetry store & query APIs (`pytest tests -v`) | PASS | Unit: `5 passed in 0.07s`; API integration: `5 passed, 1 warning in 0.78s`; Full suite: `177 passed, 15 warnings in 3.25s` (`0 failed`, `0 skipped`) — see [TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md](archive/history/TELEMETRY_QUERY_API_AND_IN_MEMORY_STORE.md) |
| 2027-01-01 | Phase 7 – Task 3 | Dashboard config, formatting & HTTPX client (`pytest`) | PASS | Config: `8 passed in 0.05s`; Formatting: `3 passed in 0.09s`; API client: `3 passed in 0.12s`; Full suite: `191 passed, 15 warnings in 3.12s` (`0 failed`, `0 skipped`) — see [DASHBOARD_API_CLIENT_AND_FORMATTING.md](archive/history/DASHBOARD_API_CLIENT_AND_FORMATTING.md) |
| 2027-01-01 | Phase 7 – Task 4 | Streamlit dashboard foundation & `AppTest` (`pytest`) | PASS | Focused: `6 passed in 1.83s`; Full suite: `197 passed, 15 warnings in 4.76s` (`0 failed`, `0 skipped`; no browser visual capture in sandbox) — see [DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md](archive/history/DASHBOARD_OVERVIEW_AND_LIVE_METRICS.md) |
| 2027-01-01 | Phase 7 – Task 5 | Alert panel, ack controls & Plotly charts (`pytest`) | PASS | Focused: `8 passed in 5.58s`; Full suite: `203 passed, 15 warnings in 7.13s` (`0 failed`, `0 skipped`; no browser visual capture in sandbox) — see [DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md](archive/history/DASHBOARD_ALERTS_AND_HISTORICAL_CHARTS.md) |
| 2027-01-01 | Phase 7 – Task 6 | Live stack E2E + full regression (`pytest tests -q`) | PASS | Focused: `26 passed in 2.91s`; Full suite: `203 passed, 15 warnings in 6.06s`; Live `uvicorn` + `simulator.cli` + `DashboardApiClient` + `AppTest` verified all 5 scenarios (no browser screenshots in sandbox) — see [PHASE_SEVEN_TEST_EXECUTION_REPORT.md](archive/tests/PHASE_SEVEN_TEST_EXECUTION_REPORT.md) |
| 2027-01-01 | Phase 7 – Task 7 | Final Phase 7 audit & width deprecation fix (`pytest`) | PASS | Focused: `26 passed in 3.03s`; Full suite: `203 passed, 15 warnings in 6.57s` (`0 failed`, `0 skipped`); live 5-step alert lifecycle verified; zero `use_container_width` warnings — see [PHASE_SEVEN_AUDIT_REPORT.md](archive/audits/PHASE_SEVEN_AUDIT_REPORT.md) |
| 2027-01-01 | Phase 8 – Task 2 | SQLite connection & migration infrastructure (`pytest`) | PASS | Focused: `5 passed, 1 warning in 1.03s`; Full suite: `209 passed, 15 warnings in 8.08s` (`0 failed`, `0 skipped`; CRUD persistence NOT implemented yet) — see [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) |
| 2027-01-01 | Phase 8 – Task 3 | SQLite telemetry persistence & restart recovery (`pytest`) | PASS | Full suite: `214 passed, 15 warnings in 6.89s` (`0 failed`, `0 skipped`; real file-backed restart test passed; alerts remain in-memory until Task 4) — see [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) |
| 2027-01-01 | Phase 8 – Task 4 | SQLite alert lifecycle persistence & restart (`pytest`) | PASS | Full suite: `218 passed, 15 warnings in 7.65s` (`0 failed`, `0 skipped`; active & acked alert restart + atomic rollback + `alert_events` trail verified) — see [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md) |
| 2027-01-01 | Phase 8 – Task 5 | Historical telemetry query API & validation (`pytest`) | PASS | Focused: `2 passed, 1 warning in 0.88s`; Full suite: `220 passed, 15 warnings in 7.71s` (`0 failed`, `0 skipped`; pagination, inclusive UTC filters, `device_id`, `NULL` fields, `422` validation, `500` DB error & latest/recent compatibility verified) — see [API_REFERENCE.md](API_REFERENCE.md) |
| 2027-01-01 | Phase 8 – Task 5 (Review) | Timestamp semantics & API validation audit (`pytest`) | PASS | Focused: `22 passed, 1 warning in 1.11s`; Full suite: `221 passed, 15 warnings in 8.10s` (`0 failed`, `0 skipped`; verified `NaN`/`Infinity`/`-Infinity` → `400`, negative PM/MQ, DHT22 bounds, invalid types/timestamps/`source_type` → `422` with `0` SQLite rows written, and `NULL` preservation through `GET /api/v1/readings/history`) — see [API_REFERENCE.md](API_REFERENCE.md) |
| 2027-01-01 | Phase 8 – Task 6 | E2E data logging, restart recovery, live continuous sim & dashboard labels | PASS | Focused E2E + dashboard charts: `4 passed, 1 warning in 4.70s`; Full suite: `223 passed, 15 warnings in 8.17s` (`0 failed`, `0 skipped`); Live `uvicorn` + `simulator.cli --continuous --interval 5 --seed 42` wrote `2` SQLite rows (`integrity_check=ok`, `fk_violations=0`, query timings `recent=23.91ms`, `history=32.54ms`, `alerts=13.44ms`, `alert_history=32.23ms`; no live browser visual capture in sandbox) |
| 2027-01-01 | Phase 8 – Task 7 | Final Phase 8 audit, docs links & regression suite (`pytest`) | PASS | Focused Phase 8 audit (10 files): `39 passed, 3 warnings in 5.91s`; Full suite: `223 passed, 15 warnings in 9.62s` (`0 failed`, `0 skipped`); `0` broken docs links, `0` dashboard backend imports, fresh schema `integrity_check=ok`, `fk_violations=0` — see [PHASE_EIGHT_AUDIT_REPORT.md](archive/audits/PHASE_EIGHT_AUDIT_REPORT.md) |
| 2027-01-01 | Phase 9 – Task 6 | E2E reporting workflow (`simulator` → SQLite → CSV/TXT → API → `DashboardApiClient`) | PASS | Focused Phase 9 suite (`5` files): `20 passed, 1 warning in 4.27s`; Full suite: `243 passed, 15 warnings in 11.01s` (`0 failed`, `0 skipped`); Live `uvicorn` + `simulator.cli --count 3 --interval 2 --seed 42` temp DB probe: `live_rows=3`, `csv_rows=3`, `csv_ms=16.27ms`, `txt_ms=8.93ms`, `integrity=ok`, `fk_violations=0` (no live browser capture in sandbox) |
| 2027-01-01 | Phase 9 – Task 7 | Final Phase 9 audit, docs links & regression suite (`pytest`) | PASS | Focused Phase 9 + persistence (`6` files): `22 passed, 1 warning in 4.83s`; Full suite: `243 passed, 15 warnings in 11.27s` (`0 failed`, `0 skipped`); `0` broken docs links across `60` files, `0` dashboard backend imports, fresh schema `integrity_check=ok`, `fk_violations=0` — see [PHASE_NINE_AUDIT_REPORT.md](archive/audits/PHASE_NINE_AUDIT_REPORT.md) |
| 2026-12-31 | Phase 1 | Directory structure & `.gitkeep` check | PASS | 18 organizational leaf directories created with `.gitkeep`; zero application source code created |

---

## Report Template (For Future Phases)

Use this template after each implementation phase:

```text
Phase / Milestone:
Date:
Scope Tested:
Validation Steps Performed:
Expected Outcome:
Actual Outcome:
Status: PASS / FAIL / BLOCKED
Notes / Follow-Up Actions:
```
