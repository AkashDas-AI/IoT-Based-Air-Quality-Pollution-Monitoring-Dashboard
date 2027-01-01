"""Independent virtual sensor generators matching the approved sensor set.

Each class models one physical sensor's logical outputs so it can be replaced
independently by a real ESP32 data source in future phases.

Project Author: Akash Das
"""

from __future__ import annotations

import math
import random

from .scenarios import ScenarioProfile


def _clamp(value: float, low: float, high: float) -> float:
    if not math.isfinite(value):
        raise ValueError(f"Generated non-finite sensor value: {value!r}")
    return max(low, min(high, value))


def _maybe_missing(rng: random.Random, missing_probability: float) -> bool:
    return missing_probability > 0.0 and rng.random() < missing_probability


def _spike_factor(profile: ScenarioProfile, step: int) -> float:
    """Return a smooth event multiplier [0.0..1.0] for spike-based scenarios."""
    if not profile.spike_enabled:
        return 0.0
    # Ramp up around step 2, hold briefly, then gradually decay.
    if step <= 0:
        return 0.0
    if step == 1:
        return 0.35
    if 2 <= step <= 5:
        return 1.0
    return max(0.25, 1.0 - 0.12 * (step - 5))


class PMS5003Simulator:
    """Simulates Plantower PMS5003 particulate matter estimates (µg/m³)."""

    MAX_PM = 1000.0  # Manufacturer maximum range reference (>= 1000 µg/m³)

    def read(
        self,
        profile: ScenarioProfile,
        rng: random.Random,
        step: int,
        missing_probability: float = 0.0,
    ) -> dict[str, float | None]:
        if _maybe_missing(rng, missing_probability):
            return {"pm1_0": None, "pm2_5": None, "pm10": None}

        spike = _spike_factor(profile, step) * profile.spike_pm2_5_delta
        raw_pm2_5 = profile.pm2_5_base + spike + rng.uniform(-profile.pm2_5_noise, profile.pm2_5_noise)
        pm2_5 = round(_clamp(raw_pm2_5, 0.0, self.MAX_PM), 1)

        # Preserve physically plausible ordering: 0 <= pm1_0 <= pm2_5 <= pm10.
        pm1_ratio = _clamp(profile.pm1_0_ratio + rng.uniform(-0.04, 0.04), 0.1, 1.0)
        pm10_ratio = _clamp(profile.pm10_ratio + rng.uniform(-0.08, 0.08), 1.0, 3.0)

        pm1_0 = round(_clamp(pm2_5 * pm1_ratio, 0.0, pm2_5), 1)
        pm10 = round(_clamp(pm2_5 * pm10_ratio, pm2_5, self.MAX_PM), 1)
        return {"pm1_0": pm1_0, "pm2_5": pm2_5, "pm10": pm10}


class MQ135Simulator:
    """Simulates MQ-135 generic broad-response signal (NOT calibrated ppm/CO₂)."""

    MAX_SIGNAL = 4095.0  # Representative 12-bit scale ceiling (raw-equivalent)

    def read(
        self,
        profile: ScenarioProfile,
        rng: random.Random,
        step: int,
        missing_probability: float = 0.0,
    ) -> float | None:
        if _maybe_missing(rng, missing_probability):
            return None

        spike = _spike_factor(profile, step) * profile.spike_mq135_delta
        raw = profile.mq135_base + spike + rng.uniform(-profile.mq135_noise, profile.mq135_noise)
        return round(_clamp(raw, 0.0, self.MAX_SIGNAL), 1)


class MQ2Simulator:
    """Simulates MQ-2 generic broad-response smoke/gas signal (NOT specific gas ppm)."""

    MAX_SIGNAL = 4095.0  # Representative 12-bit scale ceiling (raw-equivalent)

    def read(
        self,
        profile: ScenarioProfile,
        rng: random.Random,
        step: int,
        missing_probability: float = 0.0,
    ) -> float | None:
        if _maybe_missing(rng, missing_probability):
            return None

        spike = _spike_factor(profile, step) * profile.spike_mq2_delta
        raw = profile.mq2_base + spike + rng.uniform(-profile.mq2_noise, profile.mq2_noise)
        return round(_clamp(raw, 0.0, self.MAX_SIGNAL), 1)


class DHT22Simulator:
    """Simulates Aosong DHT22 temperature (°C) and relative humidity (%RH)."""

    MIN_TEMP = -40.0
    MAX_TEMP = 80.0
    MIN_HUMIDITY = 0.0
    MAX_HUMIDITY = 99.9  # Extended manufacturer measuring range

    def read(
        self,
        profile: ScenarioProfile,
        rng: random.Random,
        step: int,
        missing_probability: float = 0.0,
    ) -> dict[str, float | None]:
        if _maybe_missing(rng, missing_probability):
            return {"temperature": None, "humidity": None}

        angle = step * 0.45
        temp_wave = profile.temperature_wave_amp * math.sin(angle)
        hum_wave = profile.humidity_wave_amp * math.cos(angle)

        raw_temp = profile.temperature_base + temp_wave + rng.uniform(-profile.temperature_noise, profile.temperature_noise)
        raw_hum = profile.humidity_base + hum_wave + rng.uniform(-profile.humidity_noise, profile.humidity_noise)

        temperature = round(_clamp(raw_temp, self.MIN_TEMP, self.MAX_TEMP), 1)
        humidity = round(_clamp(raw_hum, self.MIN_HUMIDITY, self.MAX_HUMIDITY), 1)
        return {"temperature": temperature, "humidity": humidity}
