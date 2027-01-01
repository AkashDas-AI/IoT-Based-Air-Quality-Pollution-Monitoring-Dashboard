# ESP32 Board Selection and Hardware Requirements

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 3 – Task 1 (ESP32 Board Selection & Hardware Requirements)
- **Status:** READY FOR REVIEW (Deferred Hardware Baseline; No GPIO/Circuit Design Yet)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document selects and specifies the baseline **ESP32 development board** and minimum hardware requirements for future physical integration with the approved four-sensor set (`PMS5003`, `MQ-135`, `MQ-2`, `DHT22`).

- **In Scope:** Candidate board evaluation, selected exact variant, chip/module vs. development-board specs, sensor interface requirements, electrical/power considerations, expansion capacity, limitations/risks, and Espressif references.
- **Out of Scope:** Final GPIO pin assignments, resistor values, regulator selection, wiring diagrams, circuit simulation (**later Phase 3 tasks**), ESP32 firmware, and Arduino IDE installation.

---

## 2. Hardware Operating Assumptions

- **Simulation-First Active Mode:** Physical hardware is currently unavailable and is **not** required for software implementation or testing.
- **Deferred Hardware Role:** The selected ESP32 board is the planned future physical node transmitting standardized JSON payloads over local 2.4 GHz Wi-Fi / HTTP REST to the exact same FastAPI backend (`source_type: "esp32"`).
- **Phase 2 Decisions Preserved:** `PMS5003` (UART), `MQ-135` (analog broad-response), `MQ-2` (analog broad-response smoke/gas), and `DHT22` (digital single-bus).

---

## 3. ESP32 Candidate Evaluation

| Criterion | **ESP32-DevKitC V4 (`ESP32-WROOM-32E`, 4 MB)** *(Primary Candidate)* | **ESP32-S3-DevKitC-1 (`ESP32-S3-WROOM-1`)** *(Modern Alternative)* |
| --- | --- | --- |
| **Core SoC / CPU** | `ESP32-D0WD-V3` dual-core Xtensa 32-bit LX6 (up to 240 MHz) | `ESP32-S3` dual-core Xtensa LX7 (up to 240 MHz) |
| **Wi-Fi** | 2.4 GHz Wi-Fi (802.11 b/g/n) | 2.4 GHz Wi-Fi (802.11 b/g/n) |
| **Flash (Board Variant)** | Standard **4 MB** Quad SPI Flash (`-N4`; 8/16 MB variants exist) | Commonly 8 MB / 16 MB variants (order-code dependent) |
| **UART Interfaces (Chip)** | 3 independent UARTs (`UART0`, `UART1`, `UART2`) | 3 independent UARTs (`UART0`, `UART1`, `UART2`) |
| **ADC (Chip)** | Two 12-bit SAR ADCs (18 channels total: **ADC1** = 8 ch, **ADC2** = 10 ch) | Two 12-bit SAR ADCs (20 channels total) |
| **Logic Voltage** | **3.3V** (not 5V tolerant) | **3.3V** (not 5V tolerant) |
| **USB Interface (Board)** | Single Micro-USB via USB-to-UART bridge (e.g., CP2102N, up to 3 Mbps) | Dual Micro-USB: UART bridge + native USB 1.1 OTG / JTAG |
| **Arduino Framework** | Mature, widely documented, broadest tutorial/library coverage | Supported; newer ecosystem and higher unit cost in some markets |
| **Suitability for This Project** | **Best fit** — lowest complexity, mature docs, exact match for 4 sensors | Strong alternative if native USB debugging or more flash is needed |

> **Why Legacy `ESP32-WROOM-32` Was Not Preferred Over `32E`:** The `-32E` module uses the updated `ESP32-D0WD-V3` silicon revision documented by Espressif as the current official module on **ESP32-DevKitC V4**.

---

## 4. Selected Board Specification

**Selected Baseline Board:** **Espressif ESP32-DevKitC V4** with **`ESP32-WROOM-32E-N4` (4 MB Flash)** module.

