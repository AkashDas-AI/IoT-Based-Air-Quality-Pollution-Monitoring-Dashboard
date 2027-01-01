# Pollution Alert Rules, Severity, and Lifecycle

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 6 – Task 1 (Alert Rules, Severity & Lifecycle Design)
- **Status:** READY FOR REVIEW (Design Documentation Only — No Alert Code Implemented)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the technical requirements, severity taxonomy, triggering rules, payload schema, lifecycle state machine, deduplication and cooldown strategy, missing/invalid data handling, in-memory history design, and future backend integration architecture for the **pollution alert system**.

- **In Scope:** Design specification only for Phase 6 – Alert Generation, integrating conceptually with the existing Phase 5 project-defined pollution classification engine.
- **Out of Scope (Not Implemented):** Alert-generation code, threshold changes, telemetry contract changes, SQLite persistence, external email/SMS/push/webhook notifications, Streamlit dashboard alert widgets, official CPCB AQI alerts, device-health alerts, and ESP32/hardware changes.

> **Important Regulatory Distinction:** All alert severities and rules defined in this document are **project-defined educational alert rules** driven by the project-defined `PM2.5`/`PM10` particulate classifier. They are **NOT** official CPCB National AQI emergency classifications, regulatory warnings, or health advisories.

---

## 2. Existing Classification Integration

The alert engine consumes the existing `ClassificationResult` produced by `backend/app/services/pollution_classifier.py` (using immutable bands in `backend/app/core/thresholds.py`) along with validated telemetry metadata (`device_id`, `source_type`, `timestamp`) from `backend/app/services/ingestion.py`.

Existing Phase 5 inputs relied upon (unchanged):

- `pollution_classification.status` (`"classified"` | `"insufficient_data"` | `"invalid_input"`)
- `pollution_classification.classification_type` (`"project_defined_educational"`)
- `pollution_classification.official_aqi_status` (`"unavailable"`)
- `pollution_classification.category` (`"Good"` | `"Moderate"` | `"Poor"` | `"Very Poor"` | `"Hazardous"` | `None`)
- `pollution_classification.severity_rank` (`1`–`5` | `None`)
- `pollution_classification.pm2_5`, `pollution_classification.pm10` (`float | None`, unit `µg/m³`)
- `pollution_classification.basis` (`"worst_of_pm2_5_and_pm10"` | `"pm2_5_only"` | `"pm10_only"` | `"no_valid_pm_data"` | `"invalid_input"`)
- `pollution_classification.evaluated_at` (UTC ISO 8601 string)

**Explicit Separation:** `backend/app/services/aqi_readiness.py` (`official_aqi_readiness`) is **never** used to trigger pollution alerts. Generic broad-response signals (`mq135_signal`, `mq2_signal`) are **never** used to trigger calibrated gas or official AQI alerts.

---

## 3. Alert Severity Mapping

Alert severity is kept explicitly distinct from the Phase 5 pollution category name.

| Pollution Category (Phase 5) | Severity Identifier | Display Label | Priority / Rank | Rule ID | Triggering Classification | User-Facing Description | Recommended Informational Action |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| `Good` | `normal` | Normal / No Alert | `0` | `none` | `status="classified"`, `category="Good"` | Particulate readings are within the project-defined baseline band. | No action required; resolve any active pollution alert for this device. |
| `Moderate` | `low` | Low | `1` | `POLL_PM_LOW` | `status="classified"`, `category="Moderate"` | Elevated particulate readings in the project-defined Moderate band. | Monitor trends; note elevated particulate conditions in the dashboard/log. |
| `Poor` | `medium` | Medium | `2` | `POLL_PM_MEDIUM` | `status="classified"`, `category="Poor"` | Sustained elevated particulates in the project-defined Poor band. | Review source and trend; consider reducing exposure in affected space. |
| `Very Poor` | `high` | High | `3` | `POLL_PM_HIGH` | `status="classified"`, `category="Very Poor"` | High particulate concentration in the project-defined Very Poor band. | Treat as a high-priority educational warning; investigate source promptly. |
| `Hazardous` | `critical` | Critical | `4` | `POLL_PM_CRITICAL` | `status="classified"`, `category="Hazardous"` | Extreme particulate concentration in the project-defined Hazardous band. | Treat as a critical project-defined warning; inspect environment and ventilation. |

