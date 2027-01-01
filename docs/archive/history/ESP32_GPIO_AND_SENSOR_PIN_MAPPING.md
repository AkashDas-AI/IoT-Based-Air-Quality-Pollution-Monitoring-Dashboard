# ESP32 GPIO and Sensor Pin Mapping

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Phase / Task:** Phase 3 – Task 2 (Proposed GPIO & Peripheral Allocation Plan)
- **Status:** READY FOR REVIEW (Proposed Mapping Only; Simulation-First Active)
- **Last Updated:** 2027-01-01

---

## 1. Purpose and Scope

This document defines the proposed **GPIO and peripheral allocation plan** connecting the four approved environmental sensors to the selected **Espressif ESP32-DevKitC V4 (`ESP32-WROOM-32E-N4`)** development board.

- **In Scope:** Pin capability classification, proposed conflict-free allocation table, UART/ADC/digital interface justification, reserved/avoided pins, alternative assignments, and electrical precautions.
- **Out of Scope:** Complete circuit schematics, final voltage-divider resistor values, power regulator selection (**Phase 3 – Task 3+**), ESP32 firmware, and physical wiring.

---

## 2. Board and Module Identification

- **Development Board:** Espressif **ESP32-DevKitC V4**
- **Module / Flash:** **`ESP32-WROOM-32E-N4`** (4 MB Quad SPI Flash, **no PSRAM**)
- **SoC Architecture:** Classic ESP32 (`ESP32-D0WD-V3`, dual-core Xtensa LX6, **3.3V logic**, non-5V tolerant)
- **Current Operating Mode:** Simulation-first software development; no physical board or sensors are required yet.

---

## 3. ESP32-WROOM-32E GPIO Capability Overview

| Category | GPIO Numbers | Key Constraints |
| --- | --- | --- |
| **Flash-Reserved (Internal)** | `GPIO6–GPIO11` | Internally connected to onboard SPI flash; **not led out** on `WROOM-32E`; unusable |
| **USB Debug (`UART0`)** | `GPIO1` (`TX0`), `GPIO3` (`RX0`) | Connected to DevKitC V4 USB-to-UART bridge for flashing and Serial Monitor |
| **Boot-Strapping Pins** | `GPIO0`, `GPIO2`, `GPIO5`, `GPIO12`, `GPIO15` | Sampled at reset/boot; avoid driving externally during boot |
| **Input-Only Pins** | `GPIO34`, `GPIO35`, `GPIO36` (`VP`), `GPIO39` (`VN`) | Input only; **no internal pull-up or pull-down resistors**; ideal for analog `ADC1` inputs |
| **ADC1 (Wi-Fi Safe)** | `GPIO32–GPIO39` (`CH0–CH7` subset) | Independent of Wi-Fi driver; safe for analog gas sensors |
| **ADC2 (Wi-Fi Conflict)** | `GPIO0, 2, 4, 12–15, 25–27` | Shared with Wi-Fi radio driver; **do not use** for analog reads when Wi-Fi is active |
| **Safe General Digital I/O** | `GPIO13, 14, 16, 17, 18, 19, 21, 22, 23, 25, 26, 27, 32, 33` | Avoid `GPIO12/13/14/15` only where strapping/JTAG conflicts matter |

---

## 4. Proposed Pin Allocation Table

No GPIO is assigned to multiple incompatible functions.

