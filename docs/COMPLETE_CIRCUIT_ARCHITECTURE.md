# Complete Circuit Architecture

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 3 – Task 4 (Consolidated Future Physical Circuit Architecture)
- **Status:** READY FOR REVIEW (Proposed Future Design — Not Physically Assembled or Tested)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document consolidates the approved Phase 3 hardware decisions into one internally consistent, future-ready circuit architecture:

- **Board:** [ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md](ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md) — `ESP32-DevKitC V4` (`ESP32-WROOM-32E-N4`, 4 MB Flash)
- **GPIO Mapping:** [ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md](ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md) — `GPIO16`, `GPIO17`, `GPIO34`, `GPIO35`, `GPIO23`
- **Power & Conditioning:** [SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md](SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md) — `5.0V DC ≥ 2.0 A` regulated supply, conditional MQ dividers, DHT22 `5.1 kΩ` pull-up
- **Sensor Specs:** [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md) — `PMS5003`, `MQ-135`, `MQ-2`, `DHT22 (AM2302)`

> **Simulation-First Distinction:** The project currently runs in **simulation-first software mode**. The ESP32 is **not** connected to the software backend, and this document represents a **proposed future physical circuit** pending bench verification.

---

## 2. Approved GPIO & Peripheral Mapping

| Component | Sensor Pin / Signal | ESP32 GPIO | Interface | Direction | Supply / Logic | Status |
| --- | --- | --- | --- | --- | --- | --- |
| **PMS5003** | `TXD` | `GPIO16` | `UART2` RX (`U2RXD`) | Sensor → ESP32 | `5V` VCC / `3.3V TTL` | Proposed |
| **PMS5003** | `RXD` | `GPIO17` | `UART2` TX (`U2TXD`) | ESP32 → Sensor | `5V` VCC / `3.3V TTL` | Proposed |
| **MQ-135** | `AO` *(conditioned)* | `GPIO34` | `ADC1_CH6` | Sensor → ESP32 | `5V` VCC / verified & conditioned | Proposed |
| **MQ-2** | `AO` *(conditioned)* | `GPIO35` | `ADC1_CH7` | Sensor → ESP32 | `5V` VCC / verified & conditioned | Proposed |
| **DHT22** | `DATA` | `GPIO23` | Digital single-bus | Bidirectional | `3.3V` VCC / `3.3V` logic | Proposed |

- **Reserved:** `GPIO1/GPIO3` (`UART0` USB programming/debug), `GPIO6–GPIO11` (internal SPI flash; do **not** use default `UART1` pins `GPIO9/GPIO10`).
- **Avoided for Initial Allocation:** Strapping pins (`GPIO0, 2, 5, 12, 15`); all `ADC2` pins for analog reads (Wi-Fi conflict).
- **Available for Future Expansion:** `GPIO21/22` (I2C OLED), `GPIO32/33/36/39` (spare `ADC1`/input), `GPIO18/19/25/26/27` (spare digital).

---

## 3. Consolidated Power Architecture

- **External Regulated Supply:** **`5.0V DC, ≥ 2.0 A`** (conservative sizing basis: `1,023 mA` mixed allowance/mfr max/est. overhead — not a verified measured peak load).
- **Star-Branched `5V` Sensor Rail:** Separate `5V` branches to `PMS5003`, `MQ-135`, and `MQ-2` (keeps high fan/heater currents off ESP32 PCB traces).
- **`3.3V` Rail:** DevKitC V4 onboard `AMS1117-3.3` powers ESP32 + `DHT22` (`≤ 2.5 mA`). Thermal dissipation follows `P = (V_in - V_out) × I` (bench verification required).
- **Common Ground:** Single shared `GND` across external supply, ESP32, all four sensors, and signal conditioning networks.
- **DevKitC V4 Mutually Exclusive Power Rule:** Apply power via **one and only one** option at a time — **Micro-USB**, **`5V/GND` header**, or **`3V3/GND` header**. Disconnect external `5V` from the `5V` header before plugging in Micro-USB for flashing/Serial Monitor.

---

## 4. MQ Analog Conditioning & DHT22 Data-Line Summary