### A. Chip / Module-Level Specifications (`ESP32-WROOM-32E` / `ESP32-D0WD-V3`)
- **Processor:** Dual-core Xtensa 32-bit LX6, up to 240 MHz.
- **Wireless:** 2.4 GHz Wi-Fi (802.11 b/g/n) + Bluetooth.
- **Recommended Operating Supply (`VDD33`):** **3.0 V min / 3.3 V typ / 3.6 V max**.
- **Recommended External 3.3V Supply Capacity (`I_VDD`):** **≥ 500 mA** (for peak RF transmit stability).
- **Peripherals:** 3 × UART (`UART0–2`), two 12-bit SAR ADCs (**ADC1**: 8 channels independent of Wi-Fi; **ADC2**: 10 channels shared with Wi-Fi driver), flexible digital GPIOs, I2C/SPI support.
- **Flash:** 4 MB Quad SPI Flash integrated on module (`-N4`).

### B. Development-Board Features (`ESP32-DevKitC V4`)
- **USB-to-UART Bridge:** On-board bridge (such as CP2102N, up to 3 Mbps) wired to `UART0` for flashing and Serial Monitor output.
- **USB Port:** Micro-USB connector for 5V development power, programming, and debugging.
- **Headers:** Standard breadboard-friendly breakout headers exposing module GPIOs, `3V3`, `5V`, and `GND`.
- **On-Board Controls:** EN (reset) and Boot buttons, power LED, and 3.3V voltage regulator.

### Selection Rationale, Advantages & Limitations
- **Advantages:** Official Espressif reference board, mature Arduino/PlatformIO support, low cost, abundant peripherals, clean separation of `UART0` (USB debug) from a spare hardware UART for `PMS5003`, and 8 Wi-Fi-safe `ADC1` channels.
- **Limitations:** Single USB-UART bridge (no native USB OTG/JTAG), **3.3V non-5V-tolerant GPIO**, known ESP32 ADC non-linearity near rail extremes, and Micro-USB port (no USB-C on official V4).
- **Alternative Candidate:** **`ESP32-S3-DevKitC-1`** if future expansion requires native USB debugging, extra flash/PSRAM, or more I/O.

---

## 5. Sensor Interface Compatibility (Minimum Requirements)

| Sensor | Required Interface | ESP32-DevKitC V4 Capability | Compatibility Notes *(No Final Pins Assigned)* |
| --- | --- | --- | --- |
| **PMS5003** | UART (9600 bps, 8N1, 3.3V TTL) | Spare hardware UART (`UART1` or `UART2`, leaving `UART0` for USB debug) | Compatible logic level on TX/RX; requires **5V** sensor supply |
| **MQ-135** | Analog voltage input | 1 × **ADC1** channel (12-bit SAR) | **Must use ADC1** (ADC2 conflicts with Wi-Fi); verify/condition output voltage |
| **MQ-2** | Analog voltage input | 1 × **ADC1** channel (12-bit SAR) | **Must use ADC1** (ADC2 conflicts with Wi-Fi); verify/condition output voltage |
| **DHT22** | Digital single-bus | 1 × 3.3V digital GPIO | Native 3.3V safe when DHT22 powered at 3.3V; respect ≥ 2 s read interval |

**Simultaneous Support Check:** 1 spare hardware UART + 2 `ADC1` channels + 1 digital GPIO are all simultaneously available with room left for future expansion.

---

## 6. Electrical and Power Requirements

- **3.3V Logic Limitation:** ESP32 GPIO operates strictly at **3.3V logic** and is **NOT 5V tolerant**.
- **Sensor Supply Requirements:**
  - `PMS5003`: **5.0V DC** (4.5–5.5V), active current **≤ 100 mA** (fan & laser).
  - `MQ-135`: **5.0V ± 0.1V** heater, **≤ 950 mW** (~170 mA typical at 5V).
  - `MQ-2`: **5.0V ± 0.1V** heater, **≤ 950 mW** (~170 mA typical at 5V).
  - `DHT22`: **3.3V DC** recommended for safe direct ESP32 logic compatibility.
