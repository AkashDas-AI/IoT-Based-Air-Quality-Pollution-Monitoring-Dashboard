# SQLite Database Architecture and Persistent Storage Schema

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author / Project Owner:** Akash Das
- **Phase / Task:** Phase 8 – Task 1 (SQLite Database Architecture & Schema Design)
- **Status:** Task 6 End-to-End Persistent Data Logging VERIFIED (`test_phase_eight_e2e_logging.py`, live continuous simulator + `PRAGMA integrity_check` / `foreign_key_check`, restart recovery, dashboard SQLite labels; `223/223` passing)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

Defines the implementation-ready **SQLite** persistence architecture to replace the current bounded in-memory telemetry store (`InMemoryTelemetryStore`) and in-memory alert store (`PollutionAlertEngine`).

- **Preserves:** Existing flat 10-field REST telemetry contract, both simulator modes (`--count` and `--continuous --interval 5`), Phase 5 educational classification, Phase 6 alert lifecycle, and Phase 7 dashboard HTTP REST API contracts.
- **Strictly Design Only:** Zero database repositories, CRUD code, connection managers, or `.db` files are created in Task 1.

---

## 2. Current Architecture Assessment

| Area | Current Verified Implementation | Gap Addressed by Phase 8 |
| --- | --- | --- |
| Telemetry storage | `InMemoryTelemetryStore` (`deque(maxlen=1000)`, `threading.RLock`) | Lost on restart; no multi-day range queries |
| Alert storage | `PollutionAlertEngine` (`_active_alerts`, bounded FIFO `_resolved_alerts`) | Lost on restart; no durable lifecycle event log |
| Database driver | Python stdlib `sqlite3 3.38.4` (verified in `.venv/`) | Not wired into `backend/` yet |
| Runtime directory | `data/runtime/` (exists since Phase 1) | Natural default location for `air_quality.db` |
| API honesty flags | `GET /api/v1/health` → `persistence_implemented: false`; `POST /api/v1/readings` → `persisted: false` | Flip to `true` **only** once SQLite writes are implemented & tested |

---

## 3. Proposed Database Architecture

- **Engine:** Python standard-library `sqlite3` (zero extra dependencies, local-first).
- **Default File Location:** `data/runtime/air_quality.db` (ignored by Git).
- **Testing Override:** `:memory:` or pytest `tmp_path / "test.db"` per `create_app()` instance.
- **Connection Policy:** Short-lived context-managed connections (or thread-local pooled connections) opened with:
  - `PRAGMA foreign_keys = ON;` (per connection — SQLite disables FKs by default)
  - `PRAGMA busy_timeout = 5000;` (waits up to 5 s on transient write lock contention)
  - `PRAGMA journal_mode = WAL;` (recommended for concurrent dashboard reads during simulator writes)
  - `PRAGMA synchronous = NORMAL;` (safe and fast under WAL mode)
- **Thread-Safety:** FastAPI endpoints run concurrently; WAL mode + `busy_timeout` + an explicit `threading.RLock` around write transactions ensure clean single-process reliability.

---

## 4. Persistence Flow

```mermaid
flowchart TD
    Source["Virtual Simulator / Future ESP32"] -->|"POST /api/v1/readings"| API["FastAPI Ingestion Route"]
    API --> Validate["JSON & Contract Validation"]
    Validate -->|"400 / 422"| Reject["Reject (Nothing Written)"]
    Validate -->|"Valid"| Classify["Phase 5 Classifier & AQI Readiness"]
    Classify --> Tx["Single SQLite Write Transaction"]
    Tx --> Tel["INSERT telemetry_readings"]
    Tx --> Alert["Evaluate Alert Engine -> INSERT/UPDATE alerts + INSERT alert_events"]
    Tel --> Commit{"COMMIT OK?"}
    Alert --> Commit
    Commit -- "Yes" --> Resp["202 Accepted (persisted: true)"]
    Commit -- "No" --> Rollback["ROLLBACK + HTTP 500 (Nothing Partially Written)"]
```

**Failure Rule:** Database write errors trigger a full `ROLLBACK` and return HTTP `500` — **never** returning `202 Accepted` or leaving in-memory alert state diverged from SQLite.

---

## 5. Proposed Configuration Keys

Minimal additions aligned with `backend/app/core/config.py` and `.env.example` (not modified in Task 1):

```env
DATABASE_PATH=data/runtime/air_quality.db
DATABASE_BUSY_TIMEOUT_MS=5000
DATABASE_WAL_ENABLED=true
DATABASE_FOREIGN_KEYS=true
```

---

## 6. Table Definitions

