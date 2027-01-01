# Database Design

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Phase 8 – Task 2 SQLite Connection & Migrations Implemented (See [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md); CRUD Persistence Not Implemented Yet)
- **Last Updated:** 2027-01-01

---

## Overview

This document outlines the conceptual database schema, entity relationships, indexing plan, and data retention strategy for storing device metadata, sensor telemetry, computed AQI snapshots, alerts, calibration records, and generated reports.

> **Concrete Phase 8 Schema:** For the implementation-ready SQLite DDL (`telemetry_readings`, `alerts`, `alert_events`, `schema_migrations`), WAL/FK configuration, and validated partial unique indexes, see [SQLITE_DATABASE_ARCHITECTURE.md](SQLITE_DATABASE_ARCHITECTURE.md).

---

## Conceptual Entity-Relationship Diagram

```mermaid
erDiagram
    DEVICES ||--o{ SENSORS : hosts
    DEVICES ||--o{ TELEMETRY_READINGS : reports
    DEVICES ||--o{ AQI_SNAPSHOTS : summarizes
    DEVICES ||--o{ ALERTS : triggers
    SENSORS ||--o{ CALIBRATION_LOGS : tracks
    ALERT_RULES ||--o{ ALERTS : evaluates

    DEVICES {
        string device_id PK
        string name
        string location
        string source_type
        string status
        datetime last_seen_at
        datetime created_at
    }

    SENSORS {
        string sensor_id PK
        string device_id FK
        string sensor_type
        string parameter
        string unit
        string interface_type
        boolean is_active
    }

    TELEMETRY_READINGS {
        string reading_id PK
        string device_id FK
        datetime recorded_at
        datetime ingested_at
        json values
        string quality_flag
        string source_type
    }

    AQI_SNAPSHOTS {
        string snapshot_id PK
        string device_id FK
        datetime calculated_at
        float aqi_value
        string category
        string dominant_pollutant
        json sub_indices
    }

    ALERT_RULES {
        string rule_id PK
        string parameter
        float warning_threshold
        float critical_threshold
        int cooldown_seconds
        boolean enabled
    }

    ALERTS {
        string alert_id PK
        string device_id FK
        string rule_id FK
        string severity
        string status
        float trigger_value
        string message
        datetime triggered_at
        datetime resolved_at
    }

    CALIBRATION_LOGS {
        string calibration_id PK
        string sensor_id FK
        float offset
        float scale_factor
        string reference_notes
        string performed_by
        datetime calibrated_at
    }
```

---

## Missing-Data & Integrity Rules (Planned)

- Store missing or invalid sensor measurements as SQL `NULL` — **never** replace missing values with numeric `0`.
- Preserve `source_type` (`"esp32"` vs. `"simulated"`) on every telemetry row so dashboard views, alerts, and CSV/TXT reports separate real and simulated data reliably.
- Store official AQI as `NULL` (reported as unavailable) whenever valid inputs and the applicable CPCB National AQI methodology cannot be satisfied.

---

## Planned Indexing Strategy

- Composite index on `(device_id, recorded_at DESC)` for fast latest-reading and time-range chart queries.
- Composite index on `(device_id, calculated_at DESC)` on `AQI_SNAPSHOTS`.
- Index on `(status, severity, triggered_at DESC)` on `ALERTS` for active alert feeds.
- Index on `source_type` to filter physical ESP32 telemetry from simulated data cleanly.

---

## Retention & Aggregation Policy (TBD)

- High-resolution raw telemetry retention window (e.g., 30–90 days) to be decided based on storage engine and deployment target.
- Periodic downsampling (hourly / daily averages, min, max) for long-term historical trend visualization and reporting.
- Separate archival/export mechanism before purging aged raw rows.

---

## Migration & Seed Strategy (Planned)

- Schema migrations and initial seed data (default alert rules, virtual test device definitions) will be documented here once the SQLite schema and Python driver/access layer are implemented.
