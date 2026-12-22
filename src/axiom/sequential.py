"""Prepare a private schedule or decide whether to acquire another complete ten-slot cycle."""

import argparse
import csv
import json
from math import prod
from pathlib import Path
from random import SystemRandom

from axiom.temporal import write_schedule
from axiom_portable import sequential as verifier


def checkpoint(schedule, observed):
    scores, plan, log = verifier.read_prefix(schedule, observed)
    proof = dict(
        version=verifier.VERSION,
        schedule_sha256=plan,
        observed_sha256=log,
        scores=scores,
        numerators=[str(prod(16 + sign * s for s in scores)) for sign in (1, -1)],
    )
    return proof, verifier.inspect(proof, schedule, observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    plan = commands.add_parser("schedule", help="generate once and conceal future assignments")
    plan.add_argument("--out", type=Path, required=True)
    step = commands.add_parser("step", help="replay the entire observed prefix through this cycle")
    for key in ("schedule", "observed", "out"):
        step.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "schedule":
            with args.out.open("x", encoding="utf8", newline="") as f:
                write_schedule(f, SystemRandom())
        else:
            proof, result = checkpoint(args.schedule, args.observed)
            with args.out.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(proof, indent=2) + "\n")
            print(json.dumps(result, sort_keys=True))
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
