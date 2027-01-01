# Backend API and Sensor Integration

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 4 – Task 4 (Sensor Acquisition to FastAPI Backend Integration)
- **Status:** IMPLEMENTED – TESTED (In-Memory Validation Only; **SQLite Persistence NOT Implemented Yet**)
- **Last Updated:** 2027-01-01

---

## 1. Architecture Overview

```text
Virtual Sensors -> TelemetryAssembler -> Validation -> ScheduledApiRunner -> HttpTelemetryTransport (HTTPX)
                                                                                      │
                                                                                      ▼ HTTP POST (JSON)
                                                                            FastAPI (/api/v1/readings)
                                                                                      │
                                                                                      ▼
                                                                   Shared simulator.validation.validate_record
                                                                                      │
                                                                                      ▼
                                                                202 Accepted (persisted: false — in-memory only)
```

> **Persistence Notice:** **SQLite database persistence is NOT implemented in Phase 4 – Task 4.** Accepted readings are validated and acknowledged strictly for the in-memory processing path and are **not** durably stored.

---

## 2. Backend Module Layout

```text
backend/app/
├── main.py                  # create_app() factory and uvicorn entry point
├── core/config.py           # Environment-backed Settings dataclass
├── schemas/telemetry.py     # Pydantic response models
├── services/ingestion.py    # Shared validator orchestration (reuses simulator.validation)
└── api/routes.py            # GET /api/v1/health & POST /api/v1/readings
```

---

## 3. Implemented API Endpoints

### `GET /api/v1/health`
- Returns `200 OK`:
  ```json
  {
    "status": "ok",
    "service": "IoT Air Quality & Pollution Monitoring API",
    "version": "0.1.0",
    "persistence_implemented": false,
    "database_status": "not_implemented",
    "timestamp": "2027-01-01T08:00:00Z"
  }
  ```

### `POST /api/v1/readings`
- Accepts the exact flat 10-field JSON telemetry contract (`source_type`: `"simulated"` or `"esp32"`).
- **Status Codes:**
  - `202 Accepted` — Valid record accepted (`persisted: false`, `storage_status: "not_persisted_in_memory_only"`, UTC `received_at`, validated `data`).
  - `400 Bad Request` — Empty body, malformed JSON, non-object JSON, or raw `NaN`/`Infinity` constants.
  - `422 Unprocessable Content` — Failed telemetry validation with structured `errors` array (`field`, `code`, `category`, `message`).

---

## 4. HTTPX Transport & Scheduler Integration

- **[../simulator/transport.py](../../../simulator/transport.py):** `TransportConfig`, `DeliveryResult`, `HttpTelemetryTransport`.
  - Uses bounded retries (`max_retries` default `2`, cap `5`) **only** for transient `5xx`, timeouts, and connection/transport errors.
  - **Never retries `4xx`** client/validation errors.
  - Flags non-JSON / non-object `2xx` bodies as `invalid_response`.
  - *Duplicate-delivery note:* Retrying after a dropped/timed-out response can deliver a duplicate record; deduplication belongs to Phase 8 (SQLite schema design).
- **[../simulator/runner.py](../../../simulator/runner.py):** `ScheduledApiRunner` & `DeliveryStats`.
  - Connects `SamplingScheduler` → `HttpTelemetryTransport` synchronously (zero overlapping HTTP requests).
  - Separates local emission (`scheduler.stats.records_emitted`) from HTTP delivery (`delivery_stats.delivered`, `failed_http_4xx`, `failed_http_5xx`, `failed_network`, `failed_invalid_response`).
  - Closes the HTTPX client cleanly on shutdown.

---

## 5. Configuration Keys (`.env.example`)

- Backend: `APP_NAME`, `APP_VERSION`, `API_HOST`, `API_PORT`
- Simulator: `SIMULATOR_DEVICE_ID`, `SIMULATOR_SCENARIO`, `SIMULATOR_INTERVAL_SECONDS`, `SIMULATOR_API_URL`, `SIMULATOR_HTTP_TIMEOUT_SECONDS`, `SIMULATOR_MAX_RETRIES`

---

## 6. Execution Instructions

```powershell
# Terminal 1: Start FastAPI backend locally
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Terminal 2: Stream scheduled simulated readings to FastAPI
# Accepts either a base URL (http://127.0.0.1:8000) or the full ingestion URL
# (http://127.0.0.1:8000/api/v1/readings); normalize_ingestion_url() appends
# /api/v1/readings once when omitted and never duplicates the path.
.\.venv\Scripts\python.exe -m simulator.cli --scenario smoke_event --interval 2 --count 5 --api-url http://127.0.0.1:8000
```

---

## 7. Automated Testing & Actual Results

Test suite: [../tests/integration/test_api_and_transport.py](../../../tests/integration/test_api_and_transport.py)

```powershell
.\.venv\Scripts\python.exe -m pytest tests -v
```

- **Actual Result:** **`51 passed, 3 warnings in 1.00s`** (15 new API/transport/E2E integration tests + 36 preserved unit tests).
- Verified in-process without a live network server via FastAPI `TestClient` and `httpx.MockTransport`. *(3 Starlette deprecation warnings stem from upstream `starlette.testclient` with `httpx`.)*

---

## 8. Limitations

- **No SQLite persistence** — accepted records are not stored yet.
- No authentication/TLS, Streamlit UI, AQI/alert engine, or ESP32 firmware implemented yet.
