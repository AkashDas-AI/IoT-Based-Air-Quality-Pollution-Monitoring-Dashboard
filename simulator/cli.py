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
from .scheduler import (
    DEFAULT_SAMPLING_INTERVAL_SECONDS,
    MIN_DHT22_INTERVAL_SECONDS,
    SamplingScheduler,
    SchedulerConfig,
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
    return parser


def _emit_record(data: dict[str, Any]) -> None:
    print(json.dumps(data), flush=True)


def _emit_error(kind: str, detail: Any) -> None:
    print(f"Warning [{kind}]: {detail}", file=sys.stderr, flush=True)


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

        # Scheduled mode if --interval or --continuous is supplied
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
