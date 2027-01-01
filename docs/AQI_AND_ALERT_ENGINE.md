# AQI, Pollution Classification, and Alert Engine

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Implemented and Tested** (Phases 5–6 Completed & Approved; SQLite-Persisted in Phase 8)
- **Source of Truth:** `backend/app/core/{thresholds,alert_config}.py`, `backend/app/services/{pollution_classifier,aqi_readiness,alert_engine}.py`, `backend/app/db/alert_repository.py`
- **Last Updated:** 2027-01-01

---

## 1. Project-Defined Educational Pollution Classification

> **Important Distinction:** The categories below are **project-defined educational classifications** using instantaneous `PM2.5` and `PM10` only. They are **NOT official CPCB National AQI values or regulatory designations**. Raw `MQ-135` / `MQ-2` signals are **never** used for classification or AQI.

| Project Category | Rank | PM2.5 (µg/m³) | PM10 (µg/m³) |
| --- | ---: | --- | --- |
| **`Good`** | `1` | `[0.0, 30.0]` | `[0.0, 50.0]` |
| **`Moderate`** | `2` | `(30.0, 90.0]` | `(50.0, 150.0]` |
| **`Poor`** | `3` | `(90.0, 120.0]` | `(150.0, 250.0]` |
| **`Very Poor`** | `4` | `(120.0, 250.0]` | `(250.0, 430.0]` |
| **`Hazardous`** | `5` | `(250.0, 1000.0]` | `(430.0, 1000.0]` |

- **Decision Rule:** Evaluate valid `pm2_5` and `pm10` independently; when both are present, select the **worst (highest rank)** (`basis="worst_of_pm2_5_and_pm10"`). If only one is present, use it (`pm2_5_only` / `pm10_only`). If both are `None`, return `status="insufficient_data"`, `category=None` (never coerce to `0`).
- **Tag:** Always emits `classification_type="project_defined_educational"` and `official_aqi_status="unavailable"`.

---

## 2. Official CPCB National AQI Methodology & Data-Readiness Evaluator

Under India's **Central Pollution Control Board (CPCB) National Air Quality Index (NAQI)**:

| Official CPCB Category | AQI Index Range | PM2.5 (24-hr, µg/m³) | PM10 (24-hr, µg/m³) |
| --- | --- | --- | --- |
| Good | `0–50` | `0–30` | `0–50` |
| Satisfactory | `51–100` | `31–60` | `51–100` |
| Moderately Polluted | `101–200` | `61–90` | `101–250` |
| Poor | `201–300` | `91–120` | `251–350` |
| Very Poor | `301–400` | `121–250` | `351–430` |
| Severe | `401–500` | `> 250` | `> 430` |

- **Sub-Index Formula:** $I_i = \frac{I_{\text{HI}} - I_{\text{LO}}}{B_{\text{HI}} - B_{\text{LO}}} \times (C_i - B_{\text{LO}}) + I_{\text{LO}}$
- **Official Data-Sufficiency Rules:**
  - **≥ 16 hours** of valid data required for an individual pollutant sub-index.
  - **≥ 3 qualifying pollutants** required for an overall AQI, and **at least one must be `PM2.5` or `PM10`**.
  - Satisfying the 16-hour rule for 1 or 2 pollutants does **NOT** satisfy the 3-pollutant overall AQI requirement.
  - **Averaging periods:** `24-hour` for `PM2.5`, `PM10`, `NO₂`, `SO₂`, `NH₃`, `Pb`; `8-hour` for `CO`, `O₃`.
- **Current Implementation (`backend/app/services/aqi_readiness.py`):** Evaluates readiness prerequisites only — **never computes or invents an official numeric AQI**.
- **Trust-Boundary Limitation:** `evaluate_aqi_readiness()` validates caller-supplied averaging-window declarations (`valid_hours`, `is_averaged`, `averaging_period_hours`). Instantaneous ingestion always supplies `valid_hours=0.0, is_averaged=False`, so **Official CPCB AQI is always `UNAVAILABLE`**.

### Primary Official CPCB References
1. **CPCB** — *How is AQI calculated?* — https://www.cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvSG93X0FRSV9DYWxjdWxhdGVkLnBkZg%3D%3D
2. **CPCB** — *About National Air Quality Index* — https://www.cpcb.gov.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvQWJvdXRfQVFJLnBkZg%3D%3D
3. **CPCB** — *National Air Quality Index, Final Technical Report* — https://app.cpcbccr.com/ccr_docs/FINAL-REPORT_AQI_.pdf

---

## 3. Alert Engine Rules, Configuration & Lifecycle

Implemented in `backend/app/services/alert_engine.py` with immutable config in `backend/app/core/alert_config.py` and SQLite persistence in `backend/app/db/alert_repository.py`.

### Severity & Rule Mapping

| Pollution Category | Severity | Rank | Rule ID | Action |
| --- | --- | ---: | --- | --- |
| `Good` | `normal` | `0` | `none` | Resolves any open alert for the device |
| `Moderate` | `low` | `1` | `POLL_PM_LOW` | Create / evaluate low alert |
| `Poor` | `medium` | `2` | `POLL_PM_MEDIUM` | Create / evaluate medium alert |
| `Very Poor` | `high` | `3` | `POLL_PM_HIGH` | Create / evaluate high alert |
| `Hazardous` | `critical` | `4` | `POLL_PM_CRITICAL` | Create / evaluate critical alert |

### Centralized Alert Configuration Defaults (`alert_config.py`)
- `default_cooldown_seconds = 300`
- `retrigger_after_resolve_seconds = 0`
- `allow_escalation_bypass_cooldown = True`
- `max_history_entries = 1000`

### Lifecycle & Persistence Rules
```mermaid
stateDiagram-v2
    [*] --> active: Non-Good classified reading
    active --> active: Same/lower severity (suppressed) or Escalation (bypasses cooldown)
    active --> acknowledged: POST /api/v1/alerts/{id}/acknowledge
    acknowledged --> active: Higher severity escalation
    active --> resolved: Classified Good reading
    acknowledged --> resolved: Classified Good reading
    resolved --> [*]
```

- **Never triggers or resolves** on `insufficient_data`, `invalid_input`, `official_aqi_readiness`, or raw MQ signals.
- **Thread-safety & persistence:** `PollutionAlertEngine` uses internal locking per FastAPI app instance. Phase 8 persists alerts and append-only `alert_events` atomically in SQLite with partial unique index `idx_alerts_one_open_per_device`. On `sqlite3.Error`, `_resync_alert_engine()` restores committed state from SQLite. On startup, `lifespan` calls `restore_state()`.
- **External notifications:** Not implemented (`notification_status` remains `"not_sent"`).
