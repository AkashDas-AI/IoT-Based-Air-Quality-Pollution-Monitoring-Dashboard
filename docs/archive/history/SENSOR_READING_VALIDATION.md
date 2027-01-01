# Sensor Reading Validation and Error Handling

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 4 – Task 2 (Sensor Reading Validation & Error Handling)
- **Status:** IMPLEMENTED – TESTED (Standalone Validation Module; No API/DB Coupling Yet)
- **Last Updated:** 2027-01-01

---

## 1. Overview & Architecture

Module: [../simulator/validation.py](../../../simulator/validation.py)

Validates telemetry records independently of sensor generation against the approved flat 10-field contract (`device_id`, `source_type`, `timestamp`, `pm1_0`, `pm2_5`, `pm10`, `mq135_signal`, `mq2_signal`, `temperature`, `humidity`).

- **Zero Silent Mutation:** Never repairs timestamps, clamps out-of-range numbers, or coerces `None` to `0`.
- **No Unexpected Fields:** Rejects legacy keys (e.g., nested `readings` or `pm25`) with `UNEXPECTED_FIELD`.
- **Public API:** `validate_record(record)` and `validate_batch(records)`.

---

## 2. Validation Rules

### Metadata Rules
- `device_id`: Required non-empty string.
- `source_type`: Required string; strictly `"simulated"` or `"esp32"`.
- `timestamp`: Required timezone-aware UTC ISO 8601 string (`Z` or `+00:00`). Naive timestamps and non-UTC offsets are rejected.

### Measurement Rules

| Field | Unit | Allowed Range | Notes |
| --- | --- | --- | --- |
| `pm1_0`, `pm2_5`, `pm10` | µg/m³ | `0.0` – `1000.0` | PMS5003 max range reference |
| `mq135_signal`, `mq2_signal` | Generic raw-equiv | `0.0` – `4095.0` | Simulator 12-bit ceiling (**not** ppm/CO₂/AQI) |
| `temperature` | °C | `-40.0` – `80.0` | DHT22 operating range |
| `humidity` | %RH | `0.0` – `99.9` | DHT22 extended measuring range |

- Booleans, strings, `NaN`, and `±Infinity` are rejected.
- `None` is accepted for genuinely unavailable measurements and preserved intact.

### Cross-Field PM Ordering Policy
- Checks **every present pair**: `pm1_0 ≤ pm2_5`, `pm2_5 ≤ pm10`, `pm1_0 ≤ pm10`.
- Partially missing PM readings remain valid as long as all present pairs obey ordering.

---

## 3. Structured Result & Error Format

- `ValidationErrorDetail(field, code, category, message)` where `category` is one of `metadata`, `type`, `range`, or `consistency`.
- `ValidationResult(is_valid, data, errors)` (`.to_dict()` returns API-ready JSON structure).
- `BatchValidationResult(valid_records, invalid_records)` preserves valid records while indexing every rejected record as `(index, ValidationResult)`.

### Example Valid Result
```json
{"is_valid": true, "data": {"device_id": "sim-node-alpha", "source_type": "simulated", "timestamp": "2027-01-01T08:00:00Z", "pm1_0": 9.4, "pm2_5": 14.7, "pm10": 23.7, "mq135_signal": 126.7, "mq2_signal": 97.4, "temperature": 24.6, "humidity": 49.2}, "errors": []}
```

### Example Invalid Result
```json
{"is_valid": false, "data": null, "errors": [{"field": "source_type", "code": "INVALID_SOURCE_TYPE", "category": "metadata", "message": "source_type must be one of: simulated, esp32."}, {"field": "timestamp", "code": "INVALID_TIMESTAMP", "category": "metadata", "message": "timestamp must be a valid timezone-aware UTC ISO 8601 string ('Z' or '+00:00')."}, {"field": "pm2_5", "code": "OUT_OF_RANGE", "category": "range", "message": "pm2_5 value -5.0 is outside allowed range [0.0, 1000.0]."}]}
```

---

## 4. Automated Testing & Actual Results

Test suite: [../tests/unit/test_sensor_validation.py](../../../tests/unit/test_sensor_validation.py)

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit -v
```

- **Actual Result:** **`26 passed in 0.09s`** (19 validation tests + 7 Task 1 acquisition tests).
- Covered: valid simulated/`esp32`/assembler records, missing metadata, invalid `source_type` & unexpected `readings`, naive/non-UTC/malformed timestamps, valid `Z`/`+00:00` UTC timestamps, `None` preservation, invalid types & booleans, `NaN`/`±Inf`, range violations across all fields, PM ordering & partial missing PM, multi-error & non-mutation checks, and batch validation.

---

## 5. Limitations

- Standalone Python validation module only — HTTPX transport, FastAPI Pydantic schemas/endpoints, SQLite persistence, and sampling scheduling are deferred to later tasks/phases.
- No physical sensor hardware testing performed.
