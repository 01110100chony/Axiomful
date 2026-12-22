"""Precommit a randomized schedule or certify a complete fixed-horizon temporal run."""

import argparse
import csv
import json
from pathlib import Path
from random import SystemRandom

from axiom_portable import temporal as verifier


def write_schedule(file, rng):
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(verifier.HEADER)
    for cycle in range(1, verifier.CYCLES + 1):
        a, b = rng.sample(range(1, 11), 2)
        for slot in range(1, 11):
            role = "A" if slot == a else "B" if slot == b else "Q"
            writer.writerow([cycle, slot, role, ""])


def certify(schedule, observed):
    h, plan, log = verifier.reduce_records(schedule, observed)
    proof = dict(
        version=verifier.VERSION,
        schedule_sha256=plan,
        observed_sha256=log,
        histogram=h,
        numerators=list(map(str, verifier.numerators(h))),
    )
    return proof, verifier.inspect(proof, schedule, observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    plan = commands.add_parser("schedule", help="generate before acquisition and retain unchanged")
    plan.add_argument("--out", type=Path, required=True)
    finish = commands.add_parser("issue", help="use a blank schedule and a completed copy")
    for key in ("schedule", "observed", "out"):
        finish.add_argument("--" + key, type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "schedule":
            with args.out.open("x", encoding="utf8", newline="") as f:
                write_schedule(f, SystemRandom())
        else:
            data, result = certify(args.schedule, args.observed)
            with args.out.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(data, indent=2) + "\n")
            print(json.dumps(result, sort_keys=True))
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
