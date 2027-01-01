"""Command-line entry point for standalone virtual sensor acquisition.

Emits simulated JSON Lines telemetry to stdout (no backend/DB coupling).
Supports instant batch mode (Task 1 compatible) and scheduled mode (Task 3).

Project Author: Akash Das
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from .assembler import TelemetryAssembler
from .config import DEFAULT_DEVICE_ID, DEFAULT_SCENARIO, SimulatorConfig
from .scenarios import list_scenarios
from .runner import ScheduledApiRunner
from .scheduler import (
    DEFAULT_SAMPLING_INTERVAL_SECONDS,
    MIN_DHT22_INTERVAL_SECONDS,
    SamplingScheduler,
    SchedulerConfig,
)
from .transport import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_MAX_RETRIES,
    DeliveryResult,
    HttpTelemetryTransport,
    TransportConfig,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Generate simulated air quality telemetry records matching the "
            "approved flat JSON contract (NOT physical sensor output)."
        )
    )
    parser.add_argument(
        "--scenario",
        default=DEFAULT_SCENARIO,
        help=f"Simulation scenario ({', '.join(list_scenarios())}). Default: {DEFAULT_SCENARIO}.",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=5,
        help="Number of telemetry records to generate (ignored with --continuous). Default: 5.",
    )
    parser.add_argument(
        "--device-id",
        default=DEFAULT_DEVICE_ID,
        help=f"Virtual device identifier. Default: {DEFAULT_DEVICE_ID}.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional integer seed for deterministic output.",
    )
    parser.add_argument(
        "--missing-rate",
        type=float,
        default=0.0,
        help="Probability [0.0..1.0] of emitting null for a sensor read. Default: 0.0.",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=None,
        help=(
            "Enable scheduled acquisition with sampling interval in seconds "
            f"(default when --continuous is set: {DEFAULT_SAMPLING_INTERVAL_SECONDS}s; "
            f"DHT22 minimum: {MIN_DHT22_INTERVAL_SECONDS}s)."
        ),
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Continuously emit validated records at --interval until Ctrl+C.",
    )
    parser.add_argument(
        "--allow-fast-interval",
        action="store_true",
        help="Allow intervals below DHT22 2.0s minimum for software-only fast testing.",
    )
    parser.add_argument(
        "--api-url",
        default=None,
        help=(
            "Optional FastAPI base URL or full ingestion URL "
            "(e.g., http://127.0.0.1:8000; /api/v1/readings is appended automatically if omitted)."
        ),
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_HTTP_TIMEOUT_SECONDS,
        help=f"HTTP request timeout in seconds. Default: {DEFAULT_HTTP_TIMEOUT_SECONDS}.",
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=DEFAULT_MAX_RETRIES,
        help=f"Bounded retries for transient HTTP errors. Default: {DEFAULT_MAX_RETRIES}.",
    )
    return parser


def _emit_record(data: dict[str, Any]) -> None:
    print(json.dumps(data), flush=True)


def _emit_error(kind: str, detail: Any) -> None:
    print(f"Warning [{kind}]: {detail}", file=sys.stderr, flush=True)


def _emit_delivery(result: DeliveryResult) -> None:
    payload = {
        "ok": result.ok,
        "status_code": result.status_code,
        "attempts": result.attempts,
        "error_type": result.error_type,
        "error_message": result.error_message,
    }
    print(json.dumps(payload), flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = SimulatorConfig(
            device_id=args.device_id,
            scenario=args.scenario,
            seed=args.seed,
            missing_probability=args.missing_rate,
        )
        assembler = TelemetryAssembler(config)

        # Scheduled HTTP API delivery mode when --api-url is provided
        if args.api_url is not None:
            interval = (
                args.interval
                if args.interval is not None
                else DEFAULT_SAMPLING_INTERVAL_SECONDS
            )
            sched_cfg = SchedulerConfig(
                interval_seconds=interval,
                enforce_dht22_min_interval=not args.allow_fast_interval,
            )
            transport_cfg = TransportConfig(
                endpoint_url=args.api_url,
                timeout_seconds=args.timeout,
                max_retries=args.retries,
            )
            max_samples = None if args.continuous else args.count
            runner = ScheduledApiRunner(
                assembler=assembler,
                scheduler_config=sched_cfg,
                transport=HttpTelemetryTransport(transport_cfg),
                on_delivery=_emit_delivery,
                on_error=_emit_error,
            )
            try:
                runner.run_sync(max_samples=max_samples)
            except KeyboardInterrupt:
                runner.stop()
                return 0
            return 0

        # Scheduled stdout mode if --interval or --continuous is supplied
        if args.interval is not None or args.continuous:
            interval = (
                args.interval
                if args.interval is not None
                else DEFAULT_SAMPLING_INTERVAL_SECONDS
            )
            sched_cfg = SchedulerConfig(
                interval_seconds=interval,
                enforce_dht22_min_interval=not args.allow_fast_interval,
            )
            max_samples = None if args.continuous else args.count
            scheduler = SamplingScheduler(
                assembler=assembler,
                config=sched_cfg,
                on_record=_emit_record,
                on_error=_emit_error,
            )
            try:
                scheduler.run_sync(max_samples=max_samples)
            except KeyboardInterrupt:
                scheduler.stop()
                return 0
            return 0

        # Task 1 compatible instant batch mode
        records = assembler.generate_batch(count=args.count)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    for record in records:
        print(json.dumps(record.to_dict()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
