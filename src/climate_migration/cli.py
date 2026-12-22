"""Command-line interface for validation, analysis, training, and forecasting."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .data import load_records
from .engine import ClimateMigrationEngine
from .errors import ClimateMigrationError
from .schema import ClimateScenario


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="climate-migration",
        description="Validate and explore regional climate-migration observations.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (
        ("validate", "Validate a climate-migration CSV file."),
        ("analyze", "Summarize observations by region."),
        ("train", "Fit regional baseline models and report temporal holdout metrics."),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument(
            "dataset", type=Path, help="Path to the input CSV dataset."
        )
    forecast = commands.add_parser(
        "forecast", help="Forecast user-supplied future scenarios from a JSON file."
    )
    forecast.add_argument(
        "dataset", type=Path, help="Path to the historical CSV dataset."
    )
    forecast.add_argument(
        "scenarios", type=Path, help="JSON file containing a list of future scenarios."
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "validate":
            records = load_records(args.dataset)
            result = {
                "valid": True,
                "total_observations": len(records),
            }
        else:
            engine = ClimateMigrationEngine.from_csv(args.dataset)
            if args.command == "analyze":
                result = engine.summary()
            elif args.command == "train":
                result = engine.train()
            else:
                try:
                    payload = json.loads(
                        args.scenarios.read_text(encoding="utf-8")
                    )
                except (OSError, json.JSONDecodeError) as exc:
                    raise ClimateMigrationError(
                        f"Unable to read scenario JSON: {exc}"
                    ) from exc
                if not isinstance(payload, list):
                    raise ClimateMigrationError(
                        "Scenario JSON must contain a list of scenario objects."
                    )
                if not all(isinstance(item, dict) for item in payload):
                    raise ClimateMigrationError(
                        "Every item in scenario JSON must be an object."
                    )
                scenarios = [
                    ClimateScenario.from_mapping(item) for item in payload
                ]
                result = engine.forecast(scenarios)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (ClimateMigrationError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
