# Phase 6 Test Execution Report

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 6 – Task 4 (Comprehensive Alert Integration Validation & Reliability Testing)
- **Test Status:** **167 passed, 0 failed, 0 skipped** (`15` upstream `StarletteDeprecationWarning` warnings)
- **Execution Date:** `2027-01-01`
- **Last Updated:** 2027-01-01

---

## 1. Environment & Execution Commands

- **Python / Pytest:** `.venv/` (`Python 3.11.0`, `pytest 9.2.0`, `win32`)
- **Automated Software Tests Only:** No physical sensors or ESP32 hardware were tested.

```powershell
.\.venv\Scripts\python.exe -m pytest tests/unit/test_alert_engine.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_alert_api_integration.py -v
.\.venv\Scripts\python.exe -m pytest tests/integration/test_phase_six_alert_validation.py -v
.\.venv\Scripts\python.exe -m pytest tests -v
```

| Suite | Result | Duration | Warnings |
| --- | --- | ---: | --- |
| `tests/unit/test_alert_engine.py` | **`17 passed`** | `0.08s` | `0` |
| `tests/integration/test_alert_api_integration.py` | **`10 passed`** | `0.97s` | `1` upstream |
| `tests/integration/test_phase_six_alert_validation.py` | **`8 passed`** | `0.74s` | `1` upstream |
| Complete suite (`tests`) | **`167 passed, 0 failed, 0 skipped`** | `2.90s` | `15` upstream |

All `15` warnings are existing upstream `StarletteDeprecationWarning` notices (`fastapi/testclient.py:1` × `1` and `httpx/_client.py:1144` × `14`). Zero project-originated warnings or failures.

---

## 2. Requirements-to-Tests Traceability Matrix

| Requirement | Test File & Function | Expected Behavior | Status |
| --- | --- | --- | --- |
| Severity mapping (all 5 categories) | `test_alert_engine.py::test_good_classification_creates_no_alert`, `test_non_good_categories_create_expected_severity` | `Good`→no alert, `Moderate`→`low`, `Poor`→`medium`, `Very Poor`→`high`, `Hazardous`→`critical` | PASS |
| Good classification & recovery resolution | `test_alert_engine.py::test_deescalation_keeps_alert_open_and_good_recovers`; `test_phase_six_alert_validation.py::test_workflow_c_recovery_moves_alert_to_history` | Resolves open alert, sets `resolved_at`, moves to history | PASS |
| First non-Good alert creation | `test_alert_engine.py::test_non_good_categories_create_expected_severity`; `test_phase_six_alert_validation.py::test_workflow_a_new_alert_via_api` | Creates unique `active` alert with `notification_status="not_sent"` | PASS |
| Repeated observation & duplicate suppression | `test_alert_engine.py::test_repeated_classification_suppression_updates_measurements_and_cooldown_boundary` | Same `alert_id`, `created=False`, `suppressed=True`, increments counts | PASS |
| Measurement & `last_observed_at` updates | `test_alert_engine.py::test_repeated_classification_suppression_updates_measurements_and_cooldown_boundary` | Updates `pm2_5`/`pm10` and `last_observed_at`, keeps `triggered_at` | PASS |
| Cooldown boundaries (299s vs. 300s) | `test_alert_engine.py::test_repeated_classification_suppression_updates_measurements_and_cooldown_boundary`; `test_phase_six_alert_validation.py::test_escalation_bypass_disabled_suppresses_when_target_rule_in_cooldown` | Deterministic cooldown active at `<300s`, cleared at `==300s` | PASS |
| Escalation & cooldown bypass | `test_alert_engine.py::test_escalation_bypasses_cooldown_and_clears_acknowledgement`; `test_phase_six_alert_validation.py::test_workflow_b_escalation_clears_ack_and_preserves_triggered_at` | Escalates immediately, preserves `triggered_at`, clears `acknowledged_at` | PASS |
| De-escalation behavior | `test_alert_engine.py::test_deescalation_keeps_alert_open_and_good_recovers`; `test_alert_api_integration.py::test_lifecycle_suppression_escalation_deescalation_ack_and_recovery` | Updates to lower non-Good severity, keeps alert open | PASS |
| Acknowledgement & repeated acknowledgement | `test_alert_engine.py::test_acknowledgement_lifecycle_and_edge_cases`; `test_phase_six_alert_validation.py::test_workflow_f_acknowledgement_error_statuses_and_state` | `200`, records UTC `acknowledged_at`; repeat returns `already_acknowledged` | PASS |
| Unknown & resolved alert acknowledgement | `test_phase_six_alert_validation.py::test_workflow_f_acknowledgement_error_statuses_and_state` | Unknown→`404`, blank→`400`, resolved→`409` | PASS |
| Missing & invalid classification | `test_alert_engine.py::test_invalid_missing_and_inconsistent_classifications_rejected`, `test_missing_data_does_not_resolve_existing_alert`; `test_phase_six_alert_validation.py::test_workflow_d_missing_and_invalid_readings_preserve_active_alert` | Never creates or resolves alerts on missing/invalid data | PASS |
| Unsupported `classification_type` & rank mismatch | `test_alert_engine.py::test_invalid_missing_and_inconsistent_classifications_rejected` | Rejects non-educational type, unknown category, mismatched rank | PASS |
| UTC timestamp validation | `test_alert_engine.py::test_utc_timestamp_validation` | Rejects naive/offset timestamps, normalizes UTC to `Z` | PASS |
| Device isolation & one open alert/device | `test_alert_engine.py::test_device_isolation_and_new_alert_after_resolution`; `test_phase_six_alert_validation.py::test_workflow_e_multiple_devices_strictly_isolated` | Independent state per `device_id` | PASS |
| History ordering & bounded FIFO eviction | `test_alert_engine.py::test_bounded_history_eviction_and_serialization_isolation`; `test_alert_api_integration.py::test_resolved_history_ordering_is_oldest_to_newest` | `oldest_to_newest`, evicts oldest at `max_history_entries` | PASS |
| Defensive serialization & immutability | `test_alert_engine.py::test_bounded_history_eviction_and_serialization_isolation` | Dict mutation & frozen dataclass cannot mutate engine state | PASS |
| Thread safety (observations & acks) | `test_alert_engine.py::test_thread_safety_overlapping_calls`; `test_phase_six_alert_validation.py::test_concurrent_acknowledgements_do_not_corrupt_state` | Exactly `1 created`/`39 suppressed`; `1 acknowledged`/`29 already_acknowledged` | PASS |
| Per-app engine ownership & lifespan | `test_alert_api_integration.py::test_app_lifecycle_and_isolated_engine_instances`, `test_missing_engine_on_app_state_fails_visibly` | Separate instances isolated; missing lifespan fails with HTTP `500` | PASS |
| Active/history endpoints & query filters | `test_alert_api_integration.py::test_lifecycle_suppression_escalation_deescalation_ack_and_recovery`; `test_phase_six_alert_validation.py::test_workflow_a_new_alert_via_api` | Returns open/resolved lists, supports `?device_id=`, `storage_mode="in_memory_only"` | PASS |
| Phase 4/5 compatibility & no numeric AQI | `test_alert_api_integration.py::test_mq_signals_and_invalid_telemetry_do_not_trigger_alerts`, `test_all_five_simulator_scenarios_full_integration`; `test_phase_six_alert_validation.py::test_workflow_a_new_alert_via_api` | `202 Accepted`, `persisted: false`, zero forbidden numeric AQI keys | PASS |

