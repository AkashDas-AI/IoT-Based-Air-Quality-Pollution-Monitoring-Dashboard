# Sensor Power Supply and Electrical Connections

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 3 – Task 3 (Power Architecture & Electrical Connection Design)
- **Status:** READY FOR REVIEW (Conceptual Design Only; Not Physically Assembled or Tested)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the power-supply architecture, estimated current budget, ground/distribution rules, MQ analog signal conditioning, and DHT22 data-line electrical requirements for the approved future hardware baseline:

- **Board:** Espressif **ESP32-DevKitC V4** (`ESP32-WROOM-32E-N4`, 4 MB Flash)
- **Sensors & Approved Pin Mapping:** `PMS5003` (`GPIO16` RX / `GPIO17` TX), `MQ-135` (`GPIO34` `ADC1_CH6`), `MQ-2` (`GPIO35` `ADC1_CH7`), `DHT22` (`GPIO23`)

> **Important:** The project remains **simulation-first**. This design is future-ready documentation only — no physical assembly or hardware testing has been performed. Values are explicitly labeled as **Manufacturer Spec**, **Typical**, **Estimated / Assumption**, or **Pending Module Verification**.

---

## 2. Recommended Power Architecture & Justification

### Recommended Arrangement
- **Primary Source:** **External regulated `5.0V DC` supply rated at `≥ 2.0 A`** feeding two branches from a shared 5V distribution rail:
  1. **ESP32-DevKitC V4 `5V` input** (with onboard `AMS1117-3.3` regulator supplying ESP32 + `DHT22`).
  2. **Direct `5V` sensor rail** supplying `PMS5003`, `MQ-135`, and `MQ-2` (keeping high heater/fan current **off** the ESP32 board traces).
- **`3.3V` Rail:** Use DevKitC V4's onboard `3.3V` rail **only** for low-current `3.3V` loads (`DHT22`: ≤ 2.5 mA). A separate external 3.3V regulator is **not** required for the baseline four-sensor set.
- **Why Not USB Alone?** Standard PC USB ports (500 mA nominal on USB 2.0) and ESP32 board traces cannot safely guarantee stable power for simultaneous Wi-Fi RF peaks + two MQ heaters + PMS5003 fan.

---

## 3. Current Budget Calculation

| Component | Rail | Current Value | Category / Source | Budgeted (mA) |
| --- | --- | --- | --- | --- |
| **ESP32-DevKitC V4 (`WROOM-32E`)** | 5V → 3.3V onboard | ≥ 500 mA recommended external `VDD33` capacity | Manufacturer Spec (Espressif) | `500` |
| **PMS5003** | 5.0V DC | ≤ 100 mA active (≤ 200 µA standby) | Manufacturer Spec (Plantower) | `100` |
| **MQ-135 Heater** | 5.0V DC | ≤ 950 mW / 5.0V = **190 mA max** | Manufacturer Spec (Winsen) | `190` |
| **MQ-135 Breakout Circuitry (LED/comp.)** | 5.0V DC | ~20 mA allowance *(varies by vendor)* | Estimated / Assumption | `20` |
| **MQ-2 Heater** | 5.0V DC | ≤ 950 mW / 5.0V = **190 mA max** | Manufacturer Spec (Winsen) | `190` |
| **MQ-2 Breakout Circuitry (LED/comp.)** | 5.0V DC | ~20 mA allowance *(varies by vendor)* | Estimated / Assumption | `20` |
| **DHT22 (AM2302)** | 3.3V DC | 1.0–2.5 mA active (40–50 µA standby) | Manufacturer Spec (Aosong) | `3` |
| **Combined Estimated Peak Load** | — | — | **Sum** | **`1,023 mA (~1.02 A)`** |
| **Recommended Supply (≥ 2× margin / ≥ 25–30% headroom)** | **5.0V DC** | **Regulated `5.0V DC, ≥ 2.0 A`** | Design Recommendation | **`2,000 mA`** |

> **Uncertainty Note:** Third-party MQ breakout boards vary in onboard LEDs, comparators, and potentiometers. Verify actual current draw with a multimeter during future hardware commissioning. Note also that the ESP32 onboard `AMS1117-3.3` drops `5V → 3.3V` linearly (thermal dissipation increases if heavy 3.3V loads are added).

---

## 4. Power, Ground, and Wiring Rules

- **Supply Voltage ≠ Signal Voltage:** Powering a sensor at **5V** does **not** mean its signal pin is ESP32-safe. ESP32 GPIOs are strictly **3.3V logic and NOT 5V tolerant**.
- **Common Ground (`GND`):** Connect the external 5V supply `GND`, ESP32 `GND`, `PMS5003` `GND`, `MQ-135` `GND`, `MQ-2` `GND`, and `DHT22` `GND` to a single low-impedance common ground node.
- **Star Power Routing:** Branch `PMS5003`, `MQ-135`, and `MQ-2` 5V power directly from the regulated 5V rail (not daisy-chained through the ESP32 board) to reduce voltage drop and noise coupling.
- **Local Decoupling (Recommended):** Place bulk electrolytic decoupling (e.g., 100–470 µF rated ≥ 10V) across the 5V rail near the sensor loads and small ceramic bypass capacitors (0.1 µF) near sensor/ESP32 power pins to absorb fan/Wi-Fi transients. *(Exact part values verified during physical build.)*