| Sensor / Component | Signal | ESP32 GPIO | Peripheral / Interface | Direction | Voltage Considerations | Reason for Selection | Restrictions / Risks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **PMS5003** | `TXD` → ESP32 RX | `GPIO16` | `UART2` (`U2RXD`) | Input (to ESP32) | 3.3V TTL (sensor VCC is 5V) | Default `UART2` RX; free on non-PSRAM `WROOM-32E` | Reserved by PSRAM on `WROVER` variants (note for variant changes) |
| **PMS5003** | `RXD` ← ESP32 TX | `GPIO17` | `UART2` (`U2TXD`) | Output (from ESP32) | 3.3V TTL (sensor VCC is 5V) | Default `UART2` TX; free on non-PSRAM `WROOM-32E` | Reserved by PSRAM on `WROVER` variants |
| **MQ-135** | Analog Out (`AO`) | `GPIO34` | `ADC1_CH6` | Input (Analog) | **Verify & condition ≤ ESP32 ADC limit** | Input-only, non-strapping, Wi-Fi-safe `ADC1` | No internal pull-up/down; non-linear ADC; broad-response only (not CO₂ ppm) |
| **MQ-2** | Analog Out (`AO`) | `GPIO35` | `ADC1_CH7` | Input (Analog) | **Verify & condition ≤ ESP32 ADC limit** | Separate input-only, non-strapping, Wi-Fi-safe `ADC1` | No internal pull-up/down; non-linear ADC; broad-response only (no gas ID) |
| **DHT22** | Data (`DATA`) | `GPIO23` | Digital single-bus | Bidirectional | 3.3V logic (power DHT22 at 3.3V) | Non-strapping digital GPIO; keeps `GPIO21/22` free for future I2C OLED | Verify pull-up resistor on exact module; respect ≥ 2 s read interval |

---

## 5. PMS5003 UART Mapping

- **`UART0` (`GPIO1`/`GPIO3`):** Strictly reserved for DevKitC V4 USB-to-UART bridge (firmware flashing & Serial Monitor).
- **`UART1` Default Pins (`GPIO9`/`GPIO10`):** Internally tied to SPI flash on classic ESP32 modules — **do not use** default `UART1` pins.
- **`UART2` (`GPIO16` RX / `GPIO17` TX):** Selected remappable hardware UART on `ESP32-WROOM-32E-N4` (free because this module has no PSRAM).
- **Wiring Direction:** Crossed serial connection — **PMS5003 `TXD` → ESP32 `GPIO16` (`U2RXD`)** and **PMS5003 `RXD` ← ESP32 `GPIO17` (`U2TXD`)**.
- **Logic Level:** PMS5003 uses **3.3V TTL** UART signals at **9600 bps (8N1)**; sensor power `VCC` still requires **5.0V DC**.
- *Variant Caveat:* If a future build switches to an ESP32 module with PSRAM (e.g., `ESP32-WROVER`), remap `UART2` off `GPIO16`/`GPIO17` to other free GPIOs.

---

## 6. MQ-135 and MQ-2 ADC Mapping

- **Assigned Channels:** `GPIO34` (`ADC1_CH6`) for **MQ-135**, and `GPIO35` (`ADC1_CH7`) for **MQ-2**.
- **Wi-Fi Coexistence:** Both channels reside on **ADC1**, which remains fully usable while 2.4 GHz Wi-Fi is active (**ADC2** is avoided due to Wi-Fi driver conflicts).
- **Input Voltage Limitations & Conditioning:** ESP32 GPIO is **NOT 5V tolerant**. Because MQ breakout modules vary by vendor, verify the actual module schematic and measure output voltage before connecting; apply voltage conditioning (values finalized in **Task 3**) to keep the ADC input strictly within the ESP32's permitted range.
- **ADC Non-Linearity & Calibration:** ESP32 12-bit SAR ADC exhibits non-linearity near rail extremes; calibration/attenuation tuning belongs to future hardware validation.
- **Accuracy Rule:** Raw MQ ADC readings must **never** be presented as validated ppm concentrations or CO₂/official AQI values.

---

## 7. DHT22 GPIO Mapping

- **Assigned Pin:** **`GPIO23`** (non-strapping, bidirectional, 3.3V logic).
- **Pull-Up Consideration:** Bare 4-pin DHT22 sensors require an external pull-up resistor to 3.3V; 3-pin breakout modules commonly include one (verify exact module prior to wiring).
- **Timing & Placement:** Maintain **≥ 2 s** minimum sampling interval and physically isolate DHT22 from MQ sensor heater warmth.

---

## 8. Reserved, Unused, and Avoided Pins