- **Power Budget Concern:** Do **not** assume all sensors can be powered directly from the ESP32 board's USB pin or 3.3V regulator. Combined 5V demand includes ESP32 Wi-Fi peaks (Espressif recommends ≥ 500 mA supply capacity on `VDD33`) + PMS5003 (≤ 100 mA) + MQ-135 (~170 mA) + MQ-2 (~170 mA if attached) — requiring careful external regulated 5V supply sizing in later tasks.
- **Voltage Conditioning:** MQ breakout analog output circuits vary by vendor; verify exact schematic and measure actual output voltage before wiring, and apply conditioning so ADC inputs stay strictly within the ESP32's permitted range.
- **Common Ground:** All power rails (ESP32, external 5V supply, and all sensors) must share a common `GND` reference.
- *No resistor values, regulator parts, or physical wiring are finalized in this task.*

---

## 7. Future Expansion Considerations

- Remaining **I2C** capability and spare GPIOs can support optional future peripherals (e.g., OLED status display, LEDs, or buzzer).
- Spare `ADC1` channels remain available for future analog sensors if needed.
- **MQTT** / **TLS** / **Deep Sleep** features remain optional future software/firmware considerations.

---

## 8. Limitations and Risks

- **Board Variant Market Variance:** Third-party "DevKit V1" clones differ in pin count (30-pin vs. 38-pin), USB-UART chip (`CP2102` vs. `CH340`), and voltage regulator quality; verify exact purchased board schematic before wiring.
- **ADC Non-Linearity:** ESP32 SAR ADC exhibits non-linearity near 0V and full-scale limits; calibrate or restrict operating band if high-resolution analog readings are needed later.
- **Power / Brownout Risk:** Weak USB ports or cables can trigger ESP32 brownout resets during simultaneous Wi-Fi transmit + MQ heater + PMS5003 fan loads.
- **Deferred Verification:** Because physical hardware is unavailable, no board has been physically powered, flashed, or measured.

---

## 9. Technical References

| Topic | Organization / Document Title | URL | Scope Supported |
| --- | --- | --- | --- |
| **ESP32-DevKitC V4** | Espressif Systems — *ESP32-DevKitC V4 Getting Started Guide* | https://docs.espressif.com/ | Board layout, USB-to-UART bridge (CP2102N, 3 Mbps), Micro-USB, headers, ESP32-WROOM-32E option |
| **ESP32-WROOM-32E Module** | Espressif Systems — *ESP32-WROOM-32E & ESP32-WROOM-32UE Datasheet* | https://www.espressif.com/ | `ESP32-D0WD-V3`, 4/8/16 MB flash options, `VDD33` (3.0–3.6V), `I_VDD` (≥ 500 mA), UART/ADC specs |
| **ESP32-S3-DevKitC-1 (Alt)** | Espressif Systems — *ESP32-S3-DevKitC-1 User Guide* | https://docs.espressif.com/ | Alternative comparison: 20 ADC channels, 3 UARTs, dual Micro-USB (UART + native USB 1.1 OTG/JTAG) |
| **Project Sensor Specs** | Internal — [SELECTED_SENSORS_AND_SPECIFICATIONS.md](../../SELECTED_SENSORS_AND_SPECIFICATIONS.md) | Relative link | PMS5003, MQ-135, MQ-2, and DHT22 power/interface specs |

> *Traceability Note:* Search returned grounded domain redirects rather than raw downloadable PDF links; no PDF URLs have been invented. Exact board-revision schematic/datasheet PDFs should be archived prior to physical procurement.

---

## 10. Decisions Deferred to Subsequent Tasks

- Exact **GPIO pin assignments** and UART selection (`UART1` vs. `UART2`) (**Phase 3 – Task 2+**).
- Exact **voltage divider resistor values**, pull-up resistor check, **regulated 5V power supply/regulator selection**, decoupling capacitors, and wiring diagrams (**Phase 3**).
- Exact **ADC attenuation / calibration settings** once real board and MQ module schematics are inspected.
- Exact **physical board procurement verification** (30-pin vs. 38-pin header, `CP2102` vs. `CH340`, `-N4` flash variant).