1. **`telemetry_readings`**: Flat accepted telemetry row + ingestion metadata (`received_at`, Phase 5 classification fields, `official_aqi_available` `0/1`, `official_aqi_status`, `official_aqi_reason`, optional `idempotency_key`). Missing sensor values remain SQL **`NULL`**, never `0`.
2. **`alerts`**: One row per alert lifecycle matching `AlertRecord` (`alert_id` PK, `device_id`, `source_type`, `rule_id`, `severity`, `severity_rank`, `pollution_category`, `trigger_pm2_5`, `trigger_pm10`, `unit`, `message`, `status`, `notification_status`, `suppression_count`, `triggered_at`, `last_observed_at`, `acknowledged_at`, `resolved_at`, `updated_at`). Partial unique index enforces **at most one open alert per `device_id`**.
3. **`alert_events`**: Append-only lifecycle audit table (`event_id` PK, `alert_id` FK → `alerts(alert_id) ON DELETE CASCADE`, `device_id`, `event_type`, `previous_status`, `new_status`, `previous_severity`, `new_severity`, `pm2_5`, `pm10`, `event_timestamp`, `note`). Preserves full history of `created`, `suppressed`, `escalated`, `updated_deescalated`, `acknowledged`, and `resolved` transitions that updating a single row in `alerts` would otherwise overwrite.
4. **`schema_migrations`**: Minimal built-in version tracker (`version` PK, `name`, `applied_at`).

---

## 7. Entity Relationship Diagram

```mermaid
erDiagram
    ALERTS ||--o{ ALERT_EVENTS : logs
    TELEMETRY_READINGS {
        int id PK
        string device_id
        string source_type
        string sensor_timestamp
        string received_at
        float pm1_0
        float pm2_5
        float pm10
        float mq135_signal
        float mq2_signal
        float temperature
        float humidity
        string classification_status
        string classification_category
        int official_aqi_available
        string idempotency_key UK
    }
    ALERTS {
        string alert_id PK
        string device_id
        string source_type
        string rule_id
        string severity
        int severity_rank
        string pollution_category
        string status
        string notification_status
        int suppression_count
        string triggered_at
        string last_observed_at
        string acknowledged_at
        string resolved_at
        string updated_at
    }
    ALERT_EVENTS {
        int event_id PK
        string alert_id FK
        string device_id
        string event_type
        string previous_status
        string new_status
        string previous_severity
        string new_severity
        string event_timestamp
    }
    SCHEMA_MIGRATIONS {
        int version PK
        string name
        string applied_at
    }
```

---

## 8. Complete SQLite DDL (Validated In-Memory)