> **Disambiguation:** These severity identifiers (`low`, `medium`, `high`, `critical`) and descriptions are educational, project-defined labels only and do not represent official CPCB or government emergency classifications.

---

## 4. Alert Triggering Rules

### 4.1 Conditions That Trigger or Evaluate Pollution Alerts

An alert evaluation runs **only** when the classification payload satisfies all of:

1. `classification` is present and matches the expected structure.
2. `classification.classification_type == "project_defined_educational"`.
3. `classification.status == "classified"`.
4. `classification.category` is one of `{"Good", "Moderate", "Poor", "Very Poor", "Hazardous"}`.
5. `device_id` is a non-empty string and `source_type` is `"simulated"` or `"esp32"`.

Outcome by category:

- **`Good`**: No alert created; if an active/acknowledged pollution alert exists for the device, transition it to `resolved`.
- **`Moderate`**: Evaluate `low` severity alert (`POLL_PM_LOW`).
- **`Poor`**: Evaluate `medium` severity alert (`POLL_PM_MEDIUM`).
- **`Very Poor`**: Evaluate `high` severity alert (`POLL_PM_HIGH`).
- **`Hazardous`**: Evaluate `critical` severity alert (`POLL_PM_CRITICAL`).

### 4.2 Conditions That MUST NOT Trigger an Alert

- `classification.status == "insufficient_data"` (e.g., both `pm2_5` and `pm10` are `None`).
- `classification.status == "invalid_input"`.
- `classification.category` is `None` or unrecognized.
- `classification` is missing, `None`, or malformed.
- `official_aqi_readiness` status changes (readiness evaluator never triggers pollution alerts).
- Raw `mq135_signal` or `mq2_signal` readings alone (not mapped to calibrated gas/AQI alerts).

---

## 5. Alert Payload Design

Every generated alert record uses the following flat, JSON-serializable structure with timezone-aware **UTC ISO 8601** timestamps (`YYYY-MM-DDTHH:MM:SSZ`):

```json
{
  "alert_id": "a9f8c2d1-4b6e-4c7a-9e3f-1234567890ab",
  "device_id": "sim-esp32-01",
  "source_type": "simulated",
  "severity": "high",
  "severity_rank": 3,
  "pollution_category": "Very Poor",
  "triggering_pollutant_values": {
    "pm2_5": 145.2,
    "pm10": 198.4
  },
  "unit": "µg/m³",
  "triggered_at": "2027-01-01T08:30:00Z",
  "message": "Project-defined High alert: particulate classification is 'Very Poor' (PM2.5=145.2 µg/m³, PM10=198.4 µg/m³).",
  "status": "active",
  "acknowledged_at": null,
  "resolved_at": null,
  "rule_id": "POLL_PM_HIGH",
  "notification_status": "not_sent"
}
```

### Field Specification

