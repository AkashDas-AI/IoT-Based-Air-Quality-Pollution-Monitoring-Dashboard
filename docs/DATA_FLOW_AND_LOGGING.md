# Data Flow and Logging

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 8 – Task 6 End-to-End SQLite Data Logging Verified (Simulation-First; Hardware Deferred)
- **Last Updated:** 2027-01-01

---

## End-to-End Sensor Data Flow

The following sequence illustrates how telemetry flows from physical sensors (or the virtual simulator) through the ESP32, backend processing pipeline, database, logging system, and frontend dashboard.

```mermaid
sequenceDiagram
    participant S as Sensors / Virtual Sim
    participant E as ESP32 Firmware
    participant B as Backend Ingestion API
    participant V as Validator & AQI Engine
    participant DB as Database
    participant L as Data Logging System
    participant A as Alert Engine
    participant UI as Frontend Dashboard

    S->>E: Raw environmental readings
    E->>E: Checksum, filter, unit conversion
    E->>B: Telemetry payload (HTTP REST)
    B->>V: Authenticate & validate schema
    V->>DB: Persist normalized telemetry
    V->>L: Write structured ingestion log
    V->>V: Calculate AQI & severity band
    V->>DB: Store AQI snapshot
    V->>A: Evaluate pollution thresholds
    opt Threshold breached
        A->>DB: Record alert event
        A->>L: Log alert trigger
    end
    UI->>B: Request live/historical data (HTTP REST)
    B->>DB: Query telemetry, AQI & alerts
    DB-->>B: Result set
    B-->>UI: JSON response (periodic auto-refresh)
```

---

## Telemetry Payload Lifecycle

1. **Acquisition:** Edge sensor driver or virtual simulator produces a reading snapshot with local timestamp and source identifier.
2. **Packaging:** Readings are serialized into the unified flat JSON telemetry contract containing `device_id`, `source_type` (`"esp32"` or `"simulated"`), `timestamp` (ISO 8601 UTC), `pm1_0`, `pm2_5`, `pm10`, `mq135_signal`, `mq2_signal`, `temperature`, and `humidity` (see [SIMULATOR_AND_DATA_CONTRACT.md](SIMULATOR_AND_DATA_CONTRACT.md)).
3. **Transmission:** ESP32 sends data over Wi-Fi using **HTTP REST** (initial baseline; MQTT may be added later as an optional enhancement). The Python virtual simulator publishes to the same HTTP endpoint using the identical schema contract.
4. **Ingestion & Validation:** Backend verifies device identity, checks required fields, rejects malformed packets, and attaches server receipt timestamp.
5. **Enrichment:** Calibration metadata and AQI calculations are applied.
6. **Persistence:** Validated telemetry and derived AQI snapshots are stored in the database; invalid packets are logged for diagnostics.
7. **Alert Evaluation:** Alert rules inspect the newly computed AQI and pollutant values.
8. **Consumption & Reporting:** The local Streamlit + Plotly dashboard fetches updates via HTTP REST (periodic auto-refresh) and triggers **CSV** and plain-text **TXT** report exports (PDF optional) from actual stored SQLite readings. See [REPORT_GENERATION_ARCHITECTURE.md](REPORT_GENERATION_ARCHITECTURE.md).

---

## Data Logging System Design (Planned)

### Log Categories
- **Telemetry Ingestion Logs:** Accepted/rejected packet counts, source IDs, latency, validation failures.
- **Sensor & Hardware Logs:** Physical ESP32 Serial Monitor output, boot events, Wi-Fi reconnects, warm-up status, sensor read errors, timeouts. Virtual simulator console logs must remain clearly labeled as `simulated` and never presented as ESP32 Serial Monitor output.
- **AQI & Alert Logs:** Threshold crossings, alert creation, deduplication skips, acknowledgements, resolutions.
- **Application & Error Logs:** Unhandled exceptions, API request errors, database connection issues, simulator toggles.
- **Audit Logs:** Configuration changes, calibration updates, report generation events.

### Logging Standards
- **Format:** Structured logs (e.g., JSON lines or standardized timestamped entries) with severity levels (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`).
- **Retention & Rotation:** Log file rotation by size/date to prevent unbounded disk growth (exact policy TBD during implementation).
- **Traceability:** Include `device_id`, `request_id` (where applicable), and UTC timestamps in ISO 8601 format.
