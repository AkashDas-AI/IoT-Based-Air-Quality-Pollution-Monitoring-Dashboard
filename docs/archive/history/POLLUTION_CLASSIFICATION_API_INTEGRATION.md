# Pollution Classification and AQI Readiness API Integration

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 5 – Task 4 (FastAPI Classification & AQI Readiness Integration)
- **Status:** IMPLEMENTED – TESTED (In-Memory Only; **No SQLite, Alerts, Dashboard, or Official AQI Calculation**)
- **Last Updated:** 2027-01-01

---

## 1. Processing Sequence

```text
POST /api/v1/readings (JSON)
  -> Parse JSON (reject empty / malformed / non-object / NaN / Infinity with 400)
  -> simulator.validation.validate_record() (reject invalid with 422; no classification run)
  -> evaluate_ingested_telemetry(validated_data, received_at):
       1. classify_pollution(pm2_5, pm10, evaluated_at=received_at)
       2. evaluate_aqi_readiness(instantaneous_pm_windows, evaluated_at=received_at)
  -> 202 Accepted (persisted: false, storage_status: "not_persisted_in_memory_only")
```

- Uses **only** `pm2_5` and `pm10` — never `mq135_signal` or `mq2_signal`.
- Marks present PM values strictly as `is_averaged: False`, `valid_hours: 0.0` (never fabricates 24-hour averages or missing pollutants).
- Does **not** calculate an official CPCB AQI number (`official_aqi_available: false`).

---

## 2. Extended Response Schema (`POST /api/v1/readings` → `202 Accepted`)

Preserves all top-level Phase 4 fields (`status`, `persisted: false`, `storage_status: "not_persisted_in_memory_only"`, `received_at`, `data`) and adds:

- **`pollution_classification` (`PollutionClassificationResponse`):** `status`, `classification_type` (`"project_defined_educational"`), `official_aqi_status` (`"unavailable"`), `category`, `severity_rank`, `pm2_5`, `pm10`, `unit` (`"µg/m³"`), `basis`, `evaluated_at`, `message`.
- **`official_aqi_readiness` (`OfficialAqiReadinessResponse`):** `status`, `official_aqi_available` (`false`), `qualifying_pollutants`, `insufficient_pollutants`, `missing_pollutants`, `required_averaging_periods`, `data_completeness`, `reason`, `evaluated_at`.

### Example Response (Valid `normal` Sample)

```json
{
  "status": "accepted",
  "persisted": false,
  "storage_status": "not_persisted_in_memory_only",
  "received_at": "2027-01-01T08:00:00Z",
  "data": {
    "device_id": "sim-node-alpha",
    "source_type": "simulated",
    "timestamp": "2027-01-01T08:00:00Z",
    "pm1_0": 9.4,
    "pm2_5": 14.7,
    "pm10": 23.7,
    "mq135_signal": 126.7,
    "mq2_signal": 97.4,
    "temperature": 24.6,
    "humidity": 49.2
  },
  "pollution_classification": {
    "status": "classified",
    "classification_type": "project_defined_educational",
    "official_aqi_status": "unavailable",
    "category": "Good",
    "severity_rank": 1,
    "pm2_5": 14.7,
    "pm10": 23.7,
    "unit": "µg/m³",
    "basis": "worst_of_pm2_5_and_pm10",
    "evaluated_at": "2027-01-01T08:00:00Z",
    "message": "Project-defined category 'Good' (rank 1) selected as worst of PM2.5 (Good) and PM10 (Good)."
  },
  "official_aqi_readiness": {
    "status": "insufficient_pollutants",
    "official_aqi_available": false,
    "qualifying_pollutants": [],
    "insufficient_pollutants": ["pm10", "pm2_5"],
    "missing_pollutants": ["no2", "so2", "nh3", "pb", "co", "o3"],
    "required_averaging_periods": {"pm2_5": 24, "pm10": 24, "no2": 24, "so2": 24, "nh3": 24, "pb": 24, "co": 8, "o3": 8},
    "data_completeness": {"pm10": 0.0, "pm2_5": 0.0},
    "reason": "Only 0 qualifying pollutant(s) available; official CPCB AQI requires >= 3 including pm2_5 or pm10.",
    "evaluated_at": "2027-01-01T08:00:00Z"
  }
}
```

---

## 3. Missing & Invalid Telemetry Behaviour

- **Both PM fields `null`:** `202 Accepted` with `pollution_classification.status = "insufficient_data"`, `category = null`, `basis = "no_valid_pm_data"`, and `official_aqi_readiness.status = "unavailable"`.
- **Single PM field `null`:** Classified from the remaining valid PM field (`"pm2_5_only"` or `"pm10_only"`).
- **Invalid telemetry:** Rejected with `400` or `422` **before** classification or readiness evaluation runs.

---

## 4. Automated Testing & Actual Results

Test suite: [../tests/integration/test_pollution_classification_api.py](../../../tests/integration/test_pollution_classification_api.py)

```powershell
.\.venv\Scripts\python.exe -m pytest tests/integration/test_pollution_classification_api.py -v
.\.venv\Scripts\python.exe -m pytest tests -q
```

- **Integration Suite:** **`7 passed, 1 warning in 0.78s`**
- **Full Project Suite:** **`119 passed, 9 warnings in 2.11s`** *(9 upstream `StarletteDeprecationWarning` notices from `starlette.testclient`)*

---

## 5. Limitations

- **No SQLite persistence** (`persisted: false`), **no official CPCB AQI calculation**, **no alert engine**, **no Streamlit dashboard updates**, and **no physical ESP32 integration** yet.