---

## 5. MQ-135 and MQ-2 Analog Signal Conditioning

> **Mandatory Safety Rule:** **Do NOT connect MQ-135 or MQ-2 analog outputs (`AO`) directly to ESP32 `GPIO34` / `GPIO35`** until the actual breakout module schematic is inspected and maximum output voltage is measured.

### Why Conditioning Is Required
- **ESP32 Absolute Limit:** GPIO logic is **3.3V max** (not 5V tolerant).
- **ESP32 Accurate Linear ADC Range (`ADC_ATTEN_DB_11`):** Espressif documents **`150 mV – 2,450 mV` (`2.45 V`)** as the recommended measurable range (voltages above ~2.45 V flatten out and lose linearity).
- **Module Variance:** Bare MQ sensing elements use an external `R_L` resistor, whereas third-party breakout modules add potentiometers, indicator LEDs, and comparator ICs (`LM393`). Output voltage ranges differ between vendors.

### Proposed Conditional Voltage Divider (Reference Calculation for `V_in(max) = 5.0 V`)

If physical verification confirms a module's `AO` can swing up to **`5.0 V`**:

- Choose **`R1 = 10 kΩ`** (±1%, top: `AO → ADC node`) and **`R2 = 8.2 kΩ`** (±1%, bottom: `ADC node → GND`).
- Divider ratio:
  $$k = \frac{R_2}{R_1 + R_2} = \frac{8.2}{10 + 8.2} = 0.4505$$
- **Nominal at `V_in = 5.00 V`:** $V_{\text{out}} = 5.00 \times 0.4505 = \mathbf{2.25\text{ V}}$ *(below `2.45 V` linear limit and well below `3.3 V` GPIO limit)*
- **With +5% Supply (`V_in = 5.25 V`):** $V_{\text{out}} = 5.25 \times 0.4505 = \mathbf{2.37\text{ V}}$ *(still below `2.45 V`)*
- **Worst-Case ±1% Resistors at `5.25 V`:** $V_{\text{out}} = 5.25 \times \frac{8.282}{9.9 + 8.282} = \mathbf{2.39\text{ V}}$ *(still safely below `2.45 V`)*
- **Loading Current at `5.00 V`:** $I = \frac{5.00}{18.2\text{ k}\Omega} \approx \mathbf{0.27\text{ mA}}$ *(negligible load for typical breakout outputs; verify impedance against exact schematic)*
- **Optional Filtering / Protection:** A small ceramic filter capacitor (e.g., 100 nF) from ADC node to `GND` can reduce high-frequency switching noise. Confirm final values during hardware bench testing.

> **Pending Module Verification:** Because exact MQ breakout schematics are unknown prior to procurement, **`R1 = 10 kΩ / R2 = 8.2 kΩ` is a reference design for a 0–5V `AO` only**. If a module outputs a lower maximum voltage (e.g., 3.3V max), adjust the divider ratio accordingly. **Never** report raw ADC counts or uncalibrated MQ signals as ppm, CO₂, or official AQI.

---

## 6. DHT22 Data-Line Electrical Requirements (`GPIO23`)

- **Supply:** **`3.3V DC`** from DevKitC V4 onboard `3V3` rail (guarantees 3.3V-safe bidirectional signaling on `GPIO23`).
- **Pull-Up Resistor:** Aosong recommends a **`5.1 kΩ`** pull-up resistor between `DATA` and `3.3V` (commonly `4.7 kΩ–5.1 kΩ`; `10 kΩ` may work on short leads but can cause slow rise times/`NaN` errors on longer wires).
- **Bare Sensor vs. Breakout Module:**
  - **Bare 4-pin DHT22:** Add one external **`5.1 kΩ`** pull-up resistor from `DATA` to `3.3V`.
  - **3-pin breakout module:** Many include an onboard pull-up resistor — **inspect/measure the PCB before adding an external resistor** to avoid creating an unintended low parallel resistance.
- **Timing:** Wait **`≥ 1 s`** after power-up before first read; enforce **`≥ 2 s`** minimum sampling interval to prevent self-heating and errors.

---

## 7. Power and Electrical Connection Table

