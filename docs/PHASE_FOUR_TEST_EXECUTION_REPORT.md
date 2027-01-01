# Phase 4 Test Execution Report

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 4 – Task 5 (Scenario, Validation, Transport & Scheduling Test Execution)
- **Test Status:** **62 passed, 0 failed, 0 skipped** (9 upstream `StarletteDeprecationWarning` warnings)
- **Last Updated:** 2027-01-01

---

## 1. Test Environment

- **OS / Shell:** Windows / PowerShell
- **Python:** `3.11.0` (`.venv\Scripts\python.exe`)
- **Runner:** `pytest 9.2.0` (`anyio-4.17.0` plugin)
- **Execution Mode:** Automated **in-process software tests** via FastAPI `TestClient` and `httpx.MockTransport` *(no live network server and no physical ESP32 hardware)*.

## 2. Test Command

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

- **Summary:** **`62 passed, 9 warnings in 2.03s`** (`0 failed`, `0 skipped`).

---

## 3. Suite Breakdown

| Test File | Test Count | Result | Key Coverage |
| --- | --- | --- | --- |
| `tests/unit/test_virtual_sensor_acquisition.py` | `7` | PASS | Flat 10-field contract, bounds, PM ordering, 5 scenarios, seeding, `None` missing values, CLI |
| `tests/unit/test_sensor_validation.py` | `19` | PASS | Metadata, UTC `Z`/`+00:00`, naive/non-UTC rejection, types/bool/`NaN`/`±Inf`, bounds, PM ordering, partial missing PM, non-mutation, batch validation |
| `tests/unit/test_sensor_scheduler.py` | `10` | PASS | Intervals, DHT22 2 s policy, UTC timestamps, validation gating, `generation_error`/`validation_exception`/`emission_error` isolation, overrun resynchronization, prompt shutdown/restart, CLI |
| `tests/integration/test_api_and_transport.py` | `15` | PASS | `GET /api/v1/health`, `POST /api/v1/readings`, `202`/`400`/`422`, raw `NaN`/`Infinity`, `null` preservation, HTTPX 4xx no-retry / 5xx/timeout/connection bounded retry, invalid response, E2E runner |
| `tests/integration/test_sensor_scenario_validation.py` | `11` | PASS | All 5 scenarios E2E, single/multiple/all missing fields as `null`, mixed batch isolation, HTTP 400/422/5xx/connection/invalid-body runner stats, max 1 concurrent HTTP request, overrun resynchronization |

---

## 4. Scenario & Requirement Results (Expected vs. Actual)

- **All 5 Scenarios (`normal`, `moderate`, `hazardous`, `smoke_event`, `temp_humidity_variation`):** 10 records each streamed through `Sensors → Assembler → Validation → HTTPX → FastAPI`; **expected** `202 Accepted`, `persisted: false`, valid flat 10-field payload, `normal < moderate < hazardous` PM2.5 mean, `smoke_event` sharp spike, `temp_humidity_variation` ambient swing → **Actual: PASS**.
- **Missing & Invalid Readings:** Individual/multiple/all-PM/MQ/temp/humidity `null` values preserved as `null` (`202`); negative/out-of-range/`NaN`/`Infinity`/bad types/invalid `source_type`/naive & non-UTC timestamps/PM ordering/unexpected fields rejected (`400`/`422`); mixed batch preserves valid records → **Actual: PASS**.
- **Network & Retry Failures:** `400`/`422` not retried (`1` attempt); `5xx` bounded retries exhausted (`1 + 2 = 3` attempts); connection refused & timeout tracked in `failed_network`; non-JSON `2xx` tracked in `failed_invalid_response`; zero failed deliveries counted as delivered → **Actual: PASS**.
- **Sampling & Scheduling (Monotonic interval scheduling with overrun resynchronization and no catch-up bursts):** Default `5.0 s`, DHT22 `2.0 s` minimum, `--allow-fast-interval` override, prompt shutdown/restart, strictly serialized HTTP requests (`max_in_flight == 1`), overrun counter incremented → **Actual: PASS**.

---

## 5. Known Warnings & Limitations

- **9 Upstream Warnings:** `StarletteDeprecationWarning` from `fastapi/testclient.py` (`httpx` / `timeout` deprecation notices inside upstream `starlette.testclient`). No test failures or project code warnings.
- **No Database Persistence:** All accepted readings report `persisted: false` (`not_persisted_in_memory_only`). SQLite is not implemented yet.
- **Software vs. Physical Testing:** All 62 tests verify **automated software behavior only**. Zero live-network server tests, Streamlit UI tests, AQI/alert tests, or physical ESP32/sensor bench tests have been performed.
- **Tests Not Yet Performed:** Phase 4 final audit (**Task 6**), SQLite persistence tests, live-server smoke test, dashboard/report tests, and all physical hardware verification checklists.
