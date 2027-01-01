# API Reference

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 9 – Task 4 Implemented (CSV & TXT Report Download Endpoints Operational)
- **Last Updated:** 2027-01-01

---

## Overview

This document defines the planned **FastAPI HTTP REST** API surface connecting physical ESP32 devices, the Python virtual sensor simulator, and the Streamlit + Plotly monitoring dashboard to the backend service. All routes, methods, authentication schemes, and schemas are preliminary baselines and will be updated with exact contracts as endpoints are implemented.

---

## Planned Endpoint Inventory

| Category | Method | Route (Planned) | Purpose | Status |
| --- | --- | --- | --- | --- |
| **Health (v1)** | `GET` | `/api/v1/health` | Service & SQLite availability (`persistence_implemented: true`, `database_status: "sqlite_operational"`) | **Implemented & Tested** |
| **Ingestion (v1)** | `POST` | `/api/v1/readings` | Validate flat telemetry JSON; atomically persist telemetry + alert transition + `alert_events` in SQLite (`202`, `persisted: true`, `storage_status: "persisted_sqlite"`) | **Implemented & Tested** |
| **Telemetry Latest (v1)** | `GET` | `/api/v1/readings/latest` | Return latest persisted SQLite telemetry snapshot (`200`, `storage_mode: "sqlite"`, `found: true/false`, optional `?device_id=`) | **Implemented & Tested** |
| **Telemetry Recent (v1)** | `GET` | `/api/v1/readings/recent` | Return newest `limit` (`1..100`, default `50`) SQLite snapshots ordered `oldest_to_newest` (optional `?device_id=`) | **Implemented & Tested** |
| **Telemetry History (v1)** | `GET` | `/api/v1/readings/history` | Query SQLite telemetry with optional `?device_id=`, inclusive UTC `?start_time=` / `?end_time=` (`Z` or `+00:00`), `?limit=` (`1..500`, default `100`), `?offset=` (`>= 0`, default `0`), ordered `oldest_to_newest` (`time_field: "received_at"`, `has_more`, `total`, `422` on invalid query, `500` on DB error) | **Implemented & Tested** |
| **Alerts (v1)** | `GET` | `/api/v1/alerts` | List open (`active` & `acknowledged`) SQLite pollution alerts (`storage_mode: "sqlite"`, optional `?device_id=`) | **Implemented & Tested** |
| **Alerts (v1)** | `GET` | `/api/v1/alerts/history` | List resolved SQLite alerts (`storage_mode: "sqlite"`, `oldest_to_newest`, optional `?device_id=`) | **Implemented & Tested** |
| **Alerts (v1)** | `POST` | `/api/v1/alerts/{alert_id}/acknowledge` | Acknowledge active alert (`200`/`400`/`404`/`409`) | **Implemented & Tested** |
| **Report CSV (v1)** | `GET` | `/api/v1/reports/telemetry.csv` | Stream persisted SQLite telemetry as UTF-8 17-column CSV (`text/csv; charset=utf-8`, attachment, optional `?device_id=`, inclusive UTC `?start_time=`/`?end_time=`, `422`/`413`/`500`) | **Implemented & Tested** |
| **Report TXT (v1)** | `GET` | `/api/v1/reports/summary.txt` | Return UTF-8 plain-text telemetry & alert summary (`text/plain; charset=utf-8`, attachment, optional `?device_id=`, inclusive UTC `?start_time=`/`?end_time=`, `422`/`413`/`500`) | **Implemented & Tested** |
| **Health** | `GET` | `/api/health` | Legacy planned alias | Planned |
| **Ingestion** | `POST` | `/api/telemetry` | Ingest telemetry payload from ESP32 or virtual simulator | Planned |
| **Telemetry** | `GET` | `/api/telemetry/latest` | Fetch latest readings across devices or by `device_id` | Planned |
| **Telemetry** | `GET` | `/api/telemetry/history` | Query time-range readings with optional aggregation interval | Planned |
| **AQI** | `GET` | `/api/aqi/current` | Return latest AQI score, category, and dominant pollutant | Planned |
| **AQI** | `GET` | `/api/aqi/trends` | Return historical AQI trend series | Planned |
| **Devices** | `GET` | `/api/devices` | List registered ESP32 and virtual devices with status | Planned |
| **Devices** | `POST` | `/api/devices` | Register a new physical or virtual sensor node | Planned |
| **Alerts** | `GET` | `/api/alerts` | List active, acknowledged, and resolved alerts | Planned |
| **Alerts** | `PATCH` | `/api/alerts/{alert_id}` | Acknowledge or resolve an alert | Planned |
| **Calibration** | `GET` | `/api/calibration/{sensor_id}` | Retrieve calibration history and active offsets | Planned |
| **Calibration** | `POST` | `/api/calibration/{sensor_id}` | Record a new calibration entry | Planned |
| **Simulator** | `GET` | `/api/simulator/status` | View current virtual simulator state and active profile | Planned |
| **Simulator** | `POST` | `/api/simulator/control` | Start, stop, or switch virtual simulation profile | Planned |
| **Reports** | `GET` | `/api/reports/export` | Export filtered telemetry/AQI summary from stored SQLite readings (**CSV**, plain-text **TXT**; PDF optional) | Planned |