| Component | Supply Rail | Expected Current | Signal Voltage | Ground Connection | Conditioning / Protection | Status / Notes |
| --- | --- | --- | --- | --- | --- | --- |
| **ESP32-DevKitC V4** | `5.0V DC` (or USB) → onboard `3.3V` | ≥ 500 mA `VDD33` capacity | `3.3V` GPIO | Common `GND` | Local bypass caps; no 5V on GPIO | Mfr spec (Espressif) |
| **PMS5003** | `5.0V DC` (ext. rail) | ≤ 100 mA active | `3.3V TTL` UART | Common `GND` | Direct `TXD→GPIO16`, `RXD←GPIO17` | Mfr spec (Plantower); verify pinout |
| **MQ-135** | `5.0V DC` (ext. rail) | ≤ 190 mA heater + ~20 mA est. | **Varies — verify!** | Common `GND` | Conditional divider (`10 kΩ / 8.2 kΩ` ref for 5V `AO`) → `GPIO34` (`ADC1_CH6`) | **Pending module verification** |
| **MQ-2** | `5.0V DC` (ext. rail) | ≤ 190 mA heater + ~20 mA est. | **Varies — verify!** | Common `GND` | Conditional divider (`10 kΩ / 8.2 kΩ` ref for 5V `AO`) → `GPIO35` (`ADC1_CH7`) | **Pending module verification** |
| **DHT22 (AM2302)** | `3.3V DC` (DevKitC) | 1.0–2.5 mA active | `3.3V` single-bus | Common `GND` | One `5.1 kΩ` pull-up to `3.3V` (check if onboard) ↔ `GPIO23` | Mfr spec (Aosong); ≥ 2 s interval |

---

## 8. Conceptual Power Distribution Diagram

> Conceptual design only — **not** a physically assembled or tested circuit.

```mermaid
flowchart LR
    PSU["External Regulated 5V DC Supply (>= 2.0 A)"]
    RAIL5["5V Sensor Power Rail (Star Branch)"]
    GND["Common Ground (GND)"]

    ESP["ESP32-DevKitC V4 (WROOM-32E-N4)"]
    REG33["Onboard 3.3V Rail (AMS1117-3.3)"]

    PMS["PMS5003 (PM1.0/2.5/10)"]
    MQ135["MQ-135 Module"]
    MQ2["MQ-2 Module"]
    DHT["DHT22 (Temp/RH)"]

    DIV1["Conditional Divider\n(Ref: 10k / 8.2k)"]
    DIV2["Conditional Divider\n(Ref: 10k / 8.2k)"]
    PU["5.1k Pull-Up\n(if not onboard)"]

    PSU -->|"5V"| ESP
    PSU -->|"5V"| RAIL5
    RAIL5 -->|"5V <=100mA"| PMS
    RAIL5 -->|"5V <=210mA"| MQ135
    RAIL5 -->|"5V <=210mA"| MQ2

    ESP --> REG33
    REG33 -->|"3.3V <=2.5mA"| DHT
    REG33 --> PU

    PMS -->|"TXD (3.3V TTL) -> GPIO16"| ESP
    ESP -->|"GPIO17 -> RXD (3.3V TTL)"| PMS
    MQ135 -->|"AO (verify Vmax)"| DIV1 -->|"<=2.39V -> GPIO34 (ADC1_CH6)"| ESP
    MQ2 -->|"AO (verify Vmax)"| DIV2 -->|"<=2.39V -> GPIO35 (ADC1_CH7)"| ESP
    DHT <-->|"DATA <-> GPIO23"| ESP
    PU --- DHT

    PSU --- GND
    ESP --- GND
    PMS --- GND
    MQ135 --- GND
    MQ2 --- GND
    DHT --- GND
    DIV1 --- GND
    DIV2 --- GND
```

---

## 9. Technical References

| Topic | Organization / Document Title | URL | Scope Supported |
| --- | --- | --- | --- |
| **ESP32 ADC Attenuation & Range** | Espressif Systems — *ESP-IDF Programming Guide (ADC)* | https://docs.espressif.com/ | `ADC_ATTEN_DB_11` accurate range `150–2,450 mV` |
| **ESP32-DevKitC V4 & Regulator** | Espressif Systems — *ESP32-DevKitC V4 User Guide* | https://docs.espressif.com/ | AMS1117 3.3V regulator, 5V input, header layout |
| **ESP32-WROOM-32E Power** | Espressif Systems — *ESP32-WROOM-32E Datasheet* | https://www.espressif.com/ | `VDD33` 3.0–3.6V, `I_VDD` ≥ 500 mA |
| **PMS5003 Specs** | Plantower *(via AQMD manual ref)* — *PMS5003 Data Manual V2.3* | https://www.aqmd.gov/ | 5V DC, ≤ 100 mA active, 3.3V TTL UART |
| **MQ-135 & MQ-2 Heaters** | Zhengzhou Winsen Electronics — *MQ-135 & MQ-2 Datasheets* | https://www.winsen-sensor.com/ | `V_H` 5.0V ± 0.1V, `P_H` ≤ 950 mW, adjustable `R_L` |
| **DHT22 Current & Pull-Up** | Aosong / ASAIR *(via Seeed / Mouser / Reichelt)* — *DHT22/AM2302 Datasheet* | https://www.seeedstudio.com/ , https://www.mouser.com/ | 1–2.5 mA active, 40–50 µA standby, `5.1 kΩ` pull-up |

> *Traceability Note:* Search returned grounded domain redirects rather than raw downloadable PDF links; no PDF URLs have been invented.
