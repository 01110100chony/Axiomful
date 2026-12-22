"""Replay complete cycles up to the first crossing. Keep temporal.py and verify.py beside this file."""

import argparse
import csv
import json
from pathlib import Path
import sys

if __package__:
    from . import temporal as design
else:
    import runpy
    from types import SimpleNamespace

    design = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("temporal.py"))))

core = design.core
VERSION = "axiom/sequential-1"
CAP = design.CYCLES


def read_prefix(schedule, observed):
    planned, plan = design.read_csv(schedule)
    actual, log = design.read_csv(observed)
    scores = []
    for t in range(1, CAP + 1):
        roles = []
        for j in range(1, design.SLOTS + 1):
            row = next(planned, None)
            core.require(
                row is not None
                and len(row) == 4
                and row[:2] == [str(t), str(j)]
                and row[2] in design.ROLES
                and row[3] == "",
                f"invalid schedule at cycle {t} slot {j}",
            )
            roles.append(row[2])
        core.require(roles.count("A") == roles.count("B") == 1, "invalid cycle allocation")
        row = next(actual, None)
        if row is None:
            # Still validate every future row of the committed schedule.
            continue
        score = 0
        for j, role in enumerate(roles, 1):
            if j > 1:
                row = next(actual, None)
            core.require(
                row is not None
                and len(row) == 4
                and row[:3] == [str(t), str(j), role]
                and row[3] in ("0", "1"),
                f"invalid observation at cycle {t} slot {j}",
            )
            if row[3] == "0":
                score += 1 if role == "Q" else -4
        scores.append(score)
    core.require(next(planned, None) is None and next(actual, None) is None, "extra rows")
    return scores, plan, log


def scan(scores):
    """Return first stop time/direction and products there, or current checkpoint."""
    core.require(type(scores) is list and len(scores) <= CAP, "invalid path length")
    pos = neg = 1
    cut = design.LIMIT
    for t, d in enumerate(scores, 1):
        core.integer(d, 8, "score", -8)
        pos *= design.DEN + d
        neg *= design.DEN - d
        cut *= design.DEN
        core.require(min(pos, neg) < cut, "opposite crossings")
        if pos >= cut or neg >= cut:
            return t, "above" if pos >= cut else "at_or_below", (pos, neg)
    return len(scores), "inconclusive" if len(scores) == CAP else None, (pos, neg)


def inspect(proof, schedule, observed):
    core.fields(proof, "version schedule_sha256 observed_sha256 scores numerators")
    core.require(proof["version"] == VERSION, "unsupported version")
    scores, plan, log = read_prefix(schedule, observed)
    core.require(
        proof["schedule_sha256"] == plan and proof["observed_sha256"] == log,
        "schedule or observations changed",
    )
    given = core.vector(proof["scores"], len(scores), "scores")
    for d, expected in zip(given, scores, strict=True):
        core.require(core.integer(d, 8, "score", -8) == expected, "score mismatch")
    n, decision, values = scan(scores)
    core.require(n == len(scores), "observations after first stop")
    core.require(proof["numerators"] == list(map(str, values)), "incorrect products")
    return dict(
        verified=True,
        cycles=n,
        observations=n * design.SLOTS,
        cap=CAP,
        target=0,
        threshold="1/2",
        alpha="1/20",
        action="continue" if decision is None else "stop",
        next_cycle=n + 1 if decision is None else None,
        decision=decision,
        schedule_sha256=plan,
        observed_sha256=log,
        randomization_verified=False,
        physical_model_verified=False,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--schedule", type=Path, required=True)
    parser.add_argument("--observed", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(
            json.dumps(inspect(core.load(args.proof), args.schedule, args.observed), sort_keys=True)
        )
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        print(f"Rejected sequential proof: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
