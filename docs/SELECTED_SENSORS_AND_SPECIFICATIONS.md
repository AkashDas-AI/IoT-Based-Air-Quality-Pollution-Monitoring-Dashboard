# Selected Sensors and Specifications

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 2 – Task 2 (Sensor Selection & Technical Specifications)
- **Status:** **Approved Sensor Baseline** (Simulation-First; Python Simulator Implemented — Physical Sensors Not Tested)
- **Last Updated:** 2027-01-01

---

## 1. Introduction

This document evaluates and finalizes the four environmental sensor models defining the project's sensor architecture, evaluated against the criteria established in [archive/history/SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md](archive/history/SENSOR_AND_COMPONENT_SELECTION_CRITERIA.md).

Because physical hardware is currently unavailable, this project follows a **simulation-first** strategy: all four selected sensors are modeled in Python first while keeping full technical compatibility with a future **ESP32**-based physical implementation.

Specifications in this document are explicitly labeled as:
- **Manufacturer Spec** — directly from manufacturer/distributor datasheet summaries retrieved during Task 2.
- **Typical Characteristic** — commonly observed operational behavior noted in technical references.
- **Project Assumption** — engineering choice or safety rule applied by this project.
- **Simulation Parameter** — planned software representation for the Python virtual simulator (not implemented yet).

---

## 2. Sensor Selection Summary

All four candidate sensors meet the project's technical, simulation-first, and future ESP32 compatibility criteria and are **selected as the baseline sensor set**:

| Sensor Model | Category | Selection Decision | Primary Parameters & Units |
| --- | --- | --- | --- |
| **PMS5003** | Particulate Matter | **Selected (Primary)** | PM1.0, PM2.5, PM10 estimates (µg/m³) |
| **MQ-135** | Broad-Response Gas | **Selected (Primary, with limitations)** | Uncalibrated gas-response index / raw-equivalent signal |
| **MQ-2** | Combustible Gas & Smoke | **Selected (Secondary / Optional Hardware)** | Uncalibrated combustible gas / smoke indicator |
| **DHT22 (AM2302)** | Temperature & Humidity | **Selected (Primary)** | Temperature (°C), Relative Humidity (%RH) |

---

## 3. Individual Sensor Specifications

### 3.1 PMS5003 — Particulate Matter Sensor (Plantower)

- **Primary Purpose:** Optical laser-scattering particulate matter concentration estimation (`PM1.0`, `PM2.5`, `PM10`).
- **Manufacturer Specs:**
  - Effective concentration range: **0 to 500 µg/m³** (maximum range up to **1000 µg/m³**).
  - Particle size detection range: **0.3 to 10 µm** (binned at 0.3, 0.5, 1.0, 2.5, 5.0, 10 µm).
  - Resolution: **1 µg/m³**.
  - Response time: **≤ 10 s** (streams once per second).
  - Operating voltage: **5.0V DC** (4.5V–5.5V) for internal fan and laser.
  - Active current: **≤ 100 mA**; sleep/standby current: **≤ 200 µA**.
  - Interface: **UART (TTL serial)**, **9600 bps**, 8N1, **3.3V logic level** (TX/RX).
- **Typical Characteristics & Limitations:**
  - High humidity or dense fog can skew optical readings higher (water droplets scatter laser light).
  - Provides **estimates**, not regulatory/reference-grade gravimetric measurements.
  - Internal fan and optical chamber are susceptible to dust accumulation and wear over time.
- **Calibration Requirements:** Factory-calibrated optical counter; requires clean airflow, frame checksum verification, and awareness of humidity interference.
- **Simulation Suitability:** High — cleanly emits PM1.0, PM2.5, and PM10 series with realistic trends, spikes, and invalid/missing frames.
- **Future ESP32 Integration:** Power from regulated **5V** supply; UART TX/RX are **3.3V TTL**, making direct connection to ESP32 hardware UART compatible (*verify exact module pinout before wiring*).
- **Selection Rationale:** Widely supported, digital checksum-protected UART output, native 3.3V serial logic, and reports PM2.5/PM10 directly required for dashboard, reporting, and CPCB-aligned interpretation (where validity criteria are met).

---

### 3.2 MQ-135 — Broad-Response Gas Sensor (Winsen)

