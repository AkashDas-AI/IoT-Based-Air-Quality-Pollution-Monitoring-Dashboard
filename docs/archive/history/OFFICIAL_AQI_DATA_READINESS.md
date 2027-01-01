# Official AQI Data Readiness Evaluation

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 5 – Task 3 (Official CPCB AQI Data Sufficiency & Readiness Evaluator)
- **Status:** IMPLEMENTED – TESTED (Readiness Check Only; **Does NOT Calculate Official AQI**)
- **Last Updated:** 2027-01-01

---

## 1. Purpose

Module: [../backend/app/services/aqi_readiness.py](../../../backend/app/services/aqi_readiness.py)

Standalone, deterministic evaluator that determines **only** whether supplied pollutant averaging windows satisfy documented **CPCB National AQI** prerequisites. **It does NOT calculate, approximate, or return a numeric official AQI value.** The existing project-defined pollution classifier (`pollution_classifier.py`) remains completely separate and unchanged.

---

## 2. Supported Pollutant Identifiers & Averaging Periods

| Pollutant Identifier | Required Averaging Period | Min Valid Hours (Individual Sub-Index) |
| --- | --- | --- |
| `pm2_5` | `24 h` | `16.0 h` |
| `pm10` | `24 h` | `16.0 h` |
| `no2` | `24 h` | `16.0 h` |
| `so2` | `24 h` | `16.0 h` |
| `nh3` | `24 h` | `16.0 h` |
| `pb` | `24 h` | `16.0 h` |
| `co` | `8 h` | `8.0 h` *(conservative full-window rule)* |
| `o3` | `8 h` | `8.0 h` *(conservative full-window rule)* |

- **Overall AQI Count Rule:** At least **`3` qualifying pollutant sub-indices**.
- **Particulate Requirement:** At least one qualifying pollutant must be **`pm2_5`** or **`pm10`**.
- **Excluded Signals:** Generic `mq135_signal` and `mq2_signal` are rejected as unsupported identifiers and are never treated as official pollutant concentrations.

---

## 3. Input Structure & Output Result

### Expected Entry per Pollutant Key
- `value`: non-negative finite number (or `None` → marked insufficient, never `0`)
- `averaging_period_hours`: must equal `24` or `8`
- `valid_hours`: finite number in `[0, required_hours]`
- `is_averaged`: boolean (`True` required; instantaneous readings are rejected as not averaged)
- `window_end`: timezone-aware UTC ISO 8601 string (`Z` or `+00:00`) or UTC `datetime`

### `AqiReadinessResult` Fields (Frozen Dataclass with `.to_dict()`)
- `status`: `"unavailable"` | `"insufficient_pollutants"` | `"insufficient_data_completeness"` | `"invalid_input"` | `"eligible_for_calculation"`
- `official_aqi_available`: Always `False` in Task 3 *(no numeric AQI value is computed)*
- `qualifying_pollutants`, `insufficient_pollutants`, `missing_pollutants`
- `required_averaging_periods`, `data_completeness` (ratio per pollutant)
- `reason`, `evaluated_at` (UTC ISO 8601 `Z`)

---

## 4. Current Project Telemetry Behaviour

Current Phase 4 telemetry supplies instantaneous/5-second `pm2_5` and `pm10` plus uncalibrated `mq135_signal`, `mq2_signal`, `temperature`, and `humidity` — **not** 24-hour/8-hour averaging windows or 3 qualifying pollutants. Therefore, current telemetry is **never** eligible for official CPCB AQI.

---

## 5. Automated Tests & Actual Results

Test suite: [../tests/unit/test_aqi_readiness.py](../../../tests/unit/test_aqi_readiness.py) *(synthetic test fixtures only)*

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_aqi_readiness.py -v
.\.venv\Scripts\python.exe -m pytest tests -q
```

- **Readiness Suite:** **`15 passed in 0.07s`**
- **Full Project Suite:** **`112 passed, 9 warnings in 2.03s`** *(warnings are upstream `StarletteDeprecationWarning` notices from `starlette.testclient`)*

---

## 6. Limitations

- Evaluates data-readiness prerequisites **only** — does **not** calculate official CPCB AQI.
- Standalone module only — not yet integrated into FastAPI, SQLite, alerts, or Streamlit UI.
