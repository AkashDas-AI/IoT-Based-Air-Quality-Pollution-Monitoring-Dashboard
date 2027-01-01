# Pollution Alert Engine Implementation

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 6 – Task 2 (Standalone Pollution Alert Engine)
- **Status:** IMPLEMENTED – TESTED (Integrated into FastAPI in Phase 6 – Task 3; see [ALERT_API_INTEGRATION.md](ALERT_API_INTEGRATION.md))
- **Last Updated:** 2027-01-01

---

## 1. Engine Purpose

`PollutionAlertEngine` is a standalone, deterministic, thread-safe, in-memory Python service that consumes Phase 5 `ClassificationResult` objects (from `pollution_classifier.py`) and manages the full pollution alert lifecycle defined in [ALERT_RULES_AND_LIFECYCLE.md](ALERT_RULES_AND_LIFECYCLE.md).

- **Independent:** Not yet wired into FastAPI endpoints, Pydantic HTTP response schemas, SQLite, external notifications, or Streamlit UI.
- **Educational Only:** Severity labels (`low`, `medium`, `high`, `critical`) are project-defined educational levels and **not** official CPCB emergency classifications.
- **No AQI/MQ Triggering:** Never triggers from `official_aqi_readiness` or raw `mq135_signal`/`mq2_signal` readings.

---

## 2. Module Structure

```text
backend/app/
├── core/
│   └── alert_config.py      # AlertConfig, SeverityDefinition, CATEGORY_SEVERITY_MAP
├── schemas/
│   └── alerts.py            # AlertRecord, AlertEvaluationResult, AcknowledgementResult
└── services/
    └── alert_engine.py      # PollutionAlertEngine (thread-safe in-memory state machine)
```

---

## 3. Centralized Configuration (`alert_config.py`)

`AlertConfig` is an immutable `@dataclass(frozen=True)` with strict validation in `__post_init__`:

| Field | Default | Validation Rule |
| --- | ---: | --- |
| `default_cooldown_seconds` | `300.0` | Non-negative finite `int`/`float` (booleans rejected) |
| `retrigger_after_resolve_seconds` | `0.0` | Non-negative finite `int`/`float` (booleans rejected) |
| `allow_escalation_bypass_cooldown` | `True` | Must be `bool` |
| `max_history_entries` | `1000` | Positive `int` (booleans rejected) |

---

## 4. Severity Mapping

| Pollution Category (Phase 5) | Expected Category Rank | Alert Severity | Severity Rank | Rule ID | Creates Alert? |
| --- | ---: | --- | ---: | --- | --- |
| `Good` | `1` | `normal` | `0` | `None` | No (resolves open alert) |
| `Moderate` | `2` | `low` | `1` | `POLL_PM_LOW` | Yes |
| `Poor` | `3` | `medium` | `2` | `POLL_PM_MEDIUM` | Yes |
| `Very Poor` | `4` | `high` | `3` | `POLL_PM_HIGH` | Yes |
| `Hazardous` | `5` | `critical` | `4` | `POLL_PM_CRITICAL` | Yes |

Severity rank (`0`–`4`) is intentionally distinct from Phase 5 pollution category rank (`1`–`5`). Any mismatch (e.g., `Poor` with `severity_rank=1`) is rejected as `skipped_invalid_input`.

---

## 5. Alert Payload (`AlertRecord`)

Immutable dataclass with `.to_dict()` returning isolated JSON-compatible data (mutating the returned dict cannot alter internal engine state):

- `alert_id`, `device_id`, `source_type` (`"simulated"` | `"esp32"`)
- `severity`, `severity_rank`, `pollution_category`
- `triggering_pollutant_values` (stored internally as immutable `tuple` of pairs; serialized as `{"pm2_5": ..., "pm10": ...}`), `unit` (`"µg/m³"`)
- `triggered_at`, `last_observed_at`, `acknowledged_at`, `resolved_at` (all timezone-aware UTC ISO 8601 ending in `Z`)
- `message`, `status` (`"active"` | `"acknowledged"` | `"resolved"`), `rule_id`
- `notification_status` (always `"not_sent"`), `suppression_count`

---

## 6. Public Interface (`PollutionAlertEngine`)

Dependency-injected constructor:

```python
PollutionAlertEngine(
    config: AlertConfig | None = None,
    clock: Callable[[], datetime] | None = None,
    id_factory: Callable[[], str] | None = None,
)
```

