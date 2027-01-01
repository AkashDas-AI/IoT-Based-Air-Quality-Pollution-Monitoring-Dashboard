"""Centralized, immutable project-defined particulate pollution thresholds.

These thresholds are **educational, project-defined classifications** in µg/m³.
They are **NOT** official CPCB National AQI breakpoints or categories.

Boundary convention:
    - Good:      [0.0, 30.0]   (PM2.5) | [0.0, 50.0]   (PM10)
    - Moderate:  (30.0, 90.0]  (PM2.5) | (50.0, 150.0] (PM10)
    - Poor:      (90.0, 120.0] (PM2.5) | (150.0, 250.0](PM10)
    - Very Poor: (120.0, 250.0](PM2.5) | (250.0, 430.0](PM10)
    - Hazardous: (250.0, 1000.0](PM2.5)| (430.0, 1000.0](PM10)

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass

PARTICULATE_UNIT = "µg/m³"
CLASSIFICATION_TYPE = "project_defined_educational"
OFFICIAL_AQI_STATUS_UNAVAILABLE = "unavailable"
MIN_PM_VALUE = 0.0
MAX_PM_VALUE = 1000.0


@dataclass(frozen=True)
class ThresholdBand:
    """Immutable single particulate concentration band."""

    category: str
    rank: int
    lower: float
    upper: float
    lower_inclusive: bool
    upper_inclusive: bool

    def matches(self, value: float) -> bool:
        above_low = value >= self.lower if self.lower_inclusive else value > self.lower
        below_high = value <= self.upper if self.upper_inclusive else value < self.upper
        return above_low and below_high


PM2_5_THRESHOLDS: tuple[ThresholdBand, ...] = (
    ThresholdBand("Good", 1, 0.0, 30.0, lower_inclusive=True, upper_inclusive=True),
    ThresholdBand("Moderate", 2, 30.0, 90.0, lower_inclusive=False, upper_inclusive=True),
    ThresholdBand("Poor", 3, 90.0, 120.0, lower_inclusive=False, upper_inclusive=True),
    ThresholdBand("Very Poor", 4, 120.0, 250.0, lower_inclusive=False, upper_inclusive=True),
    ThresholdBand("Hazardous", 5, 250.0, MAX_PM_VALUE, lower_inclusive=False, upper_inclusive=True),
)

PM10_THRESHOLDS: tuple[ThresholdBand, ...] = (
    ThresholdBand("Good", 1, 0.0, 50.0, lower_inclusive=True, upper_inclusive=True),
    ThresholdBand("Moderate", 2, 50.0, 150.0, lower_inclusive=False, upper_inclusive=True),
    ThresholdBand("Poor", 3, 150.0, 250.0, lower_inclusive=False, upper_inclusive=True),
    ThresholdBand("Very Poor", 4, 250.0, 430.0, lower_inclusive=False, upper_inclusive=True),
    ThresholdBand("Hazardous", 5, 430.0, MAX_PM_VALUE, lower_inclusive=False, upper_inclusive=True),
)