| Field | Type | Nullable | Description |
| --- | --- | --- | --- |
| `alert_id` | `str` (UUID) | No | Unique identifier assigned when a new alert record is created. |
| `device_id` | `str` | No | Device identifier isolating alert state per source node. |
| `source_type` | `str` | No | `"simulated"` or `"esp32"`. |
| `severity` | `str` | No | `"low"` \| `"medium"` \| `"high"` \| `"critical"`. |
| `severity_rank` | `int` | No | Numeric priority (`1`–`4`, matching the severity table). |
| `pollution_category` | `str` | No | Project-defined Phase 5 category (`"Moderate"` \| `"Poor"` \| `"Very Poor"` \| `"Hazardous"`). |
| `triggering_pollutant_values` | `dict[str, float \| None]` | No | Observed `pm2_5` and `pm10` values at trigger/update time (missing kept as `null`). |
| `unit` | `str` | No | `"µg/m³"`. |
| `triggered_at` | `str` | No | UTC ISO 8601 timestamp when the alert was initially triggered. |
| `message` | `str` | No | Human-readable educational alert summary. |
| `status` | `str` | No | Lifecycle state (`"triggered"` \| `"active"` \| `"acknowledged"` \| `"resolved"`). |
| `acknowledged_at` | `str \| None` | Yes | UTC ISO 8601 timestamp set only on explicit acknowledgement. |
| `resolved_at` | `str \| None` | Yes | UTC ISO 8601 timestamp set only on resolution. |
| `rule_id` | `str` | No | Stable rule identifier (`POLL_PM_LOW` … `POLL_PM_CRITICAL`). |
| `notification_status` | `str` | No | Always `"not_sent"` in Phase 6 baseline (explicitly separates alert creation from external delivery). |

> **Honest Notification Boundary:** Generating an alert record does **not** mean any email, SMS, push notification, or webhook was dispatched. `notification_status` explicitly remains `"not_sent"` unless an external delivery mechanism is implemented and confirmed in a future phase.

---

## 6. Lifecycle States and Transitions

```mermaid
stateDiagram-v2
    [*] --> triggered: Non-Good classified reading (no active alert)
    triggered --> active: Recorded in active in-memory store
    active --> active: Same severity (suppressed/updated) or Escalation/De-escalation update
    active --> acknowledged: Explicit user/API acknowledgement
    acknowledged --> active: Severity escalates above acknowledged level
    acknowledged --> resolved: Classified Good reading
    active --> resolved: Classified Good reading
    resolved --> [*]: Retained in resolved history (new alert allowed on future breach)
```

### Valid State Transitions

| Current State | Event / Input | Next State | Action Taken |
| --- | --- | --- | --- |
| *(none)* or `resolved` | Classified `Moderate`/`Poor`/`Very Poor`/`Hazardous` | `triggered` → `active` | Create new alert with new `alert_id`, `triggered_at`, and `status="active"` after recording the trigger event. |
| `active` | Repeated same severity | `active` | Suppress new alert creation; increment internal duplicate/suppression counter; optionally refresh last observed timestamp/values. |
| `active` | Higher severity (escalation) | `active` | Bypass cooldown; update/escalate active alert (or replace with higher-severity alert record per policy) and emit escalation event. |
| `active` | Lower non-Good severity (de-escalation) | `active` | Do **not** resolve; update observed category/severity only when sustained or after configured policy without resetting historical peak record. |
| `active` | Explicit acknowledgement | `acknowledged` | Set `acknowledged_at` UTC timestamp; keep alert open until recovery. |
| `acknowledged` | Higher severity (escalation) | `active` | Escalation clears prior acknowledgement (`acknowledged_at = null`) so the worse condition is surfaced again. |
| `acknowledged` | Repeated same or lower non-Good severity | `acknowledged` | Suppress duplicate creation; keep alert acknowledged. |
| `active` or `acknowledged` | Classified `Good` reading | `resolved` | Set `resolved_at` UTC timestamp and move alert from active map to resolved history. |
| `active` or `acknowledged` | Missing PM (`insufficient_data`) or `invalid_input` | *(unchanged)* | **Do NOT resolve** and **do NOT create** a new alert. Preserve existing state. |

> **Critical Safety Rule:** An active pollution alert must **never** be automatically resolved simply because a measurement is missing, invalid, or delayed.

---

## 7. Duplicate Prevention Strategy

Deduplication operates on a per-device basis using a composite logical key (alert fingerprint):

```text
fingerprint = (device_id, "pollution_pm", rule_id)
```

Because each device tracks **at most one open (active/acknowledged) pollution alert** at a time:

