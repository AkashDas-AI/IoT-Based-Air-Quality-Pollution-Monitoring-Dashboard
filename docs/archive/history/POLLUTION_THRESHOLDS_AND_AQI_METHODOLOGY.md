# Pollution Thresholds and AQI Methodology

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 5 – Task 1 (Requirements & Methodology Definition Only)
- **Status:** READY FOR REVIEW (No Classification Engine Implemented Yet)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document establishes the **project-defined particulate pollution classification rules**, **centralized threshold configuration strategy**, **official CPCB National AQI review**, and **proposed future engine interface** for Phase 5.

- **In Scope:** Threshold tables, decision rules, boundary/missing-data policy, official CPCB AQI review, data-sufficiency gap analysis, configuration design, and proposed engine I/O contract.
- **Out of Scope:** Implementing the classification engine (**Task 2**), official AQI calculations, alert generation (**Phase 6**), SQLite persistence (**Phase 8**), dashboard integration (**Phase 7**), or modifying Phase 4 code/telemetry contracts.

---

## 2. Existing Telemetry Inputs (Phase 4 Contract)

Compatible directly with the approved flat 10-field JSON telemetry contract (`source_type`: `"simulated"` | `"esp32"`):

- **Inputs Used for Project Classification:** `pm2_5` (µg/m³), `pm10` (µg/m³), `timestamp` (UTC ISO 8601).
- **Inputs NOT Used for Official AQI or Calibrated Concentration:** `mq135_signal` and `mq2_signal` remain generic, uncalibrated broad-response signals and must **never** be treated as ppm, CO₂, or AQI inputs.
- **Contextual Fields:** `pm1_0`, `temperature`, `humidity`, `device_id`, `source_type`.

---

## 3. Project-Defined Pollution Categories

> **Important Distinction:** The categories and ranges below are **project-defined / educational particulate classifications** designed for monitoring and simulation feedback. They are **NOT official CPCB National AQI values or official CPCB category designations**. Using similarly named categories (e.g., `Good`, `Poor`, `Very Poor`) does **not** make these project thresholds equivalent to official CPCB classifications.

Five ordered severity ranks are defined: `Good` (1), `Moderate` (2), `Poor` (3), `Very Poor` (4), and `Hazardous` (5).

---

## 4. PM2.5 and PM10 Threshold Table

All ranges are in **µg/m³** using continuous **closed/half-open boundaries** so decimal values never fall into gaps (upper cap aligns with Phase 4 validation bound `1000.0 µg/m³`):

| Project Category | Rank | PM2.5 (µg/m³) | PM10 (µg/m³) | Rationale *(Project-Defined)* |
| --- | --- | --- | --- | --- |
| **`Good`** | `1` | `[0.0, 30.0]` | `[0.0, 50.0]` | Low estimated/simulated particulate concentration |
| **`Moderate`** | `2` | `(30.0, 90.0]` | `(50.0, 150.0]` | Noticeably elevated particulate concentration |
| **`Poor`** | `3` | `(90.0, 120.0]` | `(150.0, 250.0]` | High particulate concentration warranting caution |
| **`Very Poor`** | `4` | `(120.0, 250.0]` | `(250.0, 430.0]` | Very high particulate concentration |
| **`Hazardous`** | `5` | `(250.0, 1000.0]` | `(430.0, 1000.0]` | Extreme project-defined simulated/estimated levels |

*Alignment check with existing Phase 4 scenarios:* `normal` (`pm2_5 ≈ 14`) → `Good`; `moderate` (`pm2_5 ≈ 75`) → `Moderate`; `smoke_event` peak (`pm2_5 ≈ 155`) → `Very Poor`; `hazardous` (`pm2_5 ≈ 280`) → `Hazardous`; `temp_humidity_variation` (`pm2_5 ≈ 18`) → `Good`.

---

## 5. Classification Decision Rules

1. Evaluate `pm2_5` independently (if non-null and valid) → `pm2_5_category`.
2. Evaluate `pm10` independently (if non-null and valid) → `pm10_category`.
3. **Both available:** Choose the **worst (highest rank)** category between the two. Record `classification_basis = "worst_of_pm2_5_and_pm10"`.
4. **Only `pm2_5` available:** Use `pm2_5_category`. Record `classification_basis = "pm2_5_only"`.
5. **Only `pm10` available:** Use `pm10_category`. Record `classification_basis = "pm10_only"`.
6. **Neither available:** Return `status = "insufficient_data"`, `category = None`, `classification_basis = "no_valid_pm_data"`.