- **MQ-135 (`GPIO34`) & MQ-2 (`GPIO35`):** Never connect `AO` directly to ESP32 until module schematic and max output voltage are verified. Reference divider **`R1 = 10 kΩ` (top, `AO → ADC node`) / `R2 = 8.2 kΩ` (bottom, `ADC node → GND`)** is **conditional** for a verified `0–5 V` output (`V_out = 2.25 V` nominal / `2.39 V` worst-case at `5.25 V`, ±1% — below Espressif's `2.45 V` `ADC_ATTEN_DB_11` linear limit and `3.3 V` GPIO limit). Because divider input impedance is **`18.2 kΩ`**, high-impedance passive `R_L` outputs may require an alternative divider or **unity-gain rail-to-rail op-amp buffer**.
- **DHT22 (`GPIO23`):** `VCC → 3.3V`, `GND → common GND`, `DATA ↔ GPIO23`, with **one** **`5.1 kΩ`** pull-up resistor to `3.3V` if not already onboard the breakout module. Enforce `≥ 1 s` boot delay and `≥ 2 s` sampling interval.

---

## 5. Circuit Architecture Diagrams

> **Diagram Limitation Note:** Mermaid diagrams below represent the logical **system, power, and signal architecture** — not a full EDA/PCB schematic with physical footprints, copper widths, or component tolerances.

### A. Complete System Connection Diagram

```mermaid
flowchart TB
    PSU["External Regulated 5V DC (>= 2.0 A)"]
    RAIL5["5V Sensor Rail (Star-Branched)"]
    GND["Common Ground (GND)"]
    ESP["ESP32-DevKitC V4\n(ESP32-WROOM-32E-N4)"]
    R33["Onboard 3.3V Rail\n(AMS1117-3.3)"]

    PMS["PMS5003\n(PM1.0 / PM2.5 / PM10)"]
    MQ135["MQ-135 Module\n(Broad-Response Gas)"]
    MQ2["MQ-2 Module\n(Broad-Response Smoke/Gas)"]
    DHT["DHT22 / AM2302\n(Temp / %RH)"]

    C1["Conditional Conditioning\nRef: 10k / 8.2k (verify Vmax)"]
    C2["Conditional Conditioning\nRef: 10k / 8.2k (verify Vmax)"]
    PU["5.1k Pull-Up\n(if not onboard)"]

    PSU -->|"5V (only when USB unplugged)"| ESP
    PSU --> RAIL5
    RAIL5 --> PMS
    RAIL5 --> MQ135
    RAIL5 --> MQ2

    ESP --> R33
    R33 --> DHT
    R33 --> PU

    PMS -->|"TXD (3.3V TTL) -> GPIO16"| ESP
    ESP -->|"GPIO17 -> RXD (3.3V TTL)"| PMS
    MQ135 -->|"AO (verify)"| C1 -->|"ADC1_CH6 -> GPIO34"| ESP
    MQ2 -->|"AO (verify)"| C2 -->|"ADC1_CH7 -> GPIO35"| ESP
    DHT <-->|"DATA <-> GPIO23"| ESP
    PU --- DHT

    PSU --- GND
    ESP --- GND
    PMS --- GND
    MQ135 --- GND
    MQ2 --- GND
    DHT --- GND
    C1 --- GND
    C2 --- GND
```

### B. Power Distribution Diagram

```mermaid
flowchart LR
    PSU["External Regulated 5V DC (>= 2.0 A)"] -->|"5V Header (no USB)"| ESP["ESP32-DevKitC V4"]
    PSU -->|"Star Branch 1"| PMS["PMS5003 (<= 100 mA)"]
    PSU -->|"Star Branch 2"| MQ135["MQ-135 (<= 190 mA + est.)"]
    PSU -->|"Star Branch 3"| MQ2["MQ-2 (<= 190 mA + est.)"]
    ESP -->|"AMS1117-3.3"| DHT["DHT22 (<= 2.5 mA)"]
    PSU --- GND["Common Ground Bus (GND)"]
    ESP --- GND
    PMS --- GND
    MQ135 --- GND
    MQ2 --- GND
    DHT --- GND
```

### C. Signal-Interface Diagram

```mermaid
flowchart LR
    subgraph Sensors["Sensor Signals"]
        PT["PMS5003 TXD / RXD\n(3.3V TTL UART, 9600 8N1)"]
        M1["MQ-135 AO\n(0-5V? Verify!)"]
        M2["MQ-2 AO\n(0-5V? Verify!)"]
        DT["DHT22 DATA\n(Single-Bus, 3.3V)"]
    end

    subgraph Cond["Conditioning / Pull-Up"]
        D1["Conditional Divider / Buffer\n(Ref: 10k top / 8.2k bottom)"]
        D2["Conditional Divider / Buffer\n(Ref: 10k top / 8.2k bottom)"]
        PU["Single 5.1k Pull-Up to 3.3V\n(verify onboard first)"]
    end

    subgraph MCU["ESP32-DevKitC V4 Peripherals"]
        U2["UART2: GPIO16 (RX) / GPIO17 (TX)"]
        A6["ADC1_CH6: GPIO34 (Input-Only)"]
        A7["ADC1_CH7: GPIO35 (Input-Only)"]
        G23["Digital GPIO23 (Bidirectional)"]
    end

    PT <--> U2
    M1 --> D1 --> A6
    M2 --> D2 --> A7
    DT <--> G23
    PU --- G23
```

---

## 6. Complete Connection Table

| Component | Supply Pin | Ground Pin | Signal Pin | ESP32 Destination | Voltage / Logic | Interface | Conditioning / Protection | Verification Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **ESP32-DevKitC V4** | `5V` header *(or USB, never both)* | `GND` | `UART0` (USB) | Internal bridge | `5V` in / `3.3V` logic | USB-UART | Local bypass caps; mutually exclusive inputs | Mfr spec (Espressif) |
| **PMS5003** | `VCC` → `5V` rail | `GND` | `TXD` | `GPIO16` (`U2RXD`) | `5V` VCC / `3.3V TTL` | `UART2` RX | Direct crossed UART | Mfr spec; verify cable pinout |
| **PMS5003** | `VCC` → `5V` rail | `GND` | `RXD` | `GPIO17` (`U2TXD`) | `5V` VCC / `3.3V TTL` | `UART2` TX | Direct crossed UART | Mfr spec; verify cable pinout |
| **MQ-135** | `VCC` → `5V` rail | `GND` | `AO` | `GPIO34` (`ADC1_CH6`) | `5V` VCC / `AO` varies | Analog `ADC1` | Conditional `10k/8.2k` or buffer | **Pending module verification** |
| **MQ-2** | `VCC` → `5V` rail | `GND` | `AO` | `GPIO35` (`ADC1_CH7`) | `5V` VCC / `AO` varies | Analog `ADC1` | Conditional `10k/8.2k` or buffer | **Pending module verification** |
| **DHT22 (AM2302)** | `VCC` → `3V3` rail | `GND` | `DATA` | `GPIO23` | `3.3V` VCC / `3.3V` logic | Digital single-bus | Single `5.1 kΩ` pull-up to `3.3V` | Mfr spec; verify onboard pull-up |

---

## 7. Safety and Implementation Checklist

- [ ] Never apply `5V` to any ESP32 GPIO or ADC pin (`3.3V` logic only, not `5V` tolerant).
- [ ] Verify exact MQ-135 and MQ-2 breakout schematics and measure unloaded vs. loaded `AO` voltages before connecting to `GPIO34`/`GPIO35`.
- [ ] Keep analog gas sensors on **ADC1** only (never **ADC2** while Wi-Fi is enabled).
- [ ] Verify PMS5003 cable pinout and crossed UART direction (`TXD→GPIO16`, `RXD←GPIO17`).
- [ ] Maintain one shared low-impedance `GND` and star-branched `5V` power routing.
- [ ] Size external regulated `5V` supply (`≥ 2.0 A`) for Wi-Fi peaks + PMS5003 fan + MQ heaters.
- [ ] Place decoupling/bypass caps (`100–470 µF` bulk on `5V` rail; `0.1 µF` local) during physical build.
- [ ] Verify third-party DevKit clone pin count (30-pin vs. 38-pin) and USB-UART chip (`CP2102` vs. `CH340`).
- [ ] Never apply Micro-USB power and `5V` header power to DevKitC V4 simultaneously.
- [ ] Never report raw MQ ADC counts as calibrated ppm, CO₂ concentration, or official AQI.

---

## 8. Cross-References & Pending Physical Verification

- [ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md](ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md)
- [ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md](ESP32_GPIO_AND_SENSOR_PIN_MAPPING.md)
- [SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md](SENSOR_POWER_SUPPLY_AND_ELECTRICAL_CONNECTIONS.md)
- [SELECTED_SENSORS_AND_SPECIFICATIONS.md](SELECTED_SENSORS_AND_SPECIFICATIONS.md)
- *Deferred:* Circuit simulation and verification strategy (**Phase 3 – Task 5**), final Phase 3 audit, PCB/EDA schematic capture, and physical bench commissioning.
