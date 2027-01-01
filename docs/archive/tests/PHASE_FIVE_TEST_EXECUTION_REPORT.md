# Phase 5 Test Execution Report

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 5 – Task 5 (Comprehensive Pollution Classification & API Validation)
- **Test Status:** **132 passed, 0 failed, 0 skipped** (15 upstream `StarletteDeprecationWarning` warnings)
- **Execution Date:** `2027-01-01`
- **Last Updated:** 2027-01-01

---

## 1. Test Objective & Scope Reviewed

Validated all Phase 5 components end-to-end without modifying approved thresholds, telemetry contract, or adding SQLite/alerts/UI/official AQI calculation:

- `backend/app/core/thresholds.py`
- `backend/app/services/pollution_classifier.py`
- `backend/app/services/aqi_readiness.py`
- `backend/app/services/ingestion.py`
- `backend/app/api/routes.py`
- `backend/app/schemas/telemetry.py`
- `simulator/validation.py`

---

## 2. Exact Test Command & Actual Results

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

- **Result:** **`132 passed, 15 warnings in 2.61s`** (`0 failed`, `0 skipped`).

| Test File | Count | Result | Coverage |
| --- | --- | --- | --- |
| `tests/unit/test_virtual_sensor_acquisition.py` | `7` | PASS | Flat contract, 5 scenarios, bounds, seeding, CLI |
| `tests/unit/test_sensor_validation.py` | `19` | PASS | Metadata, UTC, types/bool/`NaN`/`±Inf`, bounds, PM ordering, batch |
| `tests/unit/test_sensor_scheduler.py` | `10` | PASS | Monotonic intervals, DHT22 2 s, overrun resync, errors, shutdown |
| `tests/integration/test_api_and_transport.py` | `15` | PASS | Health, ingestion, HTTPX retries/errors, E2E runner |
| `tests/integration/test_sensor_scenario_validation.py` | `11` | PASS | 5 scenarios E2E, missing `null` matrix, failure stats, no overlap |
| `tests/unit/test_pollution_classifier.py` | `35` | PASS | All 20 exact PM2.5/PM10 boundaries, worst-of-two, missing/invalid, UTC, JSON |
| `tests/unit/test_aqi_readiness.py` | `15` | PASS | 8 CPCB pollutants, 24h/8h averaging, 16h/3-pollutant+PM rules, MQ rejection |
| `tests/integration/test_pollution_classification_api.py` | `7` | PASS | API classification, readiness, missing PM, `422` without classification |
| `tests/integration/test_phase_five_end_to_end.py` | `13` | PASS | Full pipeline across all 5 scenarios, immutability, forbidden numeric AQI keys, worst-of-two regression, invalid matrix |

---

## 3. Key Findings & Verification Summary

- **Classification Boundaries:** All 10 PM2.5 and 10 PM10 exact boundaries pass; `ThresholdBand` and `ClassificationResult` immutability verified (`FrozenInstanceError`).
- **Worst-of-Two & Missing PM:** Verified PM2.5 worse, PM10 worse, equal severity, single PM fallback, and both-missing `insufficient_data`.
- **Official AQI Readiness & Honesty:** Confirmed no forbidden numeric AQI keys (`official_aqi`, `aqi_value`, `cpcb_aqi`, `numeric_aqi`) appear anywhere in API responses; `official_aqi_available` is always `false`; MQ-135/MQ-2 are excluded.
- **Caller-Supplied Completeness Limitation:** `evaluate_aqi_readiness()` currently validates caller-supplied averaging-window declarations (`value`, `averaging_period_hours`, `valid_hours`, `is_averaged`, `window_end`) because no SQLite historical store exists yet. The FastAPI ingestion service remains strictly conservative by passing `is_averaged=False, valid_hours=0.0` for all live readings.
- **Invalid Telemetry & Response Integrity:** All invalid HTTP payloads return `400`/`422` without invoking classification; valid requests return `202 Accepted`, `persisted: false`, `storage_status: "not_persisted_in_memory_only"`.

---

## 4. Warnings (Not Suppressed)

All `15` warnings are upstream **`StarletteDeprecationWarning`** notices from `fastapi/testclient.py:1` (`1`) and `httpx/_client.py:1144` (`14`: `timeout` argument usage with `TestClient`). Zero project code warnings or failures.

---

## 5. Remaining Limitations & Conclusion

- No SQLite persistence, no official CPCB AQI calculation, no alert engine, no Streamlit dashboard, no Plotly charts, no report exports, and no physical ESP32/sensor testing yet.
- **Conclusion:** **PASS — All 132 automated software tests passed.** Ready for **Phase 5 – Task 6** final audit upon project-owner approval.