```sql
PRAGMA foreign_keys = ON;

CREATE TABLE schema_migrations (
    version INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    applied_at TEXT NOT NULL
);

CREATE TABLE telemetry_readings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    device_id TEXT NOT NULL CHECK (length(trim(device_id)) > 0),
    source_type TEXT NOT NULL CHECK (source_type IN ('simulated', 'esp32')),
    sensor_timestamp TEXT NOT NULL,
    received_at TEXT NOT NULL,
    pm1_0 REAL CHECK (pm1_0 IS NULL OR (pm1_0 >= 0.0 AND pm1_0 <= 1000.0)),
    pm2_5 REAL CHECK (pm2_5 IS NULL OR (pm2_5 >= 0.0 AND pm2_5 <= 1000.0)),
    pm10 REAL CHECK (pm10 IS NULL OR (pm10 >= 0.0 AND pm10 <= 1000.0)),
    mq135_signal REAL CHECK (mq135_signal IS NULL OR mq135_signal >= 0.0),
    mq2_signal REAL CHECK (mq2_signal IS NULL OR mq2_signal >= 0.0),
    temperature REAL CHECK (temperature IS NULL OR (temperature >= -40.0 AND temperature <= 80.0)),
    humidity REAL CHECK (humidity IS NULL OR (humidity >= 0.0 AND humidity <= 100.0)),
    classification_status TEXT NOT NULL,
    classification_type TEXT NOT NULL,
    classification_category TEXT,
    classification_severity_rank INTEGER,
    classification_basis TEXT NOT NULL,
    classification_message TEXT NOT NULL,
    official_aqi_available INTEGER NOT NULL DEFAULT 0 CHECK (official_aqi_available IN (0, 1)),
    official_aqi_status TEXT NOT NULL,
    official_aqi_reason TEXT NOT NULL,
    idempotency_key TEXT UNIQUE
);

CREATE INDEX idx_telemetry_received_id ON telemetry_readings(received_at DESC, id DESC);
CREATE INDEX idx_telemetry_device_received_id ON telemetry_readings(device_id, received_at DESC, id DESC);
CREATE INDEX idx_telemetry_source_type ON telemetry_readings(source_type, received_at DESC);

CREATE TABLE alerts (
    alert_id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL CHECK (length(trim(device_id)) > 0),
    source_type TEXT NOT NULL CHECK (source_type IN ('simulated', 'esp32')),
    rule_id TEXT NOT NULL,
    severity TEXT NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
    severity_rank INTEGER NOT NULL CHECK (severity_rank BETWEEN 1 AND 4),
    pollution_category TEXT NOT NULL CHECK (pollution_category IN ('Moderate', 'Poor', 'Very Poor', 'Hazardous')),
    trigger_pm2_5 REAL CHECK (trigger_pm2_5 IS NULL OR (trigger_pm2_5 >= 0.0 AND trigger_pm2_5 <= 1000.0)),
    trigger_pm10 REAL CHECK (trigger_pm10 IS NULL OR (trigger_pm10 >= 0.0 AND trigger_pm10 <= 1000.0)),
    unit TEXT NOT NULL,
    message TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'acknowledged', 'resolved')),
    notification_status TEXT NOT NULL DEFAULT 'not_sent' CHECK (notification_status IN ('not_sent', 'sent', 'failed')),
    suppression_count INTEGER NOT NULL DEFAULT 0 CHECK (suppression_count >= 0),
    triggered_at TEXT NOT NULL,
    last_observed_at TEXT NOT NULL,
    acknowledged_at TEXT,
    resolved_at TEXT,
    updated_at TEXT NOT NULL
);

CREATE UNIQUE INDEX idx_alerts_one_open_per_device
    ON alerts(device_id) WHERE status IN ('active', 'acknowledged');
CREATE INDEX idx_alerts_status_triggered ON alerts(status, triggered_at DESC);
CREATE INDEX idx_alerts_device_status ON alerts(device_id, status, triggered_at DESC);
CREATE INDEX idx_alerts_resolved_at ON alerts(resolved_at ASC) WHERE status = 'resolved';

CREATE TABLE alert_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_id TEXT NOT NULL REFERENCES alerts(alert_id) ON DELETE CASCADE,
    device_id TEXT NOT NULL CHECK (length(trim(device_id)) > 0),
    event_type TEXT NOT NULL CHECK (event_type IN ('created', 'suppressed', 'escalated', 'updated_deescalated', 'acknowledged', 'resolved')),
    previous_status TEXT,
    new_status TEXT NOT NULL CHECK (new_status IN ('active', 'acknowledged', 'resolved')),
    previous_severity TEXT,
    new_severity TEXT NOT NULL CHECK (new_severity IN ('low', 'medium', 'high', 'critical')),
    pm2_5 REAL,
    pm10 REAL,
    event_timestamp TEXT NOT NULL,
    note TEXT
);

CREATE INDEX idx_alert_events_alert_time ON alert_events(alert_id, event_timestamp ASC, event_id ASC);
CREATE INDEX idx_alert_events_device_time ON alert_events(device_id, event_timestamp DESC, event_id DESC);
```

*Note:* SQLite `CHECK` constraints cannot enforce ISO 8601 UTC semantic validity, `pm1_0 <= pm2_5 <= pm10`, or cross-field lifecycle rules (e.g., `resolved_at IS NOT NULL` when `status='resolved'`); these remain enforced by the application validation and alert-engine layers.

---

## 9. Index & Query Strategy

| Query | Index Used | Ordering |
| --- | --- | --- |
| Latest telemetry (all / by device) | `idx_telemetry_received_id` / `idx_telemetry_device_received_id` | `received_at DESC, id DESC LIMIT 1` |
| Recent telemetry (`limit 1..100`) | `idx_telemetry_received_id` / `idx_telemetry_device_received_id` | Inner `DESC LIMIT ?`, outer `ASC` (`oldest_to_newest`) |
| Historical range & `source_type` filter | `idx_telemetry_device_received_id` / `idx_telemetry_source_type` | Bounded range/limit pagination |
| Open alerts (`active`/`acknowledged`) | `idx_alerts_one_open_per_device` / `idx_alerts_status_triggered` | `triggered_at DESC` |
| Resolved alert history | `idx_alerts_resolved_at` | `resolved_at ASC` (`oldest_to_newest`) |
| Alert lifecycle timeline | `idx_alert_events_alert_time` | `event_timestamp ASC, event_id ASC` |

---

## 10. Transaction & Concurrency Strategy

