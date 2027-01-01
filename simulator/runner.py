"""Connects SamplingScheduler to HttpTelemetryTransport cleanly.

Keeps emission stats (``scheduler.stats``) strictly separate from HTTP delivery
outcomes (``delivery_stats``). Runs synchronously inside the scheduler callback
so no overlapping HTTP requests occur.

Project Author: Akash Das
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .assembler import TelemetryAssembler
from .scheduler import SamplingScheduler, SchedulerConfig, SchedulerStats
from .transport import DeliveryResult, HttpTelemetryTransport


@dataclass
class DeliveryStats:
    """Counters distinguishing HTTP delivery outcomes from local emission."""

    attempted: int = 0
    delivered: int = 0
    failed_http_4xx: int = 0
    failed_http_5xx: int = 0
    failed_network: int = 0
    failed_invalid_response: int = 0


class ScheduledApiRunner:
    """Coordinates: Sensors -> Assembler -> Validation -> HTTPX -> FastAPI."""

    def __init__(
        self,
        assembler: TelemetryAssembler,
        scheduler_config: SchedulerConfig,
        transport: HttpTelemetryTransport,
        on_delivery: Callable[[DeliveryResult], None] | None = None,
        on_error: Callable[[str, Any], None] | None = None,
    ) -> None:
        self.transport = transport
        self.delivery_stats = DeliveryStats()
        self._on_delivery = on_delivery
        self._on_error = on_error
        self.scheduler = SamplingScheduler(
            assembler=assembler,
            config=scheduler_config,
            on_record=self._handle_record,
            on_error=self._handle_scheduler_error,
        )

    def _handle_scheduler_error(self, kind: str, detail: Any) -> None:
        if self._on_error is not None:
            self._on_error(kind, detail)

    def _handle_record(self, record: dict[str, Any]) -> None:
        self.delivery_stats.attempted += 1
        result = self.transport.send(record)
        if result.ok:
            self.delivery_stats.delivered += 1
        elif result.error_type == "http_4xx":
            self.delivery_stats.failed_http_4xx += 1
        elif result.error_type == "http_5xx":
            self.delivery_stats.failed_http_5xx += 1
        elif result.error_type == "invalid_response":
            self.delivery_stats.failed_invalid_response += 1
        else:
            self.delivery_stats.failed_network += 1

        if self._on_delivery is not None:
            self._on_delivery(result)

    def run_sync(self, max_samples: int | None = None) -> tuple[SchedulerStats, DeliveryStats]:
        try:
            sched_stats = self.scheduler.run_sync(max_samples=max_samples)
        finally:
            self.transport.close()
        return sched_stats, self.delivery_stats

    def stop(self, timeout: float = 2.0) -> bool:
        stopped = self.scheduler.stop(timeout=timeout)
        self.transport.close()
        return stopped
