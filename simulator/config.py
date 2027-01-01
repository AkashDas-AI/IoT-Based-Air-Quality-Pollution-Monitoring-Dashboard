"""Configuration dataclass and validation for the virtual sensor simulator.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass

DEFAULT_DEVICE_ID = "sim-node-alpha"
DEFAULT_SCENARIO = "normal"
SOURCE_TYPE_SIMULATED = "simulated"


@dataclass(frozen=True)
class SimulatorConfig:
    """Immutable configuration controlling virtual sensor data acquisition."""

    device_id: str = DEFAULT_DEVICE_ID
    scenario: str = DEFAULT_SCENARIO
    seed: int | None = None
    missing_probability: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.device_id, str) or not self.device_id.strip():
            raise ValueError("device_id must be a non-empty string.")
        if not isinstance(self.scenario, str) or not self.scenario.strip():
            raise ValueError("scenario must be a non-empty string.")
        if self.seed is not None and (isinstance(self.seed, bool) or not isinstance(self.seed, int)):
            raise ValueError("seed must be an integer or None.")
        if not (0.0 <= self.missing_probability <= 1.0):
            raise ValueError("missing_probability must be between 0.0 and 1.0 inclusive.")
