"""Scenario registry and lookup helpers.

Project Author: Akash Das
"""

from .profiles import SCENARIO_PROFILES, ScenarioProfile


def list_scenarios() -> tuple[str, ...]:
    """Return all supported virtual simulation scenario names."""
    return tuple(SCENARIO_PROFILES.keys())


def get_scenario(name: str) -> ScenarioProfile:
    """Return a validated ScenarioProfile by name (case-insensitive)."""
    key = name.strip().lower()
    if key not in SCENARIO_PROFILES:
        available = ", ".join(list_scenarios())
        raise ValueError(f"Unknown scenario '{name}'. Available scenarios: {available}.")
    return SCENARIO_PROFILES[key]


__all__ = ["SCENARIO_PROFILES", "ScenarioProfile", "get_scenario", "list_scenarios"]
