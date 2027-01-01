# Circuit Simulation and Verification Strategy

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 3 – Task 5 (Circuit Simulation & Verification Strategy)
- **Status:** READY FOR REVIEW (Strategy Documented; No Physical Tests Executed)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the practical simulation, verification, test-scenario, and future physical evidence strategy for the approved **ESP32-DevKitC V4 + PMS5003 + MQ-135 + MQ-2 + DHT22** circuit architecture.

> **Simulation-First Policy:** The **Python virtual sensor simulator** remains the **primary current data source** for backend, database, alert, dashboard, and report development. A circuit simulator does **not** replace it.

---

## 2. Circuit Simulation Tool Evaluation & Layered Strategy

### Tool Comparison

| Tool | Verified Support / Strengths | Limitations & Unverified Areas | Access / Licensing |
| --- | --- | --- | --- |
| **Wokwi** | Officially supports `ESP32-DevKitC V4`, virtual Wi-Fi, **`wokwi-dht22`** (`DHT22`), and **`wokwi-gas-sensor`** (`MQ-2` behavioral model) | **`MQ-135` and `PMS5003` are NOT natively built in** (require custom C/WASM chips). Does **not** reproduce real SnO₂ gas chemistry, laser-scattering physics, thermal drift, or real sensor calibration | Browser-based free tier (optional paid features) |
| **Proteus** | Useful for classic schematic capture and general analog/basic MCU simulation | Requires paid license; standard libraries do not reliably simulate full ESP32 Wi-Fi, PMS5003 optical scattering, or calibrated MQ gas chemistry | Commercial license required |
| **Analog / Circuit Calculators (e.g., SPICE / DC Divider Analysis)** | Useful for checking DC divider ratios, loading impedance, and power dissipation | Does not simulate ESP32 firmware, Wi-Fi, UART frames, or environmental sensors | Free tools available |

### Selected Practical Strategy (4-Layer Approach)

1. **Layer 1 — Conceptual Circuit & Electrical Review:** Completed in Phase 3 Tasks 1–4 (`ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md`, `ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md`, `SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md`, `COMPLETE_CIRCUIT_ARCHITECTURE.md`). *(Documented)*
2. **Layer 2 — Selective Controller / Peripheral Simulation (Optional):** Use **Wokwi** only for behavioral checks of supported parts (`ESP32-DevKitC V4`, `DHT22`, `MQ-2` logic/analog flow) when firmware testing begins later. *(Optional / Simulator-testable)*
3. **Layer 3 — Software-Level Virtual Sensor Simulation (Primary Current Mode):** Use the **Python virtual sensor simulator** (`HTTPX → FastAPI → SQLite → Streamlit + Plotly`) for full end-to-end validation of Scenarios A–E and injected faults. *(Planned for Phase 4+)*
4. **Layer 4 — Future Physical Bench Verification:** Execute full multimeter, power, thermal, UART, ADC, and calibration checks once real hardware is procured. *(Pending physical hardware)*

---

## 3. Future Physical Assembly Verification Checklist

> **Current Status:** All physical checks below are **`Pending physical hardware`** — none have been executed or passed.

### A. Board Verification
- [ ] Confirm exact ESP32 board/module identity (`ESP32-DevKitC V4` / `ESP32-WROOM-32E-N4` or verify clone revision)
- [ ] Confirm pinout (30-pin vs. 38-pin) and availability of `GPIO16`, `GPIO17`, `GPIO34`, `GPIO35`, `GPIO23`
- [ ] Verify USB programming bridge (`CP2102` vs. `CH340`) and enforce **mutually exclusive** power input (`Micro-USB` vs. `5V/GND` header vs. `3V3/GND` header)
- [ ] Confirm `UART0` (`GPIO1/3`) reserved for USB debug and `UART2` (`GPIO16/17`) free

### B. Power Verification
- [ ] Measure unloaded and loaded output of external regulated `5.0V DC ≥ 2.0 A` supply
- [ ] Measure aggregate current draw and sensor startup vs. steady-state current (MQ heaters, PMS5003 fan, ESP32 Wi-Fi)
- [ ] Check voltage drop along `5V` star branches and verify common `GND` continuity
- [ ] Check `AMS1117-3.3` regulator temperature and stability under sustained Wi-Fi load
- [ ] Inspect decoupling/bypass capacitor placement and wire gauge/routing

### C. Sensor Interface Verification
- [ ] Confirm PMS5003 cable pinout, `5V` power, `3.3V TTL` UART levels, and crossed `TXD→GPIO16` / `RXD←GPIO17` frame checksums
- [ ] Inspect MQ-135 and MQ-2 breakout schematics; measure unloaded and loaded `AO` voltages before connecting to `GPIO34`/`GPIO35`
- [ ] Confirm divider loading impact, verify conditioned voltage stays strictly within ESP32 `ADC_ATTEN_DB_11` range (`≤ 2.45 V` linear / `≤ 3.3 V` abs.), and check ADC reading stability
- [ ] Confirm DHT22 onboard pull-up presence (add **one** `5.1 kΩ` to `3.3V` only if missing), check `DATA ↔ GPIO23` communication, and enforce `≥ 2 s` sampling interval
- [ ] Observe MQ-135/MQ-2 initial preheating/burn-in (`≥ 48 h` for new/long-stored sensors) and stabilization after power loss

---

## 4. Simulation & Verification Test Scenarios

