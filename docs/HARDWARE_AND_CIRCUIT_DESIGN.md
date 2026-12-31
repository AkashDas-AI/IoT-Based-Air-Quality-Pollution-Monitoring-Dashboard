# Hardware and Circuit Design

- **Project:** IoT-Based Air Quality & Pollution Monitoring Dashboard
- **Author:** Akash Das
- **Status:** Planned (Pending Hardware Finalization)
- **Last Updated:** 2026-12-31

---

## Overview

This document captures the ESP32 microcontroller specifications, environmental sensor inventory, circuit design, power architecture, GPIO pin assignments, and hardware limitations. All entries marked **TBD** will be finalized and verified as hardware integration progresses.

---

## Microcontroller Specifications

| Parameter | Specification | Notes |
| --- | --- | --- |
| Board | ESP32 (variant TBD) | Dual-core MCU with built-in Wi-Fi and Bluetooth |
| Operating Logic Voltage | 3.3V | Do not apply 5V directly to ESP32 GPIO pins |
| Input Power Supply | 5V USB / Regulated 5V (TBD) | Shared regulated rail required if 5V sensors are used |
| ADC Resolution | 12-bit (0–4095) | Use ADC1 pins when Wi-Fi is active |
| Wireless Connectivity | Wi-Fi 802.11 b/g/n | Primary telemetry uplink to backend/broker |

---

## Planned Sensor Inventory

| Sensor Category | Baseline Model | Measured Parameters | Interface | Supply Voltage |
| --- | --- | --- | --- | --- |
| Particulate Matter | PMS5003 | PM1.0, PM2.5, PM10 estimates | UART / Serial | 5V (check 3.3V logic) |
| Gas-Response Sensor | MQ-135 | Broad-response air quality / gas index (not calibrated CO2 ppm) | Analog (ADC1) | 5V (voltage divider required) |
| Temperature & Humidity | DHT22 | Temperature (°C), Relative Humidity (%RH) | Digital | 3.3V |
| Optional Gas / Smoke Sensor | MQ-2 (Optional) | Broad-response combustible gas / smoke index | Analog (ADC1) | 5V (voltage divider required) |
| Optional Local Indicators | OLED / LEDs / Buzzer (Optional) | Local status, visual and audible alerts | I2C / Digital GPIO | 3.3V (verify part specs) |

---

## Conceptual Circuit Block Diagram

```mermaid
flowchart TB
    PSU["5V Regulated Power Supply"] --> ESP["ESP32 (3.3V Logic)"]
    PSU --> PM["PM Sensor (TBD)"]
    PSU --> Gas["Gas Sensor(s) (TBD)"]
    ESP -->|"3.3V Rail"| Env["Temp / Humidity Sensor (TBD)"]
    PM -->|"UART (TX/RX)"| ESP
    Gas -->|"Analog via Voltage Divider"| ESP
    Env -->|"I2C / Digital"| ESP
    ESP -->|"Wi-Fi Telemetry"| Net["Backend Ingestion Endpoint"]
```

---

## GPIO Pin Assignment Matrix

> **Important:** Assignments below are placeholders. Final pin numbers will be locked after breadboard verification and documented here.

| ESP32 GPIO | Connected Component | Signal / Bus | Direction | Voltage Level / Protection | Status |
| --- | --- | --- | --- | --- | --- |
| TBD | Particulate Matter Sensor | UART RX/TX | Bidirectional | Check 3.3V/5V logic level | Planned |
| TBD | Gas Sensor(s) | ADC1 Channel | Input | Voltage divider to keep <= 3.3V | Planned |
| TBD | Temp / Humidity Sensor | I2C SDA / SCL or Data | Bidirectional | 3.3V with pull-up if required | Planned |
| TBD | CO2 Sensor (if used) | I2C / UART | Bidirectional | Model dependent | Planned |
| TBD | Status LED / Buzzer (optional) | Digital GPIO | Output | Current-limiting resistor | Planned |

---

## Circuit Protection & Electrical Notes

- Keep ESP32 analog inputs strictly within **0V–3.3V** using resistive voltage dividers or level shifters for any 5V sensor output.
- Avoid using **ADC2** pins for analog gas sensors while Wi-Fi is enabled, as ESP32 shares ADC2 with the Wi-Fi driver.
- Maintain a common ground (`GND`) across the ESP32, external power supply, and all attached sensors.
- Account for peak current draw of heater-based gas sensors (e.g., MQ series) and fan-based PM sensors during power budget sizing.

---

## Hardware Limitations

| Limitation | Impact | Planned Mitigation |
| --- | --- | --- |
| ESP32 ADC non-linearity | Reduced accuracy on raw analog gas readings near rail limits | Use calibrated lookup/curve fitting or external I2C ADC (if required) |
| Sensor warm-up / preheat time | Unstable readings immediately after boot | Enforce startup warm-up window before marking readings valid |
| 3.3V GPIO tolerance | Risk of damaging ESP32 with 5V sensor outputs | Use voltage dividers or bidirectional logic level shifters |
| Wi-Fi power spikes | Potential brownout on weak USB power rails | Use adequate regulated supply and decoupling capacitors |
| Environmental drift | Accuracy degrades over time with humidity/temperature | Apply compensation formulas and periodic recalibration |
