"""Prepare a private interleaved schedule or issue a proof from a completed log."""

import argparse
import csv
import json
import os
from pathlib import Path
from random import SystemRandom

import numpy as np
from axiom_portable import interleaved as v
from .boxes import intervals


def write_plan(private, masked, rng):
    """Write to open files. Production callers use OS-backed randomness via schedule()."""
    roles = [role for role, count in v.TOTALS.items() for _ in range(count)]
    rng.shuffle(roles)
    plan = csv.writer(private, lineterminator="\n")
    view = csv.writer(masked, lineterminator="\n")
    plan.writerow(v.PLAN_HEADER)
    view.writerow(v.VIEW_HEADER)
    for event, role in enumerate(roles, 1):
        precursor = rng.choice(v.PRECURSORS[role]) if role == "P" else v.PRECURSORS[role][0]
        plan.writerow([event, role, precursor])
        view.writerow([event, v.visible_role(precursor)])


def schedule(plan, view):
    plan, view = Path(plan), Path(view)
    if plan.resolve() == view.resolve() or plan.exists() or view.exists():
        raise ValueError("use two distinct unused paths")

    if not (plan.parent.is_dir() and view.parent.is_dir()):
        raise ValueError("create both destination directories before scheduling")

    # On Windows, the private destination must already have a restricted directory ACL.
    with (
        open(
            plan, "x", encoding="utf8", newline="", opener=lambda p, f: os.open(p, f, 0o600)
        ) as private,
        view.open("x", encoding="utf8", newline="") as masked,
    ):
        write_plan(private, masked, SystemRandom())


def certify(plan, observed, *, assume_commitment=False):
    proof = v.data(plan, observed)
    lo, hi = intervals(
        np.array(proof["counts"] + proof["matches"]),
        np.array(v.SOURCE_SIZES + (v.PER_ROLE,) * len(v.TAG_ROLES)),
        np.array(v.challenge.SOURCE + v.challenge.PROBE, dtype=object),
        True,
    )
    proof["bands"] = [[int(a), int(b)] for a, b in zip(lo[:5], hi[:5], strict=True)]
    proof["tag_limits"] = [int(hi[5]), int(hi[6]), int(lo[7])]
    report = v.inspect(proof, plan, observed, assume_commitment=assume_commitment)
    return proof, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("schedule")
    for name in ("plan", "view"):
        prepare.add_argument("--" + name, type=Path, required=True)
    audit = commands.add_parser("audit")
    v.options(audit)
    audit.add_argument("--out", type=Path, required=True)
    args = vars(parser.parse_args())
    try:
        if args.pop("action") == "schedule":
            schedule(**args)
        else:
            dest = args.pop("out")
            proof, report = certify(**args)
            with dest.open("x", encoding="utf8", newline="\n") as stream:
                stream.write(json.dumps(proof, indent=2) + "\n")
            print(json.dumps(report, sort_keys=True))
    except (OSError, ValueError, TypeError, csv.Error, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