---

## 6. Boundary Conditions

- `0.0 µg/m³` is a valid numeric reading → **`Good`** (lower bound inclusive).
- Exact upper boundaries belong to the lower band: e.g., `pm2_5 = 30.0` → **`Good`**, `pm2_5 = 30.1` → **`Moderate`**; `pm10 = 250.0` → **`Poor`**, `pm10 = 250.1` → **`Very Poor`**.
- `pm2_5 = 1000.0` / `pm10 = 1000.0` → **`Hazardous`**.
- Values `< 0.0`, `> 1000.0`, `NaN`, `±Infinity`, booleans, or non-numeric types are rejected (`status = "invalid_input"`).

---

## 7. Missing-Data Handling

- Missing (`None`/`null`) measurements are **never** converted to `0.0`.
- Single missing pollutant falls back cleanly to the remaining valid pollutant (documented via `classification_basis`).
- Both pollutants missing yields `status = "insufficient_data"` and `category = None` — never an invented category.

---

## 8. Official CPCB National AQI Methodology (Reference Only)

Under India's **Central Pollution Control Board (CPCB) National Air Quality Index (NAQI)** launched in October 2014:

- **Six Official Categories & AQI Index Ranges:** `Good` (`0–50`), `Satisfactory` (`51–100`), `Moderately Polluted` (`101–200`), `Poor` (`201–300`), `Very Poor` (`301–400`), `Severe` (`401–500`).
- **Official PM2.5 & PM10 Concentration Breakpoints (24-hr average, µg/m³ — distinct from AQI index ranges):**

| Official CPCB Category | AQI Index Range | PM2.5 Concentration (24-hr, µg/m³) | PM10 Concentration (24-hr, µg/m³) |
| --- | --- | --- | --- |
| Good | `0–50` | `0–30` | `0–50` |
| Satisfactory | `51–100` | `31–60` | `51–100` |
| Moderately Polluted | `101–200` | `61–90` | `101–250` |
| Poor | `201–300` | `91–120` | `251–350` |
| Very Poor | `301–400` | `121–250` | `351–430` |
| Severe | `401–500` | `> 250` | `> 430` |

- **Sub-Index Formula:**
  $$I_i = \frac{I_{\text{HI}} - I_{\text{LO}}}{B_{\text{HI}} - B_{\text{LO}}} \times (C_i - B_{\text{LO}}) + I_{\text{LO}}$$
- **Official Data-Sufficiency & Averaging Rules (CPCB Methodology):**
  - **Individual pollutant sub-index:** Requires a minimum of **16 hours of valid data** within the averaging window for a pollutant sub-index calculation.
  - **Overall AQI:** Requires data for **at least 3 qualifying pollutants**, and **at least one of those 3 pollutants must be `PM2.5` or `PM10`**. Overall AQI equals the maximum (worst) sub-index across eligible pollutants.
  - **Combined distinction:** Satisfying the **16-hour valid-data requirement** for one or two pollutants does **NOT** satisfy the **3-pollutant requirement** needed for an overall official AQI.
  - **Averaging Periods:** `24-hour` average for `PM2.5`, `PM10`, `NO₂`, `SO₂`, `NH₃`, and `Pb`; `8-hour` average for `CO` and `O₃`.

---

## 9. Official AQI Data Requirements vs. Current Project Telemetry

| CPCB Requirement | Current Project Telemetry | Satisfied? |
| --- | --- | --- |
| **Minimum 16 hrs valid data per sub-index** | Single instantaneous / 5-second virtual samples (no historical DB yet) | **No** |
| **≥ 3 qualifying pollutants** (incl. PM2.5 or PM10) | Only 2 particulate estimates (`pm2_5`, `pm10`) + uncalibrated MQ signals | **No** |
| **24-hour averaging window** for PM2.5 / PM10 | Single instantaneous / 5-second virtual samples | **No** |
| **Validated regulatory-grade evidence** | Simulated estimates (future low-cost PMS5003 estimates) | **No** |
| **No raw MQ substitution** | `mq135_signal` / `mq2_signal` are broad-response only | **Excluded by rule** |