Public methods:
- `process_classification(device_id, source_type, classification, observed_at=None) -> AlertEvaluationResult`
- `acknowledge_alert(alert_id, acknowledged_at=None) -> AcknowledgementResult`
- `get_active_alerts(device_id=None) -> list[AlertRecord]`
- `get_resolved_alerts(device_id=None) -> list[AlertRecord]`
- `get_suppression_stats() -> dict[tuple[str, str], int]`

---

## 7. Lifecycle, Cooldown, Escalation & Recovery

- **First Breach:** Creates a unique alert (`status="active"`, `notification_status="not_sent"`, records `triggered_at`).
- **Repeated Same Severity:** Does not create a duplicate alert; updates `triggering_pollutant_values` and `last_observed_at`, increments `suppression_count` and `_suppression_stats[(device_id, rule_id)]`, and reports `cooldown_active` based on `default_cooldown_seconds`.
- **Escalation:** Immediately updates the existing open alert when `severity_rank` increases (bypassing cooldown when `allow_escalation_bypass_cooldown=True`), preserves original `triggered_at`, updates `rule_id`/`category`/`severity`/`message`, and clears `acknowledged_at` so the escalated condition is surfaced again.
- **De-escalation (above Good):** Keeps the alert open (does not resolve), updates category/severity/measurements, and preserves `triggered_at`.
- **Acknowledgement:** Transitions only an active alert to `acknowledged` with UTC `acknowledged_at`. Repeated calls return `already_acknowledged` preserving the original timestamp. Unknown IDs return `not_found`; resolved IDs return `already_resolved`.
- **Good Recovery:** Resolves any open alert for that device, sets `resolved_at`, appends to bounded `_resolved_alerts`, and removes it from `_active_alerts`. Retriggering after resolution respects `retrigger_after_resolve_seconds`.

---

## 8. Missing & Invalid Data Handling

Returns `skipped_insufficient_data` or `skipped_invalid_input` without creating alerts and **without** resolving existing open alerts for:
- Missing (`None`) classification
- `status="insufficient_data"` or `status="invalid_input"`
- Unsupported `classification_type`
- Unknown category or inconsistent `severity_rank`
- Naive or non-UTC timestamps (`evaluated_at`, `observed_at`, `acknowledged_at`)
- Invalid `device_id` or `source_type`

---

## 9. Bounded History, Eviction & Thread-Safety

- **Active Alerts:** One open alert per `device_id` in `_active_alerts`.
- **Resolved History:** FIFO `collections.deque(maxlen=config.max_history_entries)`. When full, the oldest resolved alert is evicted from both the deque and `_resolved_by_id` index.
- **Thread-Safety:** All state mutations and snapshots execute under a single `threading.RLock`, preventing duplicate alert creation during overlapping calls within one Python process.

---

## 10. Usage Example

```python
from backend.app.services.alert_engine import PollutionAlertEngine
from backend.app.services.pollution_classifier import classify_pollution

engine = PollutionAlertEngine()
cls = classify_pollution(pm2_5=145.0, pm10=180.0)
result = engine.process_classification("sim-esp32-01", "simulated", cls)
print(result.action, result.alert.severity if result.alert else None)
```

---

## 11. Unit Test Results

- **Test File:** `tests/unit/test_alert_engine.py` (`17` test functions covering all 28 required scenarios with deterministic `FakeClock`, zero sleeps, zero network calls, and `ThreadPoolExecutor` concurrency test).
- **Command:** `.\.venv\Scripts\python.exe -m pytest tests/unit/test_alert_engine.py -v` → **`17 passed in 0.15s`**.
- **Full Suite:** `.\.venv\Scripts\python.exe -m pytest tests -v` → **`149 passed, 15 warnings in 2.72s`** (`0 failed`, `0 skipped`, 15 upstream `StarletteDeprecationWarning` notices).

---

## 12. Limitations

- **In-Memory Only:** Restarting the Python process clears all active alerts, resolved history, cooldown timestamps, and suppression counters.
- **Single-Process Only:** `threading.RLock` protects threads within one process, not multiple worker processes.
- **Integrated into FastAPI (Task 3):** Exposed via `POST /api/v1/readings`, `GET /api/v1/alerts`, `GET /api/v1/alerts/history`, and `POST /api/v1/alerts/{alert_id}/acknowledge` (see [ALERT_API_INTEGRATION.md](ALERT_API_INTEGRATION.md)). Not yet backed by SQLite, external notifications, or Streamlit UI.
- **No External Notifications:** Email, SMS, push, webhook, LED, and buzzer alerts are not implemented (`notification_status="not_sent"`).
- **No Persistence / No UI:** SQLite storage and Streamlit dashboard widgets are deferred to later phases.
