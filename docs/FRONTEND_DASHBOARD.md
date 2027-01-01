# Frontend Dashboard

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** **Implemented, Polished and Tested** (Phases 7 & 9 + Pre-Phase 10 Dark-Theme Polish)
- **Source of Truth:** `dashboard/`, `.streamlit/config.toml`, `tests/integration/test_dashboard_*.py`
- **Last Updated:** 2027-01-01

---

## Overview

A local-first, dark-themed **Streamlit + Plotly** monitoring dashboard communicating **exclusively over HTTP REST** via `DashboardApiClient` (`0` imports from `backend.*`, enforced by AST test).

- **Theme:** `.streamlit/config.toml` (`base="dark"`, background `#0E1117`, surface `#161B22`, teal accent `#2DD4BF`, text `#E6EDF3`, `gatherUsageStats=false`).
- **Start locally:** `.\.venv\Scripts\python.exe -m streamlit run dashboard/app.py`

---

## Implemented Dashboard Sections & API Sources

| Section / Component | File | Backend Endpoint(s) | Key Capabilities |
| --- | --- | --- | --- |
| **Status Panel** | `components/status_panel.py` | `GET /api/v1/health`, `/readings/latest` | Online/degraded/offline health, `database_status`, live/stale freshness (`received_at`), device & source |
| **Live KPI Cards** | `components/metric_cards.py` | `GET /api/v1/readings/latest` | 5 bordered sensor cards (`PM2.5`, `PM10`, `PM1.0`, `Temp`, `%RH`) + `Pollution Classification` & `Alert Status` |
| **Pollution Classification** | `components/pollution_panel.py` | `GET /api/v1/readings/latest` | Project-defined educational category clearly separated from **`Official CPCB AQI: Unavailable`** |
| **Alerts & History** | `components/alert_panel.py` | `GET /api/v1/alerts`, `/alerts/history`, `POST /alerts/{id}/acknowledge` | Active alerts + acknowledgement button + resolved table (`ID` short + `Full Alert ID`, dynamic `storage_mode`) |
| **Historical Charts** | `components/charts.py` | `GET /api/v1/readings/recent` | Dark-mode Plotly (`plotly_dark`, transparent bg, `connectgaps=False`) titled `Persisted Telemetry History` |
| **Reports & Exports** | `components/report_panel.py` | `GET /api/v1/reports/{telemetry.csv,summary.txt}` | Device filter (`All devices` + observed IDs), optional UTC date range (`received_at`), on-demand CSV/TXT `st.download_button`, stale-cache guard |

---

## Known Dashboard Limitations

- **Device dropdown:** Populated strictly from devices observed in fetched `recent`/`latest` payloads (no `/api/v1/devices` list endpoint exists yet).
- **No PDF export or cloud hosting:** Local CSV and TXT downloads only.
- **Screenshots:** Verified owner-captured dark-mode PNGs live in `assets/images/dashboard-{overview,alert-history,historical-charts}.png`.