1. **Create a new alert** when no open alert exists for `device_id` and a valid non-`Good` classification arrives (outside post-resolution cooldown, or when escalating).
2. **Update the existing alert** when severity escalates (bypasses cooldown) or when recording a non-Good de-escalation transition.
3. **Suppress repeated alerts** when an open alert already exists for `device_id` with the same `rule_id`/`severity`, recording the suppressed count in memory rather than creating duplicate alert IDs.
4. **Allow a new alert after resolution** once the prior alert reached `resolved` via a valid `Good` reading (subject to optional post-resolution cooldown if configured).

### In-Process vs. Durable Deduplication

| Aspect | Phase 6 Baseline (In-Memory) | Future Database Phase (SQLite) |
| --- | --- | --- |
| **Scope** | Single running backend process | Survives process restarts and redeployments |
| **Failure Mode** | Process restart clears active map, cooldown timers, and suppression counters | Persisted tables restore open alerts and cooldown state |
| **Use Case** | Simulation-first development, API/unit testing | Production-grade local persistence |

---

## 8. Cooldown and Escalation Rules

All timing parameters must be defined centrally in configuration (`backend/app/core/alert_config.py`) — never scattered as magic numbers:

| Parameter | Proposed Default | Purpose |
| --- | --- | --- |
| `default_cooldown_seconds` | `300` (5 min) | Minimum interval before repeating a notification/trigger event for the same `(device_id, rule_id)`. |
| `retrigger_after_resolve_seconds` | `0` (configurable) | Optional quiet window after resolution before a fresh breach creates a new alert. |
| `allow_escalation_bypass_cooldown` | `True` | Ensures any strictly higher `severity_rank` immediately bypasses cooldown. |
| `max_history_entries` | `1000` (bounded) | Prevents unbounded in-memory growth during long simulation runs. |

Rules:

- **Same-severity repeat during active alert:** Suppressed; increments suppression counter.
- **Escalation (e.g., `low` → `high` or `medium` → `critical`):** Immediately bypasses cooldown, updates active severity, and clears prior `acknowledged` state if acknowledged.
- **De-escalation (e.g., `critical` → `medium`):** Keeps the alert open (does not resolve); does not spam a new alert.
- **Recovery (`any` → `Good`):** Immediately resolves the open alert and records `resolved_at`.

---

## 9. Missing and Invalid Data Handling

| Condition | Behaviour | Rationale |
| --- | --- | --- |
| Both `pm2_5` and `pm10` missing (`insufficient_data`) | No new alert; existing open alert unchanged. | Cannot infer air quality without particulate measurements. |
| Only one PM measurement available (`pm2_5_only` / `pm10_only`) | Evaluate normally using Phase 5 classification result. | Valid partial classification already follows approved Phase 5 rule. |
| Invalid telemetry (`400`/`422` at API layer) | Alert engine is **not invoked**. | Prevents invalid inputs from fabricating or clearing alerts. |
| Invalid or malformed classification object | Alert engine returns no-op (`status="skipped_invalid_input"`); existing alert unchanged. | Fails safe without mutating state. |
| Device disconnection / missing telemetry | No pollution alert created; existing alert unchanged. | Silence is a connectivity issue, not evidence of clean or polluted air. |
| Stale readings | Future timestamp freshness check may flag staleness separately; never fabricates a pollution alert. | Keeps connectivity/freshness concerns separate from pollution thresholds. |

> **Future Device-Health Alerts:** Connectivity timeouts and sensor-fault alerts belong to a separate future rule family and must never be conflated with pollution alerts.

---

## 10. In-Memory History Strategy

Until the SQLite database phase is implemented, alert state is stored strictly **in memory** inside the FastAPI process:

- **`active_alerts`:** Dictionary keyed by `device_id` holding the currently open (`active` or `acknowledged`) alert record.
- **`resolved_alerts`:** Bounded FIFO collection (`maxlen = max_history_entries`) of alerts that transitioned to `resolved`.
- **`suppression_stats`:** In-memory counters tracking suppressed duplicate events per `(device_id, rule_id)`.
- **`notification_status`:** Explicitly `"not_sent"` for every alert record.