> **Optional Future Enhancements (Not in Initial Baseline):** WebSocket live push (e.g., `/ws/live`) and MQTT ingestion may be considered after the HTTP REST + Streamlit auto-refresh baseline is implemented and tested.

---

## Historical Timestamp Semantics (`GET /api/v1/readings/history`)

The telemetry schema stores two distinct UTC timestamps:

- **`timestamp` (`sensor_timestamp`):** Sensor measurement time sent by the simulator or future ESP32, preserved verbatim (`Z` or `+00:00`, optional fractional seconds).
- **`received_at`:** Server ingestion time, always normalized to whole-second UTC (`YYYY-MM-DDTHH:MM:SSZ`).

`GET /api/v1/readings/history` intentionally filters and orders by **`received_at`** (explicitly surfaced as `"time_field": "received_at"` in the response):

- Matches existing SQLite indexes (`idx_telemetry_received_id`, `idx_telemetry_device_received_id`).
- Guarantees reliable lexicographical range filtering and sorting (mixed `+00:00`, `.sss`, and `Z` strings in `sensor_timestamp` can misorder under raw SQLite text comparisons).
- Query parameters `start_time` / `end_time` accept UTC `Z` or `+00:00` and are normalized to whole-second UTC before inclusive comparison against `received_at`.
- **Dashboard label alignment (Task 6):** `dashboard/components/charts.py` now labels charts `"Persisted Telemetry History"` with x-axis `"Measurement Timestamp (UTC)"` and dynamically displays backend-reported `storage_mode` (`sqlite`). Measurement-time range filtering on `GET /api/v1/readings/history` remains deferred (requires a canonical UTC normalized `sensor_timestamp` column and index).

---

## Implemented Telemetry Payload Format (Flat 10-Field Contract)

> Implemented & tested across `simulator/`, `POST /api/v1/readings`, and SQLite persistence. See [SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md](SENSOR_DATA_CONTRACT_AND_COMPATIBILITY.md).

```json
{
  "device_id": "esp32-node-alpha",
  "source_type": "esp32",
  "timestamp": "2027-01-01T08:00:00Z",
  "pm1_0": null,
  "pm2_5": null,
  "pm10": null,
  "mq135_signal": null,
  "mq2_signal": null,
  "temperature": null,
  "humidity": null
}
```

---

## Standard Error Response Plan

- `400 Bad Request` — Malformed JSON or failed schema validation.
- `401 Unauthorized` / `403 Forbidden` — Missing or invalid device/API credential.
- `404 Not Found` — Unknown `device_id`, `sensor_id`, or `alert_id`.
- `422 Unprocessable Entity` — Semantically invalid measurement values or time range.
- `500 Internal Server Error` — Unexpected server or database error (logged with correlation ID).

---

## Security & Validation Plan

- Device authentication via API key / token (TBD) for hardware ingestion routes.
- Strict payload schema validation and timestamp sanity checks.
- Configurable CORS policy restricted to approved dashboard origins.
- Rate limiting on ingestion and report export endpoints.