---

## 3. Earlier Failed Test Run Investigation (Task 3)

In Phase 6 – Task 3, the initial pytest run exited with code `1` (`155 passed, 4 failed, 7 warnings in 2.06s`). Inspection of the test changes in commit `9dd903f` confirms **both causes were test-setup issues, not backend defects**:

1. `tests/integration/test_alert_api_integration.py`: called nonexistent `TelemetryAssembler(cfg).build_record()` instead of `next_record().to_dict()`.
2. `tests/integration/test_api_and_transport.py`, `tests/integration/test_phase_five_end_to_end.py`, and `tests/integration/test_sensor_scenario_validation.py`: instantiated `TestClient(create_app())` without entering the `with` context manager, so FastAPI's `lifespan` never started and `app.state.alert_engine` was absent (causing the expected fail-loud HTTP `500` `RuntimeError`, reported as `emission_errors` by `ScheduledApiRunner`).

All original assertions in those tests were preserved unchanged; only the client lifecycle context was wrapped cleanly.

---

## 4. End-to-End Workflows & Cooldown Findings

- **Workflows A–F:** All six end-to-end API workflows (`A`: new alert, `B`: escalation clears ack & preserves `triggered_at`, `C`: recovery moves to history, `D`: missing/invalid readings preserve active alert, `E`: multi-device isolation, `F`: ack status codes `200`/`400`/`404`/`409`) passed.
- **Note on Initial Task 4 Draft:** A first draft of `test_workflow_e_multiple_devices_strictly_isolated` sent `pm1_0=10.0, pm2_5=8.0, pm10=15.0`, which violated the approved `pm1_0 <= pm2_5 <= pm10` rule and was rightly rejected (`422`) without resolving `dev-1`. Updated to valid `pm1_0=5.0` and added explicit `202`/`"resolved"` assertions.
- **Escalation Cooldown Semantics Verified:** Cooldown is tracked per `(device_id, rule_id)`. When `allow_escalation_bypass_cooldown=False` and the target rule triggered within `default_cooldown_seconds` (`HIGH → LOW → HIGH`), re-escalation is suppressed (`cooldown_active=True`) until exactly `300s` have elapsed.
- **Defects Found in Backend Source:** **None.** Zero source files in `backend/` were modified during Task 4.

---

## 5. Remaining Limitations

- **In-Memory Only:** Alert state, acknowledgements, cooldowns, and resolved history are cleared on process restart.
- **Single-Process Only:** `threading.RLock` does not coordinate across multiple worker processes.
- **Not Implemented:** SQLite persistence, external email/SMS/push/webhook notifications (`notification_status="not_sent"`), Streamlit dashboard alert widgets, official CPCB AQI alerts, and physical ESP32/sensor testing.
- **Task Boundary:** This report records Task 4 validation evidence only. The final Phase 6 audit is **Task 5** (not yet started).