**Explicit Disclosure:** All in-memory alert state, active alerts, acknowledgements, resolved history, cooldown timestamps, and suppression counters are **lost when the backend process restarts**. Durable SQLite-backed alert history is deferred to the database phase.

---

## 11. Future Backend Integration Architecture

Planned modular layout aligned with existing `backend/app/` conventions:

```text
backend/app/
├── core/
│   └── alert_config.py      # Immutable alert severity table, rule IDs & cooldown settings
├── schemas/
│   └── alerts.py            # Pydantic response schemas for alert payloads & evaluation summary
└── services/
    └── alert_engine.py      # Stateful in-memory alert evaluator, lifecycle transitions & history
```

Intended processing pipeline (keeping official AQI readiness strictly separate):

```text
Validated Telemetry
    │
    ├──► Pollution Classifier (project_defined_educational) ──► Alert Engine ──► Alert Record / In-Memory History ──► API Response
    │
    └──► Official AQI Readiness Evaluator (never triggers pollution alerts)
```

---

## 12. Test Strategy (For Phase 6 – Task 2+)

Planned unit and integration test cases:

1. `Good` classification produces no alert.
2. `Moderate` classification creates a `low` severity alert (`POLL_PM_LOW`).
3. `Poor` classification creates a `medium` severity alert (`POLL_PM_MEDIUM`).
4. `Very Poor` classification creates a `high` severity alert (`POLL_PM_HIGH`).
5. `Hazardous` classification creates a `critical` severity alert (`POLL_PM_CRITICAL`).
6. `invalid_input` classification produces no alert and leaves active alerts unchanged.
7. Missing / `insufficient_data` / malformed classification produces no alert and does **not** resolve existing active alerts.
8. Repeated identical non-`Good` readings do not create duplicate alert IDs.
9. Cooldown suppresses repeated triggers for the same `(device_id, rule_id)`.
10. Severity escalation bypasses cooldown and re-surfaces an `acknowledged` alert as `active`.
11. Valid `Good` recovery resolves an active or acknowledged alert and sets `resolved_at`.
12. De-escalation between two non-`Good` categories keeps the alert open without resolving.
13. Distinct `device_id` values maintain completely isolated alert states.
14. Re-instantiating the in-memory alert store simulates backend restart and confirms in-memory history is cleared.
15. All generated timestamps (`triggered_at`, `acknowledged_at`, `resolved_at`) are valid timezone-aware UTC ISO 8601 strings (`Z`).
16. `notification_status` is always `"not_sent"` and `official_aqi_readiness` never triggers pollution alerts.

---

## 13. Limitations

- **No Alert Code Yet:** This document is a design specification only; zero alert-generation code exists in `backend/`.
- **In-Memory Only (When Implemented in Task 2):** No SQLite persistence; restart clears state and history.
- **No External Delivery:** No email, SMS, push, webhook, LED, or buzzer notifications.
- **No Official AQI Alerts:** Driven strictly by project-defined educational `PM2.5`/`PM10` classifications.
- **No Device-Health Alerts:** Offline/stale/fault monitoring is deferred.
- **No Dashboard UI:** Streamlit alert widgets and banners belong to the dashboard phase.

---

## 14. Implementation Plan for Phase 6 – Task 2

Upon explicit approval from **Akash Das**, Phase 6 – Task 2 will implement:

1. `backend/app/core/alert_config.py` — immutable severity mapping, rule IDs, and configurable cooldown settings.
2. `backend/app/services/alert_engine.py` — pure/stateful in-memory alert engine with lifecycle transitions, deduplication, escalation, recovery, and bounded history.
3. Unit tests covering every scenario in Section 12.
4. Implementation documentation update (without modifying Phase 5 thresholds, telemetry contract, SQLite, UI, or external notifications).