- Each ingestion request executes telemetry insert + alert upsert + alert event insert inside **one atomic transaction**.
- Acknowledgement requests update `alerts` and append `alert_events` atomically.
- WAL mode enables concurrent reads from Streamlit while FastAPI commits writes.

---

## 11. Duplicate / Retry Handling

- Do **not** put `UNIQUE(device_id, sensor_timestamp)` on `telemetry_readings`: second-level UTC timestamps can legitimately collide during `--allow-fast-interval` testing or rapid manual posts.
- Support optional nullable `idempotency_key TEXT UNIQUE` for future HTTP retry deduplication (e.g., ESP32 or HTTPX `Idempotency-Key` header).

---

## 12. Error Handling, Recovery & Backup

- Failed transactions execute `ROLLBACK` and return HTTP `500` without mutating responses to fake success.
- On startup, FastAPI runs idempotent migrations and restores open alerts from `alerts` where `status IN ('active', 'acknowledged')`.
- Backups use SQLite's online backup API (`sqlite3.Connection.backup()`) rather than copying an active WAL database file blindly.

---

## 13. Migration Strategy

Forward-only numbered SQL migrations stored in `backend/app/db/migrations/` tracked by `schema_migrations`. No heavy ORM/Alembic dependency required for the single-file local SQLite baseline.

---

## 14. Security & Data Integrity

- Parameterized SQL queries only (`?` placeholders) — never string concatenation.
- Database file lives under Git-ignored `data/runtime/`.
- Missing readings always persist as `NULL` — never `0`.
- Raw MQ signals remain explicitly labeled uncalibrated broad-response values.

---

## 15. Phase 8 Implementation Roadmap

1. **Task 1 (This Task):** Architecture & DDL design *(READY FOR REVIEW)*.
2. **Task 2:** SQLite connection manager, WAL/FK setup, and `schema_migrations` runner.
3. **Task 3:** Telemetry repository & persistence integration (keep `persisted: false` until verified).
4. **Task 4:** Alert & `alert_events` repository + restart recovery integration.
5. **Task 5:** Historical query API (`GET /api/v1/readings/history`) + tests.
6. **Task 6:** Comprehensive Phase 8 validation & final audit.

---

## 16. Design Decisions & Trade-Offs

- **Flat `telemetry_readings` table over JSON blobs:** Simpler SQL queries, strict column-level `CHECK` bounds, faster indexing for Phase 9 CSV/TXT reports and Plotly trends.
- **`alert_events` companion table:** Preserves complete lifecycle auditability without bloating `alerts`.
- **Stdlib `sqlite3` over SQLAlchemy/Postgres:** Zero extra dependencies, aligns with local-first student portfolio scope.
- **SQL DDL Validation Evidence:** Validated against temporary `:memory:` SQLite (`sqlite3 3.38.4`): `4` tables, `9` indexes, `NULL` preservation confirmed, partial unique index blocked second open alert, FK constraint rejected orphan `alert_events` row, and resolved alert allowed subsequent open alert.
- **Historical Timestamp Semantics (`received_at` vs `sensor_timestamp`):** `GET /api/v1/readings/history` intentionally filters and orders by server-normalized whole-second UTC `received_at` (`time_field: "received_at"`), matching `idx_telemetry_received_id` and `idx_telemetry_device_received_id`. Raw `sensor_timestamp` is stored verbatim (`Z` or `+00:00`, optional fractional seconds) and is not indexed for text range queries because mixed ISO 8601 representations can misorder lexicographically in SQLite. Supporting measurement-time range queries safely requires normalizing `sensor_timestamp` to canonical UTC and adding dedicated indexes in a future migration.
- **Validation Bounds Alignment:** API ingestion rejects non-finite JSON constants (`NaN`, `Infinity`, `-Infinity`) with `400` via `parse_constant`, and rejects invalid types, negative PM/MQ, out-of-range DHT22 temperature (`-40.0..80.0 °C`) and humidity (`0.0..99.9 %RH`), PM ordering violations, invalid/non-UTC timestamps, and unsupported `source_type` with `422` before any SQLite write. The SQLite `CHECK` on `humidity` (`<= 100.0`) acts as a slightly looser storage guardrail behind the stricter application validator (`<= 99.9`).

---

## 17. Future Retention & Downsampling Proposals *(Not Implemented)*

*(Consolidated from `DATABASE_DESIGN.md` — future considerations only.)*

- **High-resolution raw telemetry retention window:** 30–90 days (TBD based on storage size and deployment target).
- **Periodic downsampling:** Hourly / daily averages, min, and max for long-term historical trends and reporting.
- **Archival exports:** Scheduled CSV/TXT backups before pruning older rows.
