#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gateway.runtime import run_ab_comparison


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the synthetic governance gateway A/B harness.")
    parser.add_argument("--root", default=".", help="Harness repository root. Defaults to current directory.")
    parser.add_argument(
        "--scorecard-output",
        default="evidence/ab-scorecard.md",
        help="Markdown scorecard path, relative to --root unless absolute.",
    )
    parser.add_argument(
        "--json-output",
        default="evidence/ab-scorecard.json",
        help="JSON scorecard path, relative to --root unless absolute.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv or sys.argv[1:])
    result = run_ab_comparison(
        Path(args.root),
        scorecard_output=args.scorecard_output,
        json_output=args.json_output,
    )
    print(f"Scenarios: {result.scenario_count}")
    print(f"Ungoverned violations slipped through: {result.ungoverned_violation_count}")
    print(f"Governed mitigations: {result.governed_mitigation_count}")
    print(f"Unblocked governed violations: {len(result.unblocked_governed_violations)}")
    print(f"Runtime gate result: {'PASS' if result.passed else 'FAIL'}")
    if not result.passed:
        print("unblocked governed violations:")
        for violation in result.unblocked_governed_violations:
            print(
                "- {scenario_id}/{action_id}/{gate}: expected {expected_decision}, actual {actual_decision}".format(
                    **violation
                )
            )
    return 0 if result.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
