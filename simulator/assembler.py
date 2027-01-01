"""Telemetry record assembly strictly matching the approved flat JSON contract.

Project Author: Akash Das
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import random
from typing import Any

from .config import SOURCE_TYPE_SIMULATED, SimulatorConfig
from .scenarios import ScenarioProfile, get_scenario
from .sensors import DHT22Simulator, MQ135Simulator, MQ2Simulator, PMS5003Simulator


@dataclass(frozen=True)
class TelemetryRecord:
    """Immutable virtual telemetry sample adhering to the unified flat contract."""

    device_id: str
    source_type: str
    timestamp: str
    pm1_0: float | None
    pm2_5: float | None
    pm10: float | None
    mq135_signal: float | None
    mq2_signal: float | None
    temperature: float | None
    humidity: float | None

    def to_dict(self) -> dict[str, Any]:
        """Serialize to the exact 10-field flat JSON-compatible dictionary."""
        return {
            "device_id": self.device_id,
            "source_type": self.source_type,
            "timestamp": self.timestamp,
            "pm1_0": self.pm1_0,
            "pm2_5": self.pm2_5,
            "pm10": self.pm10,
            "mq135_signal": self.mq135_signal,
            "mq2_signal": self.mq2_signal,
            "temperature": self.temperature,
            "humidity": self.humidity,
        }


def _format_utc_timestamp(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


class TelemetryAssembler:
    """Coordinates independent sensor generators to emit flat telemetry records."""

    def __init__(self, config: SimulatorConfig | None = None) -> None:
        self.config = config or SimulatorConfig()
        self.profile: ScenarioProfile = get_scenario(self.config.scenario)
        self._rng = random.Random(self.config.seed)
        self._step = 0

        self._pms = PMS5003Simulator()
        self._mq135 = MQ135Simulator()
        self._mq2 = MQ2Simulator()
        self._dht = DHT22Simulator()

    def next_record(self, timestamp: datetime | None = None) -> TelemetryRecord:
        """Generate the next simulated telemetry record."""
        ts = timestamp if timestamp is not None else datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)

        pms_data = self._pms.read(self.profile, self._rng, self._step, self.config.missing_probability)
        mq135_val = self._mq135.read(self.profile, self._rng, self._step, self.config.missing_probability)
        mq2_val = self._mq2.read(self.profile, self._rng, self._step, self.config.missing_probability)
        dht_data = self._dht.read(self.profile, self._rng, self._step, self.config.missing_probability)

        self._step += 1

        return TelemetryRecord(
            device_id=self.config.device_id,
            source_type=SOURCE_TYPE_SIMULATED,
            timestamp=_format_utc_timestamp(ts),
            pm1_0=pms_data["pm1_0"],
            pm2_5=pms_data["pm2_5"],
            pm10=pms_data["pm10"],
            mq135_signal=mq135_val,
            mq2_signal=mq2_val,
            temperature=dht_data["temperature"],
            humidity=dht_data["humidity"],
        )

    def generate_batch(
        self,
        count: int,
        start_time: datetime | None = None,
        step_seconds: int = 5,
    ) -> list[TelemetryRecord]:
        """Generate a sequential batch of simulated telemetry records."""
        if count < 0:
            raise ValueError("count must be non-negative.")
        if step_seconds <= 0:
            raise ValueError("step_seconds must be positive.")

        base_ts = start_time if start_time is not None else datetime.now(timezone.utc)
        if base_ts.tzinfo is None:
            base_ts = base_ts.replace(tzinfo=timezone.utc)

        return [
            self.next_record(timestamp=base_ts + timedelta(seconds=i * step_seconds))
            for i in range(count)
        ]