> **Fault Distinction:** Software-injected faults test validation/error handling in code, whereas electrical faults (e.g., over-voltage, brownout, wiring drop) require physical bench or circuit-level testing. MQ readings never identify a specific gas from generic analog values.

| ID | Scenario | Objective | Test Method | Expected Result | Pass / Fail Criteria | Evidence Required | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `T01` | **Normal Readings** | Verify baseline ingestion & display | Python simulator (Scenario A) | Valid low readings stored, `Normal` status, no alert | All fields match SQLite & UI; 0 false alerts | Simulator log, SQLite rows, dashboard screenshot | Software-testable |
| `T02` | **Moderate Particulate Pollution** | Verify PM warning threshold | Python simulator (Scenario B) | Elevated `pm2_5`/`pm10` triggers warning band | Alert created with rule/value/timestamp | Alert log + dashboard screenshot | Software-testable |
| `T03` | **High / Hazardous Particulate** | Verify high-priority classification | Python simulator (Scenario D) | Project-defined `Hazardous` warning logged *(not official AQI)* | Alert history & banner reflect high priority | Alert history + CSV/TXT export | Software-testable |
| `T04` | **Simulated Smoke / Gas Event** | Verify broad-response spike handling | Python simulator (Scenario C) or Wokwi `MQ-2` behavioral check | Sudden `mq135_signal`/`mq2_signal` spike triggers configured alert *(no specific gas ID claimed)* | Event clearly tagged `simulated`; alert logged | Console/Wokwi log + dashboard screenshot | Software-testable / Simulator-testable |
| `T05` | **Missing Sensor Reading** | Verify `null` → `NULL` handling | Software-injected `null` field | Stored as SQL `NULL`, exported empty/`N/A` | Never coerced to `0` | API response, SQLite row, CSV/TXT snippet | Software-testable |
| `T06` | **Invalid / Out-of-Range Reading** | Verify validation rejection | Software-injected `NaN`/negative/150% RH | Rejected (`400`/`422`) or quarantined per policy | Invalid record not inserted as `0` | HTTP response log + backend error log | Software-testable |
| `T07` | **UART Communication Failure** | Verify PMS5003 frame error handling | Software-injected missing PM fields / future physical disconnect | PM fields marked unavailable/`NULL`; node stays online | No crash; error logged | Log entry / future Serial Monitor log | Pending physical hardware |
| `T08` | **ADC Saturation / Over-Voltage** | Verify safe conditioning & bounds | Bench voltage check (future) + software-injected high value | Conditioned voltage stays `≤ 2.45 V` linear / `≤ 3.3 V` abs. | Measured `V_out` safe before GPIO hookup | Multimeter photo / bench log | Pending physical hardware |
| `T09` | **DHT22 Communication Failure** | Verify temp/humidity error handling | Software-injected `null` / Wokwi disconnect / future physical test | Temp/RH saved as `NULL`; warning logged | No `0 °C / 0 %RH` fabrication | Log entry / future Serial Monitor log | Pending physical hardware |
| `T10` | **Power Interruption / Restart** | Verify recovery & warm-up gating | Bench power-cycle (future) | ESP32 reboots cleanly; MQ stabilization flagged | No brownout loop; clean reconnect | Serial Monitor + restart log | Pending physical hardware |
| `T11` | **Wi-Fi / Network Interruption** | Verify retry & recovery | Stop FastAPI during sim / disconnect Wi-Fi (future) | Bounded timeout, retry/backoff, no crash | Recovers cleanly when backend returns | Simulator / backend / Serial Monitor logs | Software-testable / Pending physical hardware |

---

## 5. Physical Evidence Collection Plan (When Hardware Is Available)

Store real captured evidence under the existing repository structure (`assets/screenshots/`, `outputs/logs/`, `outputs/reports/`) — never fabricate mock evidence:

- Complete breadboard/circuit photographs (top and close-up wiring)
- ESP32 board/module label photo (`WROOM-32E`, pin count, bridge IC)
- Multimeter measurements (`5V` rail unloaded/loaded, current draw, MQ `AO` unconditioned vs. conditioned)
- ESP32 Serial Monitor logs (UART2 PMS5003 frames, DHT22 reads, Wi-Fi reconnects, startup/warm-up)
- Failure/anomaly logs and resolution notes in [DEBUGGING_AND_KNOWN_ISSUES.md](DEBUGGING_AND_KNOWN_ISSUES.md)

---

## 6. Official Technical References

| Tool / Topic | Organization / Document Title | URL | Coverage |
| --- | --- | --- | --- |
| **Wokwi ESP32** | Wokwi — *ESP32 Simulation Documentation* | https://docs.wokwi.com/ | Official `ESP32-DevKitC V4`, Wi-Fi (`Wokwi-GUEST`), Arduino support |
| **Wokwi DHT22** | Wokwi — *`wokwi-dht22` Part Reference* | https://docs.wokwi.com/ | Built-in DHT22 digital temperature/humidity part |
| **Wokwi MQ-2** | Wokwi — *`wokwi-gas-sensor` Part Reference* | https://docs.wokwi.com/ | Built-in MQ-2 behavioral part (non-chemical approximation) |
| **Circuit Architecture** | Internal — [COMPLETE_CIRCUIT_ARCHITECTURE.md](COMPLETE_CIRCUIT_ARCHITECTURE.md) | Relative link | Approved pins, power rails, conditional dividers |
