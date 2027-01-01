# Pollution Classification Engine

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 5 – Task 2 (Project-Defined Pollution Classification Engine)
- **Status:** IMPLEMENTED – TESTED (Standalone Module; **Not Integrated into API/DB; Official AQI Unavailable**)
- **Last Updated:** 2027-01-01

---

## 1. Purpose & Module Locations

Implements the pure, deterministic, **project-defined / educational** particulate pollution classifier specified in [POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md](POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md).

- **Centralized Thresholds:** [../backend/app/core/thresholds.py](../../../backend/app/core/thresholds.py) (`ThresholdBand`, `PM2_5_THRESHOLDS`, `PM10_THRESHOLDS`)
- **Classifier Service:** [../backend/app/services/pollution_classifier.py](../../../backend/app/services/pollution_classifier.py) (`ClassificationResult`, `classify_pollution`)

Zero circular dependencies and **no** integration with FastAPI routes, SQLite, alerts, dashboard UI, or official CPCB AQI calculations.

---

## 2. Threshold Configuration (`µg/m³`, Immutable)

| Category | Rank | PM2.5 (`µg/m³`) | PM10 (`µg/m³`) |
| --- | --- | --- | --- |
| `Good` | `1` | `[0.0, 30.0]` | `[0.0, 50.0]` |
| `Moderate` | `2` | `(30.0, 90.0]` | `(50.0, 150.0]` |
| `Poor` | `3` | `(90.0, 120.0]` | `(150.0, 250.0]` |
| `Very Poor` | `4` | `(120.0, 250.0]` | `(250.0, 430.0]` |
| `Hazardous` | `5` | `(250.0, 1000.0]` | `(430.0, 1000.0]` |

---

## 3. Public Interface & Result Structure

```python
classify_pollution(pm2_5, pm10, evaluated_at=None) -> ClassificationResult
```

**`ClassificationResult` fields (frozen dataclass with `.to_dict()`):**
- `status`: `"classified"` | `"insufficient_data"` | `"invalid_input"`
- `classification_type`: `"project_defined_educational"`
- `official_aqi_status`: `"unavailable"` *(always unavailable — CPCB requirements are not met)*
- `category`: `"Good"` | `"Moderate"` | `"Poor"` | `"Very Poor"` | `"Hazardous"` | `None`
- `severity_rank`: `1..5` | `None`
- `pm2_5`, `pm10`: `float | None`
- `unit`: `"µg/m³"`
- `basis`: `"worst_of_pm2_5_and_pm10"` | `"pm2_5_only"` | `"pm10_only"` | `"no_valid_pm_data"` | `"invalid_input"`
- `evaluated_at`: UTC ISO 8601 string (`Z`)
- `message`: Explanatory message

---

## 4. Decision Rules, Missing Data, Invalid Input & Timestamps

- **Both valid:** Classify both independently and return the highest severity rank (`worst_of_pm2_5_and_pm10`).
- **One valid, one `None`:** Classify using the valid measurement (`pm2_5_only` or `pm10_only`).
- **Both `None`:** `status="insufficient_data"`, `category=None`, `severity_rank=None`, `basis="no_valid_pm_data"`.
- **Any supplied invalid value** (`< 0`, `> 1000`, `bool`, `str`, `NaN`, `±Infinity`, etc.): Returns `status="invalid_input"` without ignoring the bad value or raising unhandled exceptions.
- **Timestamps:** Defaults to current UTC clock (`Z`). Supplied `datetime` or string must be timezone-aware **UTC** (`Z` or `+00:00`); naive or non-UTC timestamps return `status="invalid_input"`.

---

## 5. Official CPCB AQI Separation

This engine **never** calculates official CPCB AQI, never treats MQ-135/MQ-2 signals as pollutant concentrations, never infers missing pollutants, and never treats 5-second readings as 24-hour averages. `official_aqi_status` is explicitly `"unavailable"`.

---

## 6. Automated Tests & Actual Results

Test suite: [../tests/unit/test_pollution_classifier.py](../../../tests/unit/test_pollution_classifier.py)

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_pollution_classifier.py -v
.\.venv\Scripts\python.exe -m pytest tests -q
```

- **Classifier Suite:** **`35 passed in 0.10s`** (all exact PM2.5/PM10 boundaries, worst-of-two, single/both missing, invalid types/booleans/`NaN`/`±Inf`/range violations, UTC/naive timestamp handling, deterministic JSON output, unchanged telemetry contract).
- **Full Project Suite:** **`97 passed, 9 warnings in 2.03s`** (warnings are upstream `StarletteDeprecationWarning` notices from `starlette.testclient`).

---

## 7. Known Limitations

- Standalone module only — not yet integrated into FastAPI ingestion, SQLite persistence, alerts, Streamlit UI, or CSV/TXT reports.
- Educational/project-defined particulate categories only — not official CPCB AQI.
