"""Scenario profile definitions for the virtual sensor simulator.

All scenarios represent synthetic, project-defined conditions — not real-world
calibrated measurements or official CPCB AQI classifications.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScenarioProfile:
    """Target baselines, noise amplitudes, and variation rules for a scenario."""

    name: str
    description: str
    # PMS5003 target estimates (µg/m³)
    pm2_5_base: float
    pm2_5_noise: float
    pm1_0_ratio: float
    pm10_ratio: float
    # Broad-response uncalibrated gas signals (NOT ppm / NOT CO₂ / NOT AQI)
    mq135_base: float
    mq135_noise: float
    mq2_base: float
    mq2_noise: float
    # DHT22 ambient baselines (°C and %RH)
    temperature_base: float
    temperature_noise: float
    humidity_base: float
    humidity_noise: float
    # Optional periodic wave amplitudes for variation scenarios
    temperature_wave_amp: float = 0.0
    humidity_wave_amp: float = 0.0
    # Optional spike event behavior (e.g., simulated smoke/gas-response event)
    spike_enabled: bool = False
    spike_mq135_delta: float = 0.0
    spike_mq2_delta: float = 0.0
    spike_pm2_5_delta: float = 0.0


SCENARIO_PROFILES: dict[str, ScenarioProfile] = {
    "normal": ScenarioProfile(
        name="normal",
        description="Normal simulated air quality baseline with stable ambient conditions.",
        pm2_5_base=14.0,
        pm2_5_noise=2.5,
        pm1_0_ratio=0.68,
        pm10_ratio=1.65,
        mq135_base=130.0,
        mq135_noise=6.0,
        mq2_base=95.0,
        mq2_noise=5.0,
        temperature_base=24.5,
        temperature_noise=0.4,
        humidity_base=48.0,
        humidity_noise=1.5,
    ),
    "moderate": ScenarioProfile(
        name="moderate",
        description="Moderate simulated particulate pollution with slightly elevated broad-response signals.",
        pm2_5_base=75.0,
        pm2_5_noise=6.0,
        pm1_0_ratio=0.65,
        pm10_ratio=1.60,
        mq135_base=240.0,
        mq135_noise=12.0,
        mq2_base=145.0,
        mq2_noise=8.0,
        temperature_base=27.0,
        temperature_noise=0.5,
        humidity_base=54.0,
        humidity_noise=2.0,
    ),
    "hazardous": ScenarioProfile(
        name="hazardous",
        description=(
            "High/hazardous project-defined simulated particulate pollution "
            "(educational threshold scenario, not an official CPCB AQI claim)."
        ),
        pm2_5_base=280.0,
        pm2_5_noise=18.0,
        pm1_0_ratio=0.62,
        pm10_ratio=1.55,
        mq135_base=520.0,
        mq135_noise=25.0,
        mq2_base=310.0,
        mq2_noise=18.0,
        temperature_base=30.0,
        temperature_noise=0.6,
        humidity_base=60.0,
        humidity_noise=2.5,
    ),
    "smoke_event": ScenarioProfile(
        name="smoke_event",
        description=(
            "Simulated sudden smoke/gas-response spike using generic broad-response "
            "signals (does not identify a specific gas or calibrated ppm)."
        ),
        pm2_5_base=35.0,
        pm2_5_noise=4.0,
        pm1_0_ratio=0.72,
        pm10_ratio=1.55,
        mq135_base=180.0,
        mq135_noise=10.0,
        mq2_base=130.0,
        mq2_noise=8.0,
        temperature_base=26.5,
        temperature_noise=0.5,
        humidity_base=50.0,
        humidity_noise=1.8,
        spike_enabled=True,
        spike_mq135_delta=340.0,
        spike_mq2_delta=420.0,
        spike_pm2_5_delta=120.0,
    ),
    "temp_humidity_variation": ScenarioProfile(
        name="temp_humidity_variation",
        description="Smoothly rising and falling simulated temperature and relative humidity.",
        pm2_5_base=18.0,
        pm2_5_noise=2.0,
        pm1_0_ratio=0.68,
        pm10_ratio=1.60,
        mq135_base=140.0,
        mq135_noise=6.0,
        mq2_base=100.0,
        mq2_noise=5.0,
        temperature_base=26.0,
        temperature_noise=0.3,
        humidity_base=55.0,
        humidity_noise=1.0,
        temperature_wave_amp=8.0,
        humidity_wave_amp=20.0,
    ),
}
