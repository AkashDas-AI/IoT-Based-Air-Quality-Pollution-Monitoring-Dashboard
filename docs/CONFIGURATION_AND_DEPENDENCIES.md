# Configuration and Dependencies

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Baseline Ready (No Dependencies Installed Yet)
- **Last Updated:** 2026-12-31

---

## Installed Dependencies Inventory

> **Current State:** No packages, SDKs, or libraries have been installed. This table will be updated strictly when dependencies are added during implementation.

| Component | Package / Library | Version | Purpose | Status |
| --- | --- | --- | --- | --- |
| Firmware (ESP32) | — | — | None installed yet | Pending |
| Backend | — | — | None installed yet | Pending |
| Database / ORM | — | — | None installed yet | Pending |
| Frontend | — | — | None installed yet | Pending |
| Testing / Tooling | — | — | None installed yet | Pending |

---

## Planned Configuration Areas

| Variable / Setting (Planned) | Category | Purpose | Default / Note |
| --- | --- | --- | --- |
| `APP_ENV` | Runtime | Environment mode (`development`, `testing`, `production`) | TBD |
| `API_HOST` / `API_PORT` | Backend | Bind host and port for API server | TBD |
| `DATABASE_URL` | Database | Connection string / file path for SQLite database | SQLite baseline (never commit secrets) |
| `MQTT_BROKER_URL` *(optional future)* | Messaging | Optional future broker URL (not used in initial HTTP baseline) | Not used initially |
| `DEVICE_API_KEY` | Security | Shared/per-device authentication token for ingestion | TBD (secret) |
| `LOG_LEVEL` / `LOG_DIR` | Logging | Logging verbosity and output directory | TBD |
| `SIMULATOR_ENABLED` | Simulation | Toggle virtual sensor generator on/off | TBD |
| `SIMULATOR_INTERVAL_SEC` | Simulation | Sampling period for virtual telemetry | TBD |
| `AQI_STANDARD` | AQI Engine | Selected official breakpoint standard | CPCB National AQI (where valid data is available) |
| `ALERT_COOLDOWN_SEC` | Alert Engine | Minimum cooldown window per rule/device | TBD |
| `DEVICE_OFFLINE_TIMEOUT_SEC` | Monitoring | Inactivity duration before marking a node offline | TBD |

---

## Security Hygiene

- Never commit real API keys, Wi-Fi credentials, database passwords, or tokens into source control or documentation.
- Document only placeholder names and descriptions inside `docs/`.
- Maintain a `.env.example` template once implementation begins.