- **Primary Purpose:** Broad-response air-quality gas/smoke change detection (trend/indicator only).
- **Manufacturer Specs (Winsen MQ-135):**
  - Sensing material: Tin dioxide (SnO₂) semiconductor.
  - Stated detection range: **10–1000 ppm** *(applies specifically to Winsen's stated test gases — e.g., ammonia, toluene, hydrogen, smoke — under manufacturer test conditions; **not** a universal range for all gases/pollutants and **not** a calibrated CO₂ measurement)*.
  - Heater voltage ($V_H$): **5.0V ± 0.1V** (AC or DC).
  - Heater resistance ($R_H$): **29 Ω ± 3 Ω** (at room temperature).
  - Heater power consumption ($P_H$): **≤ 950 mW** (~170 mA typical at 5V).
  - Circuit loop voltage ($V_C$): **≤ 24V DC** (standard test condition: **5.0V ± 0.1V**).
  - Load resistance ($R_L$): **Adjustable** (module potentiometers vary by breakout board).
  - Preheat / aging time: **Over 48 hours** initial burn-in for new or long-stored sensors.
- **Typical Characteristics & Limitations:**
  - **Not a selective or calibrated CO₂ sensor.** Responds broadly to multiple gases (ammonia, sulfide, benzene series vapor, toluene, hydrogen, smoke, etc.). Do **not** apply the 10–1000 ppm test-gas range indiscriminately to arbitrary pollutants.
  - **Raw ADC readings must NOT be presented as validated ppm concentrations** without a proper, verified calibration method.
  - *Stabilization note:* Initial manufacturer-specified burn-in is **> 48 hours** for new or long-stored sensors. After a power interruption, allow a short operational stabilization period before trusting steady-state values. Under continuous powered operation, no repeated daily warm-up cycle is universally required by the datasheet.
  - Strongly influenced by temperature, humidity, heater aging, and breakout-board resistor tolerances.
- **Simulation Suitability:** High — modeled as an explicitly labeled **broad-response gas-response index / raw-equivalent signal** (not ppm and not AQI).
- **Future ESP32 Integration:** Analog output from a 5V breakout module **must not connect directly** to an ESP32 ADC pin; use a voltage divider to keep input strictly **≤ 3.3V** and assign to **ADC1** only (to avoid ADC2/Wi-Fi conflicts). Size regulated 5V supply for ~170 mA heater load.
- **Selection Rationale:** Cost-effective, well-documented educational gas-response sensor suitable for demonstrating pollution-change detection and Scenario C spikes when documented honestly without calibrated ppm/CO₂ claims.

---

### 3.3 MQ-2 — Combustible Gas and Smoke Sensor (Winsen)

- **Primary Purpose:** Broad-response combustible-gas and smoke spike detection *(secondary / optional physical sensor)*.
- **Manufacturer Specs (Winsen MQ-2):**
  - Target gases: Combustible/flammable gases (e.g., LPG, propane, butane, methane, hydrogen, alcohol) and smoke.
  - Datasheet detection range (**flammable gas only**): **300 to 10,000 ppm** *(manufacturer standard test conditions: `20°C ± 2°C`, `55% ± 5% RH`; **do not apply this ppm range to smoke** — smoke response is treated strictly as a broad-response indication unless a separately validated measurement method is established)*.
  - Sensing material: Tin dioxide (SnO₂) semiconductor.
  - Heater voltage ($V_H$): **5.0V ± 0.1V** (AC or DC).
  - Heater resistance ($R_H$): **29 Ω ± 3 Ω** or **30 Ω ± 3 Ω** (minor variant difference across datasheet revisions).
  - Heater power consumption ($P_H$): **≤ 950 mW**.
  - Circuit loop voltage ($V_C$): **≤ 24V DC** (standard test condition: **5.0V ± 0.1V**).
  - Load resistance ($R_L$): **Adjustable**.
  - Preheat / aging time: **Not less than 48 hours** initial burn-in for new or long-stored sensors *(after power interruption, allow a brief stabilization period; under continuous power, no universal daily warm-up is required)*.
- **Typical Characteristics & Limitations:**
  - Broad-response only — **cannot selectively identify a specific gas** from an uncalibrated analog reading.
  - Raw ADC counts must **never** be reported as calibrated ppm.
  - High heater power consumption, environmental drift, and variant differences in breakout `R_L` resistors.
- **Simulation Suitability:** High — modeled as an explicitly labeled **combustible gas / smoke indicator** ideal for Scenario C (smoke/gas leakage simulation).
- **Future ESP32 Integration:** Same electrical rules as MQ-135: 5V heater rail, **voltage divider / level conditioning ≤ 3.3V** on analog output, and **ADC1** pin assignment only.
- **Selection Rationale:** Strong educational complement to MQ-135 for smoke and sudden combustible-gas spike detection in both simulation and optional future hardware builds.

---

### 3.4 DHT22 (AM2302) — Temperature and Relative Humidity Sensor (Aosong)

- **Primary Purpose:** Ambient temperature (°C) and relative humidity (%RH) measurement.
- **Manufacturer Specs (Aosong DHT22 / AM2302):**
  - Operating voltage: **3.3V to 5.5V DC** (some datasheet revisions list up to 6.0V max).
  - Temperature range: **-40°C to +80°C**; resolution: **0.1°C**; accuracy: **±0.5°C (max)**; repeatability: **±0.2°C**.
  - Humidity **normal working scope:** **0–80% RH**; **extended measuring range:** up to **99.9% RH** (sometimes listed as 0–100% RH in distributor summaries). *Extended measuring range does **not** imply the same accuracy or recommended operating conditions across the full range; prolonged exposure above 80% RH may cause drift or deviation.*
  - Humidity resolution: **0.1% RH**; accuracy: **±2% RH (typical)**, **±5% RH (max)**; repeatability: **±1% RH**; hysteresis: **±0.3% RH**; long-term stability: **±0.5% RH/year**.
  - Interface: Digital single-bus (proprietary 1-wire protocol).
  - Minimum sampling period: **≥ 2 seconds** between reads.
  - Power-up delay: **1 second** before sending commands.
- **Typical Characteristics & Limitations:**
  - Reading faster than every 2 seconds can cause self-heating and inaccurate data.
  - Susceptible to condensation and slow response after sudden humidity jumps.
  - Some bare 4-pin units need an external pull-up resistor; 3-pin breakout modules typically include one.
- **Simulation Suitability:** High — supports stable indoor baselines and rising/falling Scenario E variations.
- **Future ESP32 Integration:** Native **3.3V DC** operation and 3.3V digital signal compatibility make it safe for direct ESP32 GPIO connection (*verify pull-up resistor on exact module variant*).
- **Selection Rationale:** Simple digital interface, native 3.3V compatibility, wide ambient coverage, and well-known reliability for student IoT monitoring projects.

---

## 4. Comparison Table

| Specification | PMS5003 | MQ-135 | MQ-2 | DHT22 (AM2302) |
| --- | --- | --- | --- | --- |
| **Manufacturer** | Plantower | Winsen | Winsen | Aosong |
| **Role** | Primary (PM) | Primary (Gas Index) | Secondary / Optional | Primary (Temp / RH) |
| **Parameters** | PM1.0, PM2.5, PM10 | Broad-response gases/smoke | Combustible gases/smoke | Temp, Relative Humidity |
| **Units** | µg/m³ | Uncalibrated index / raw-equiv | Uncalibrated index / raw-equiv | °C, %RH |
| **Range (Mfr Spec)** | 0–500 µg/m³ (max 1000) | 10–1000 ppm *(specified test gases only; uncalibrated)* | 300–10,000 ppm *(flammable gas only; smoke uncalibrated)* | -40 to +80°C; 0–80% RH normal (up to 99.9% RH ext.) |
| **Resolution / Accuracy** | 1 µg/m³ (estimate) | Non-selective / uncalibrated | Non-selective / uncalibrated | 0.1°C (±0.5°C); 0.1% (±2–5% RH) |
| **Interface** | UART (9600 bps, 8N1) | Analog (voltage) | Analog (voltage) | Digital single-bus |
| **Logic Level** | 3.3V TTL | Depends on $V_C$ (scale to ≤ 3.3V) | Depends on $V_C$ (scale to ≤ 3.3V) | 3.3V compatible |
| **Supply Voltage** | 5.0V DC (≤ 100 mA) | 5.0V DC heater (≤ 950 mW) | 5.0V DC heater (≤ 950 mW) | 3.3–5.5V DC |
| **Warm-Up / Preheat** | ≤ 10 s response | > 48 h initial burn-in; stabilize after power-loss | ≥ 48 h initial burn-in; stabilize after power-loss | 1 s boot; ≥ 2 s interval |
| **Direct ESP32 Safe?** | Yes (TX/RX 3.3V; 5V VCC) | **No** (voltage divider + ADC1) | **No** (voltage divider + ADC1) | Yes (at 3.3V VCC) |
| **Simulation Feasibility** | High | High | High | High |

---

## 5. Simulation Equivalents

> **Simulation Parameters (Planned — Simulator Not Implemented Yet):**

| Physical Sensor | Simulated Measurements | Realistic Behaviour to Model |
| --- | --- | --- |
| **PMS5003** | `pm1_0`, `pm2_5`, `pm10` (µg/m³) | Normal baseline (low PM with PM1.0 ≤ PM2.5 ≤ PM10), gradual urban rise, sudden pollution spikes, hazardous levels, small sensor noise, and occasional missing/invalid (`NULL`) frames |
| **MQ-135** | Broad-response gas/smoke indicator or explicitly labeled raw-equivalent signal | Stable clean-air baseline with micro-noise, gradual drift, sharp rise during Scenario C/D events, and warm-up/fault flags *(never labeled calibrated CO₂ ppm or AQI)* |
| **MQ-2** | Combustible gas/smoke indicator or explicitly labeled raw-equivalent signal | Low resting baseline with minor noise, sharp spike during Scenario C (smoke/gas leakage simulation), recovery decay, and missing/fault states *(never claims specific gas ID)* |
| **DHT22** | `temperature` (°C), `humidity` (%RH) | Stable ambient baseline (Scenarios A–D), smooth rising/falling temperature and shifting humidity (Scenario E), slight noise, and occasional `NULL` read-failure events |

- All simulated payloads must include `source_type: "simulated"` and use the exact same HTTP REST JSON contract planned for future ESP32 hardware.
- Missing or invalid values must remain `NULL` / unavailable — never silently coerced to `0`.

---

## 6. Future ESP32 Compatibility

> **Electrical Safety Rule (Project Assumption):** **ESP32 GPIO pins are 3.3V logic and are NOT 5V tolerant.**

- **PMS5003 UART:** Supply **5V** power to the sensor; UART TX/RX use **3.3V TTL** logic and map to an ESP32 hardware UART peripheral.
- **MQ-135 & MQ-2 Analog Outputs:** **ESP32 GPIO is NOT 5V tolerant.** MQ sensor modules and breakout-board output circuits vary significantly by vendor—do **not** assume every module produces the same analog output voltage. Before connecting any MQ module, verify its exact schematic and **measure its actual output voltage**. Apply appropriate voltage conditioning (e.g., resistive divider) so the input remains strictly within the selected ESP32 chip variant's permitted ADC input range. Use **ADC1** channels only (ADC2 conflicts with Wi-Fi). *Note: The exact ESP32 variant and ADC attenuation/configuration remain future decisions (Phase 3 / hardware phase).*
- **DHT22 Digital Interface:** Power from **3.3V** for safe direct GPIO connection; respect the **≥ 2 s** polling interval and verify pull-up resistor presence on the specific module.
- **Common Ground & Power Budget:** Maintain shared `GND` across ESP32, 5V regulated supply, and all sensors. Account for combined load: Wi-Fi peaks + PMS5003 (~100 mA) + MQ-135 (~170 mA) + MQ-2 (~170 mA if attached).
- **Shared Telemetry Contract:** Future ESP32 firmware must emit the same JSON payload fields used by the Python simulator, tagging records `source_type: "esp32"`.

---

## 7. Calibration and Technical Limitations

- **MQ-135 & MQ-2:** Broad-response SnO₂ sensors specify ≥ 48-hour initial preheating/burn-in for new or long-stored units; after power interruptions, allow operational stabilization before treating readings as steady (continuous operation does not require a repeated daily warm-up). They exhibit cross-sensitivity, temperature/humidity drift, and aging. Raw ADC values **cannot** be reported as calibrated gas concentrations in ppm.
- **PMS5003:** Low-cost optical particulate estimates are affected by high humidity/fog and airflow conditions; they are not regulatory gravimetric monitors.
- **DHT22:** Requires ≥ 2 s between reads and protection from heat sources (including nearby MQ heaters) to prevent biased temperature readings.
- **AQI Integrity:** Official **CPCB National AQI** must **not** be calculated unless all applicable CPCB methodology, valid pollutant data, averaging periods, and data validity rules are satisfied — and **never** from MQ-135/MQ-2 raw ADC values.

---

## 8. Selection Rationale

The **PMS5003 + MQ-135 + MQ-2 (optional/secondary) + DHT22** set balances educational clarity, realistic software simulation, cost-effectiveness, documentation availability, and future ESP32 compatibility — without introducing unnecessary exotic components. Every known limitation is transparently bounded in the system architecture, simulation labels, and reporting rules.

---

## 9. Research References

### Primary Manufacturer & Authoritative Technical Sources

| Sensor | Source Organization | Document / Page Title | URL | Supported Specifications |
| --- | --- | --- | --- | --- |
| **PMS5003** | Plantower *(via AQMD evaluation / archived manual ref)* | *Plantower PMS5003 Data Manual (V2.3)* | https://www.aqmd.gov/ | 0–500 µg/m³ effective, ≥ 1000 µg/m³ max, 1 µg/m³ res, 5V DC (≤ 100 mA), 3.3V TTL UART (9600 bps, 8N1), counting efficiency, response time |
| **MQ-135** | Zhengzhou Winsen Electronics Technology | *MQ-135 Gas Sensor Datasheet / Technical Manual* | https://www.winsen-sensor.com/ | 10–1000 ppm (specified test gases), SnO₂, `V_H` 5.0V ± 0.1V, `R_H` 29 Ω ± 3 Ω, `P_H` ≤ 950 mW, `V_C` ≤ 24V DC, adjustable `R_L`, > 48 h preheat |
| **MQ-2** | Zhengzhou Winsen Electronics Technology | *MQ-2 Semiconductor Sensor for Flammable Gas / Smoke Datasheet* | https://www.winsen-sensor.com/ | 300–10,000 ppm (flammable gas), SnO₂, `V_H` 5.0V ± 0.1V, `R_H` 29–30 Ω ± 3 Ω, `P_H` ≤ 950 mW, `V_C` ≤ 24V DC, standard test env (20°C ± 2°C, 55% ± 5% RH) |
| **DHT22 (AM2302)** | Aosong / ASAIR | *AM2302 / DHT22 Technical Manual* | https://www.aosong.com/ | 0–80% RH normal working scope, up to 99.9% RH extended range, -40°C to +80°C, accuracy/stability notes |

### Secondary Distributor / Technical References

| Sensor | Source Organization | Document / Page Title | URL | Role |
| --- | --- | --- | --- | --- |
| **PMS5003** | Adafruit / Mouser / Alselectro | Product & datasheet summaries | https://www.adafruit.com/ , https://www.mouser.com/ , https://alselectro.in/ | Secondary cross-check |
| **MQ-2** | Pololu / Mouser / AllDatasheet | Technical summaries & datasheet mirrors | https://www.pololu.com/ , https://www.mouser.com/ , https://www.alldatasheet.com/ | Secondary cross-check |
| **DHT22 (AM2302)** | SparkFun / Adafruit / LCSC | *DHT22 (AM2302) Datasheet* summaries | https://www.sparkfun.com/ , https://www.adafruit.com/ , https://www.lcsc.com/ | Secondary cross-check (3.3–5.5V, ±0.5°C, ±2–5% RH, ≥ 2 s interval) |

> **Traceability Limitation:** Web search returned grounded domain redirect links rather than verified direct deep links to raw manufacturer PDFs (e.g., Plantower `plantower-pms5003-manual_v2-3.pdf`). No PDF URLs have been invented. Direct downloadable manufacturer PDFs should be verified and archived if physical procurement occurs in a future hardware phase.

---

## 10. Decisions Deferred to Later Tasks

- **Phase 2 – Task 3+:** Selecting exact ESP32 board variant, optional local indicators (OLED/LEDs/buzzer), power supply sizing details, and final Phase 2 audit (**Task 6**).
- **Phase 3:** Circuit wiring diagram, exact GPIO pin numbers, UART selection, and voltage divider resistor values.
- **Phase 4:** Exact JSON telemetry schema implementation, Python simulator modules, and future ESP32 firmware.
- **Phase 5:** Project-defined educational threshold values and CPCB National AQI eligibility checks.

---

## 11. Calibration Procedure & Future Hardware Register

*(Consolidated from `SENSOR_DATA_AND_CALIBRATION.md` — no CO₂ NDIR or barometric pressure sensors exist in this project.)*

- **Baseline / Zero Calibration:** Place sensors in a clean-air reference environment after warm-up (`> 48 h` initial burn-in for new/long-stored MQ sensors; brief stabilization after power interruption) and record `R0` / zero offset.
- **Span Correction:** `calibrated_value = (raw_engineering_value * scale_factor) + offset`
- **Signal Processing Plan (Future Hardware):** Raw capture → checksum/bounds/warm-up check → multisampling/median filter → unit conversion → temp/humidity compensation → quality tagging (`valid`, `warming_up`, `suspect`, `fault`, `simulated`).

| Date | Sensor ID | Parameter | Baseline / Reference | Offset | Scale Factor | Operator | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | — | — | — | — | Akash Das | Pending physical hardware integration |