**Conclusion:** **Official CPCB National AQI CANNOT currently be calculated.** Any future official-AQI output field must report **`status = "unavailable"`** until valid calibrated data, ≥ 3 qualifying pollutants, and 24-hour averaging windows are available. Never claim 5-second readings produce a valid official daily AQI.

---

## 10. Current Project Limitations

- Only `pm2_5` and `pm10` are eligible inputs for project-defined classification.
- Project-defined categories are educational/operational indicators — not regulatory CPCB AQI values.
- No historical SQLite storage exists yet to compute rolling 24-hour averages.
- Simulated readings are synthetic and not physical sensor measurements.

---

## 11. Threshold Configuration Design (For Task 2)

- Centralize all threshold bands inside a **single immutable configuration module** (e.g., `backend/app/core/thresholds.py` or equivalent dedicated module) using typed frozen tuples/dataclasses with explicit `unit = "µg/m³"`, `lower_bound`, `upper_bound`, `lower_inclusive`, `upper_inclusive`, and `rank`.
- Never scatter numeric threshold literals across API routes, simulator code, alert handlers, or UI code.
- Explicitly carry a `classification_type = "project_defined_educational"` tag on every output so it can never be confused with `official_cpcb_aqi`.
- Record every future threshold adjustment in `docs/POLLUTION_THRESHOLDS_AND_AQI_METHODOLOGY.md` and `docs/EXECUTION_LOG.md`.

---

## 12. Proposed Future Engine Input / Output Interface

**Input:** Validated flat telemetry record (`pm2_5`, `pm10`, `timestamp`) — compatible with Phase 4 contract without modifying it.

**Proposed Output (Logical Structure — Not Implemented Yet):**

| Output Field | Type | Description |
| --- | --- | --- |
| `status` | Enum string | `"classified"`, `"insufficient_data"`, or `"invalid_input"` |
| `classification_type` | String | Always `"project_defined_educational"` (distinct from official AQI) |
| `official_aqi_status` | String | `"unavailable"` (until CPCB requirements are met) |
| `category` | String \| `None` | `Good`, `Moderate`, `Poor`, `Very Poor`, `Hazardous`, or `None` |
| `pm2_5_value` | Float \| `None` | Input PM2.5 reading (preserved unchanged) |
| `pm10_value` | Float \| `None` | Input PM10 reading (preserved unchanged) |
| `unit` | String | `"µg/m³"` |
| `classification_basis` | String | `"worst_of_pm2_5_and_pm10"`, `"pm2_5_only"`, `"pm10_only"`, `"no_valid_pm_data"`, or `"invalid_input"` |
| `evaluated_at` | String | UTC ISO 8601 evaluation timestamp |
| `message` | String | Clear human-readable explanation of outcome |

---

## 13. Authoritative References

### Primary Official CPCB Sources
1. **Central Pollution Control Board (CPCB)** — *How is AQI calculated?*  
   https://www.cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvSG93X0FRSV9DYWxjdWxhdGVkLnBkZg%3D%3D
2. **Central Pollution Control Board (CPCB)** — *About National Air Quality Index*  
   https://www.cpcb.gov.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvQWJvdXRfQVFJLnBkZg%3D%3D
3. **Central Pollution Control Board (CPCB)** — *National Air Quality Index, Final Technical Report*  
   https://app.cpcbccr.com/ccr_docs/FINAL-REPORT_AQI_.pdf

### Supplementary Secondary References
- **Swechha** — *National Air Quality Index Rules Summary:* https://swechha.in/
- **In-Air** — *India CPCB AQI Breakpoints Reference:* https://in-air.in/

> *Verification Note:* Primary CPCB PDFs are cited directly as requested; secondary summaries are retained solely as supplementary cross-references. Live remote PDF fetching is restricted in the offline sandbox environment, so breakpoint tables cross-check the previously retrieved CPCB summary values without silent rounding or modification.

---

## 14. Implementation Plan for Phase 5 – Task 2

1. Create centralized immutable threshold configuration module.
2. Implement pure, stateless project-defined particulate classification function following Sections 4–7 and 12.
3. Return `official_aqi_status = "unavailable"` explicitly (no fake AQI).
4. Add unit tests covering every exact boundary, mixed PM2.5/PM10 conflict, single-missing PM, both-missing PM, `0.0`, and invalid inputs.
5. Do not alter Phase 4 telemetry contract or add DB/alert/UI coupling yet.
