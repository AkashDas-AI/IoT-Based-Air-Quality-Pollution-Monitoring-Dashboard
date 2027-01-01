"""Command-line entry point for standalone virtual sensor acquisition.

Emits simulated JSON Lines telemetry to stdout (no backend/DB coupling).
Project Author: Akash Das
"""

from __future__ import annotations

import argparse
import json
import sys

from .assembler import TelemetryAssembler
from .config import DEFAULT_DEVICE_ID, DEFAULT_SCENARIO, SimulatorConfig
from .scenarios import list_scenarios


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
        help="Number of telemetry records to generate. Default: 5.",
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
    return parser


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
        records = assembler.generate_batch(count=args.count)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    for record in records:
        print(json.dumps(record.to_dict()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