- **Reserved (System / Debug):** `GPIO1`, `GPIO3` (`UART0` USB bridge); `GPIO6–GPIO11` (internal SPI flash, not exposed on `WROOM-32E`).
- **Avoided for Initial Sensor Allocation (Strapping / Boot Risk):** `GPIO0`, `GPIO2`, `GPIO5`, `GPIO12`, `GPIO15`.
- **Avoided for Analog Reads (Wi-Fi Conflict):** All **ADC2** pins (`GPIO0, 2, 4, 12–15, 25–27`).
- **Unused / Available for Future Expansion:**
  - `GPIO21` (`SDA`) and `GPIO22` (`SCL`) — intentionally left free for optional future **I2C OLED** display.
  - `GPIO32`, `GPIO33`, `GPIO36`, `GPIO39` — spare Wi-Fi-safe `ADC1` / input pins.
  - `GPIO18`, `GPIO19`, `GPIO25`, `GPIO26`, `GPIO27` — spare digital GPIOs (e.g., optional status LEDs / buzzer).

---

## 9. Electrical Precautions

- Never apply **5V** directly to any ESP32 GPIO or ADC pin.
- Maintain a **common `GND`** across the ESP32, external 5V sensor supply, and all attached sensors.
- Account for peak current draw of Wi-Fi bursts + PMS5003 fan + MQ heaters (do not rely blindly on the ESP32 USB/3.3V rail).
- Exact resistor values, pull-up selection, regulator choice, and full schematics are deferred to **Phase 3 – Task 3+**.

---

## 10. Alternative Assignments (If Remapping Is Needed)

| Signal | Primary Proposed Pin | Safe Alternative(s) | Reason to Switch |
| --- | --- | --- | --- |
| **PMS5003 UART RX / TX** | `GPIO16` / `GPIO17` | `GPIO18` / `GPIO19` (remapped `UART2`) | Switching to a PSRAM module (`WROVER`) |
| **MQ-135 Analog** | `GPIO34` (`ADC1_CH6`) | `GPIO36` (`ADC1_CH0`) or `GPIO32` (`ADC1_CH4`) | PCB/breadboard routing preference |
| **MQ-2 Analog** | `GPIO35` (`ADC1_CH7`) | `GPIO39` (`ADC1_CH3`) or `GPIO33` (`ADC1_CH5`) | PCB/breadboard routing preference |
| **DHT22 Data** | `GPIO23` | `GPIO19` or `GPIO27` | Freeing `GPIO23` if VSPI MOSI is needed later |

---

## 11. Technical References

| Topic | Organization / Document Title | URL |
| --- | --- | --- |
| **ESP32-WROOM-32E Pinout & Flash** | Espressif Systems — *ESP32-WROOM-32E & ESP32-WROOM-32UE Datasheet* | https://www.espressif.com/ |
| **ESP32-DevKitC V4 Pin Headers** | Espressif Systems — *ESP32-DevKitC V4 Getting Started Guide* | https://docs.espressif.com/ |
| **ADC1 / ADC2 & Wi-Fi Coexistence** | Espressif Systems — *ESP-IDF Hardware / ADC Documentation* | https://docs.espressif.com/ |
| **Board Selection Baseline** | Internal — [ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md](ESP32_BOARD_SELECTION_AND_REQUIREMENTS.md) | Relative link |
| **Sensor Specifications** | Internal — [SELECTED_SENSORS_AND_SPECIFICATIONS.md](../../SELECTED_SENSORS_AND_SPECIFICATIONS.md) | Relative link |

---

## 12. Decisions Deferred to Subsequent Tasks

- Exact **voltage-divider resistor values**, DHT22 pull-up verification, **power regulator / external 5V supply selection**, decoupling capacitors, and full circuit schematic (**Phase 3 – Task 3+**).
- Optional **LED / buzzer / OLED** pin assignment if implemented in a future hardware phase.
- Physical **board-revision verification** (confirming 30-pin vs. 38-pin DevKit pinout and `CP2102` vs. `CH340` bridge upon procurement).
