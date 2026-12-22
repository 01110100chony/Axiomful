"""Generate a private assignment and a masked view, or audit a complete experiment."""

import argparse
import csv
import json
from pathlib import Path
from random import SystemRandom

from axiom_portable import blind as verifier


def write_plan(private, view, rng, *, cycles=verifier.CYCLES):
    key = csv.writer(private, lineterminator="\n")
    public = csv.writer(view, lineterminator="\n")
    for writer in (key, public):
        writer.writerow(verifier.design.HEADER)
    for t in range(1, cycles + 1):
        controls = dict(zip(rng.sample(range(1, 11), 4), "ABCD", strict=True))
        for j in range(1, 11):
            role = controls.get(j, "Q")
            key.writerow([t, j, role, ""])
            public.writerow([t, j, verifier.visible(role), ""])


def audit(plan, observed, *, assume_shared=False):
    codes, p, h = verifier.records(plan, observed)
    hit, alarm = verifier.scan(codes)
    proof = dict(
        version=verifier.VERSION,
        plan_sha256=p,
        observed_sha256=h,
        cycles=codes,
        first_signed=hit,
        alarm_cycle=alarm,
    )
    return proof, verifier.inspect(proof, plan, observed, assume_shared=assume_shared)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    schedule = commands.add_parser(
        "schedule", help="keep the plan private and send only the masked view to the detector"
    )
    for key in ("plan", "view"):
        schedule.add_argument("--" + key, type=Path, required=True)
    check = commands.add_parser("audit", help="replay a complete private plan and masked readouts")
    for key in ("plan", "observed", "out"):
        check.add_argument("--" + key, type=Path, required=True)
    check.add_argument(
        "--assume-shared-path",
        action="store_true",
        help="Assume Q, C and D share a response with nonnegative contrast.",
    )
    args = parser.parse_args()
    try:
        if args.action == "schedule":
            if args.plan.resolve() == args.view.resolve() or args.view.exists():
                raise ValueError("use two distinct unused paths")
            with (
                args.plan.open("x", encoding="utf8", newline="") as private,
                args.view.open("x", encoding="utf8", newline="") as view,
            ):
                write_plan(private, view, SystemRandom())
        else:
            proof, report = audit(args.plan, args.observed, assume_shared=args.assume_shared_path)
            with args.out.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(proof, indent=2) + "\n")
            print(json.dumps(report, sort_keys=True))
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
