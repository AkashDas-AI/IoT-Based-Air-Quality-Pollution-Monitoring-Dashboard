# Alert API Integration

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 6 – Task 3 (FastAPI Integration of Pollution Alert Engine)
- **Status:** IMPLEMENTED – TESTED (`10` new integration tests; `159` total tests passing; in-memory only)
- **Last Updated:** 2027-01-01

---

## 1. Integration Architecture & Data Flow

The existing standalone `PollutionAlertEngine` is integrated into FastAPI via application-scoped `lifespan` ownership (`app.state.alert_engine`) with **zero** duplicated severity or lifecycle logic:

```text
POST /api/v1/readings
    │
    ├──► JSON & Contract Validation (simulator.validation.validate_record)
    │        └── Invalid → 400 / 422 (alert engine NOT invoked)
    │
    ├──► Phase 5 Pollution Classifier (project_defined_educational)
    │        │
    │        └──► App-Owned PollutionAlertEngine (app.state.alert_engine)
    │                 └──► alert_evaluation in 202 Accepted response
    │
    └──► Phase 5 Official AQI Readiness Evaluator (never triggers pollution alerts)
```

---

## 2. Application Lifecycle & Engine Ownership

In `backend/app/main.py`:

```python
def create_app(
    alert_config: AlertConfig | None = None,
    alert_clock: Callable[[], datetime] | None = None,
) -> FastAPI:
```

- FastAPI's `lifespan` creates one `PollutionAlertEngine` instance per application and attaches it to `application.state.alert_engine`.
- There is **no** unmanaged module-level global alert engine; separate `create_app()` instances maintain completely isolated alert state.
- Route helper `_get_alert_engine(request)` raises a visible `RuntimeError` (resulting in HTTP `500`) if the lifespan context was not started—never failing silently.
- Tests inject deterministic `alert_clock` and `alert_config` cleanly via `create_app(...)` inside `with TestClient(app) as client:`.

---

## 3. Telemetry Ingestion Integration (`POST /api/v1/readings`)

- Preserves HTTP `202 Accepted`, `persisted: false`, `storage_status: "not_persisted_in_memory_only"`, `data`, `pollution_classification`, and `official_aqi_readiness`.
- Adds `alert_evaluation` (`AlertEvaluationApiResponse`) using `evaluate_ingested_alerts(result.data, classification, received_at, alert_engine)`:
  - `action`: `"created"` | `"suppressed"` | `"escalated"` | `"updated_deescalated"` | `"resolved"` | `"no_alert"` | `"suppressed_post_resolve_cooldown"` | `"skipped_insufficient_data"` | `"skipped_invalid_input"`.
  - Only `project_defined_educational` classifications with `status="classified"` may trigger or update alerts.
  - Raw `mq135_signal`/`mq2_signal` and `official_aqi_readiness` **never** trigger pollution alerts.
  - Missing PM readings (`insufficient_data`) **never** auto-resolve open alerts.
  - Invalid payloads (`400`/`422`) **never** invoke the alert engine.
  - `notification_status` is always `"not_sent"`.

---

## 4. Alert Query & Acknowledgement Endpoints

### `GET /api/v1/alerts`
- Returns currently open (`active` and `acknowledged`) alerts from the app-owned engine.
- Optional query parameter: `?device_id=...`.
- HTTP `200 OK`:
```json
{
  "alerts": [],
  "count": 0,
  "storage_mode": "in_memory_only"
}
```

### `GET /api/v1/alerts/history`
- Returns bounded in-memory resolved alert history ordered **`oldest_to_newest`**.
- Optional query parameter: `?device_id=...`.
- HTTP `200 OK`:
```json
{
  "alerts": [],
  "count": 0,
  "ordering": "oldest_to_newest",
  "max_history_entries": 1000,
  "storage_mode": "in_memory_only"
}
```

### `POST /api/v1/alerts/{alert_id}/acknowledge`
- Delegates to `alert_engine.acknowledge_alert(alert_id)`.
- HTTP status mapping:

| Engine Result `status` | HTTP Status | Meaning |
| --- | ---: | --- |
| `acknowledged` | `200 OK` | Active alert acknowledged; UTC `acknowledged_at` recorded |
| `already_acknowledged` | `200 OK` | Repeated ack; original timestamp preserved |
| `not_found` | `404 Not Found` | Unknown or evicted `alert_id` |
| `already_resolved` | `409 Conflict` | Resolved alert cannot be acknowledged as active |
| `invalid_input` | `400 Bad Request` | Blank/invalid `alert_id` or timestamp |

---

## 5. Response Schemas & Serialization

Added Pydantic response models in `backend/app/schemas/telemetry.py`:
- `AlertRecordResponse`
- `AlertEvaluationApiResponse`
- `AlertListResponse`
- `AlertHistoryResponse`
- `AlertAcknowledgementApiResponse`

All models serialize immutable snapshots produced by `.to_dict()`; internal locks, deques, and dictionaries are never exposed. All timestamps are timezone-aware UTC ISO 8601 strings ending in `Z`.

---

## 6. Test Results

- **Focused Integration Suite:** `tests/integration/test_alert_api_integration.py`
  - Command: `.\.venv\Scripts\python.exe -m pytest tests/integration/test_alert_api_integration.py -v`
  - Result: **`10 passed, 1 warning in 0.76s`**
- **Complete Suite:** `.\.venv\Scripts\python.exe -m pytest tests -v`
  - Result: **`159 passed, 15 warnings in 2.96s`** (`0 failed`, `0 skipped`, 15 upstream `StarletteDeprecationWarning` notices).
- Existing integration tests (`test_api_and_transport.py`, `test_phase_five_end_to_end.py`, `test_sensor_scenario_validation.py`) were updated only to enter `with TestClient(create_app()) as client:` so FastAPI's `lifespan` initializes `app.state.alert_engine`.

---

## 7. Limitations & Explicit Non-Implementations

- **In-Memory Only:** Active alerts, acknowledgements, cooldowns, and resolved history are lost when the backend process restarts.
- **Single-Process Concurrency Only:** Thread-safe within one Python process via `threading.RLock`, not across multiple workers.
- **No SQLite Persistence:** Database storage is deferred to the database phase.
- **No External Notifications:** Email, SMS, push, webhook, LED, and buzzer delivery are not implemented (`notification_status="not_sent"`).
- **No Dashboard UI:** Streamlit alert widgets belong to the dashboard phase.
- **No Official CPCB AQI Alerts:** Driven strictly by project-defined educational `PM2.5`/`PM10` classifications.
