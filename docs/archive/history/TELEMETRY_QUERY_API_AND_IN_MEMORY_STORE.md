# Telemetry Query API and In-Memory Store

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 7 – Task 2 (Latest & Recent Telemetry API with Bounded In-Memory Store)
- **Status:** IMPLEMENTED – TESTED (`10` new tests; `177` total tests passing; **in-memory only**)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

Provides bounded, thread-safe, **in-memory** telemetry snapshot storage and read-only query endpoints (`GET /api/v1/readings/latest` and `GET /api/v1/readings/recent`) so the upcoming Streamlit dashboard can display live measurements and session-scoped Plotly charts without introducing SQLite persistence ahead of Phase 8.

- **Not Implemented Here:** SQLite persistence, Streamlit dashboard UI, external notifications, or physical ESP32 integration.

---

## 2. In-Memory Storage Architecture (`backend/app/services/telemetry_store.py`)

- **`InMemoryTelemetryStore`:** Uses `collections.deque(maxlen=max_records)` guarded by `threading.RLock`.
- **Capacity Configuration:** `Settings.telemetry_max_records` loaded from `TELEMETRY_MAX_RECORDS` (default `1000`, validated positive integer; booleans/zero/negatives rejected).
- **Eviction Policy:** FIFO — when `max_records` is exceeded, the oldest accepted record is evicted automatically.
- **Defensive Isolation:** Deep-copies payloads on both insertion (`add`) and retrieval (`get_latest`, `get_recent`) and wraps records in frozen `StoredTelemetryRecord` dataclasses so callers can never mutate internal state.

---

## 3. Application Lifecycle and Ownership

In `backend/app/main.py`:

```python
def create_app(
    alert_config: AlertConfig | None = None,
    alert_clock: Callable[[], datetime] | None = None,
    telemetry_max_records: int | None = None,
) -> FastAPI:
```

- FastAPI `lifespan` initializes one `InMemoryTelemetryStore` per app on `application.state.telemetry_store`.
- No module-level global store exists; separate `create_app()` instances maintain completely isolated records.
- `_get_telemetry_store(request)` raises a visible `RuntimeError` (HTTP `500`) if the lifespan context was not started.

---

## 4. Record Schema (`TelemetryRecordSnapshot`)

Every stored snapshot preserves:
- `data`: Original validated 10-field flat telemetry record (`device_id`, `source_type`, `timestamp`, `pm1_0`, `pm2_5`, `pm10`, `mq135_signal`, `mq2_signal`, `temperature`, `humidity`; missing fields kept as `null`/`None`).
- `received_at`: Backend UTC ISO 8601 ingestion receipt timestamp (`Z`).
- `pollution_classification`: Actual Phase 5 classification result.
- `official_aqi_readiness`: Actual Phase 5 readiness result (`official_aqi_available: false` for instantaneous API readings).

---

## 5. Ingestion-to-Storage Sequence

In `POST /api/v1/readings`:
1. Parse JSON (rejecting non-finite constants with `400`).
2. Validate telemetry contract (rejecting invalid records with `422`).
3. Run Phase 5 `classify_pollution` & `evaluate_aqi_readiness`.
4. Run Phase 6 `evaluate_ingested_alerts`.
5. Build `IngestionAcceptedResponse` (`202 Accepted`, `persisted: false`).
6. Store the accepted snapshot via `telemetry_store.add(...)`.
7. Return `202 Accepted`.

Invalid JSON, failed validation, or ingestion errors **never** enter the store.

---

## 6. Query Endpoints

### `GET /api/v1/readings/latest`
- Optional query param: `?device_id=...`
- Always returns `200 OK` (`storage_mode: "in_memory_only"`).
- When found: `{ "found": true, "storage_mode": "in_memory_only", "data": { ... } }`.
- When empty or unknown device: `{ "found": false, "storage_mode": "in_memory_only", "data": null }`.

### `GET /api/v1/readings/recent`
- Query params:
  - `limit`: integer `1 <= limit <= 100` (default `50`; invalid values return `422`).
  - Optional `device_id`.
- Returns `200 OK` with the newest `limit` matching snapshots ordered **`oldest_to_newest`**:
```json
{
  "items": [],
  "count": 0,
  "limit": 50,
  "storage_mode": "in_memory_only",
  "ordering": "oldest_to_newest"
}
```

---

## 7. Timestamp Semantics & Ordering

- `timestamp` preserves the original sensor/simulator UTC timestamp.
- `received_at` records the backend acceptance timestamp.
- Ordering follows deterministic acceptance order (`oldest_to_newest` within the returned slice).

---

## 8. Test Results

- `tests/unit/test_telemetry_store.py`: **`5 passed in 0.07s`** (`0` warnings)
- `tests/integration/test_telemetry_query_api.py`: **`5 passed, 1 warning in 0.78s`**
- Full suite `.\.venv\Scripts\python.exe -m pytest tests -v`: **`177 passed, 15 warnings in 3.25s`** (`0 failed`, `0 skipped`; all `15` warnings are existing upstream `StarletteDeprecationWarning` notices).

---

## 9. Limitations & Phase 8 Distinction

- **In-Memory Only:** All stored records are lost on backend process restart. **Not** persistent storage (`persisted: false` remains unchanged on ingestion).
- **Single-Process Only:** `threading.RLock` synchronizes threads within one process, not across multiple workers.
- **Phase 8 SQLite:** Durable multi-day historical queries and restart survival belong to Phase 8.
