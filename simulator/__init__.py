"""Virtual sensor acquisition package for the Air Quality Monitoring Dashboard.

Project Author: Akash Das
"""

from .assembler import TelemetryAssembler, TelemetryRecord
from .config import SimulatorConfig
from .scenarios import get_scenario, list_scenarios
from .sensors import DHT22Simulator, MQ135Simulator, MQ2Simulator, PMS5003Simulator

__all__ = [
    "DHT22Simulator",
    "MQ135Simulator",
    "MQ2Simulator",
    "PMS5003Simulator",
    "SimulatorConfig",
    "TelemetryAssembler",
    "TelemetryRecord",
    "get_scenario",
    "list_scenarios",
]
