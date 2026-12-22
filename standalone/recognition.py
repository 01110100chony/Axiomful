"""Reconstruct a fixed-horizon source interval under an external recognition bound."""

import argparse
import csv
from fractions import Fraction as F
import json
from pathlib import Path
import sys

if __package__:
    from . import blind
else:
    import runpy
    from types import SimpleNamespace

    blind = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("blind.py"))))

core = blind.core
VERSION = "axiom/recognition-1"
SIZES = (3072, 512, 512, 512, 512)
TAILS = tuple(F(k, 800) for k in (12, 1, 1, 3, 3))
GRID = core.GRID


def totals(codes):
    return [sum(k >> 4 for k in codes), *(sum((k >> j) & 1 for k in codes) for j in (3, 2, 1, 0))]


def expand(hidden, visible, cap):
    lo, hi = hidden
    a, b = visible
    if cap == 1:
        # A full mixture can still be informative for disjoint hidden/visible bands.
        return (F(0) if lo <= b else lo, F(1) if hi >= a else hi)
    odds = cap / (1 - cap)
    return (max(F(0), lo - odds * max(0, b - lo)), min(F(1), hi + odds * max(0, hi - a)))


def project(boxes, cap):
    core.require(type(cap) is F and 0 <= cap <= 1, "invalid external recognition bound")
    core.vector(boxes, 5, "bands")
    rates = []
    for pair in boxes:
        lo, hi = core.vector(pair, 2, "band")
        core.integer(lo, GRID, "lower")
        core.integer(hi, GRID, "upper", lo)
        rates.append((F(lo, GRID), F(hi, GRID)))
    (ql, qu), a, b, c, d = rates
    cl, cu = expand(c, a, cap)
    dl, du = expand(d, b, cap)
    left, right = F(0), F(1)
    for slope, rhs in ((cl - dl, qu - dl), (du - cu, du - ql)):
        if slope > 0:
            right = min(right, rhs / slope)
        elif slope < 0:
            left = max(left, rhs / slope)
        elif rhs < 0:
            return None
    return None if left > right else (left, right)


def decide(interval):
    if interval is not None:
        lo, hi = interval
        if lo > F(1, 2):
            return "above"
        if hi <= F(1, 2):
            return "at_or_below"
    return "inconclusive"


def inspect(proof, plan, observed, *, recognition_max=None):
    core.fields(proof, "version plan_sha256 observed_sha256 counts bands")
    core.require(proof["version"] == VERSION, "unsupported version")
    codes, p, h = blind.records(plan, observed)
    core.require(proof["plan_sha256"] == p and proof["observed_sha256"] == h, "wrong inputs")
    actual = totals(codes)
    reported = core.vector(proof["counts"], 5, "channels")
    boxes = core.vector(proof["bands"], 5, "bands")
    for k, y, n, box, tail in zip(actual, reported, SIZES, boxes, TAILS, strict=True):
        core.require(k == core.integer(y, n, "count"), "count mismatch")
        lo, hi = core.vector(box, 2, "band")
        core.check_box(k, n, lo, hi, tail)
    _, alert = blind.scan(codes)
    cap = None if recognition_max is None else core.decimal(recognition_max)
    interval = None if cap is None else project(boxes, cap)
    status = (
        "bound_required" if cap is None else "incompatible" if interval is None else "conditional"
    )
    return dict(
        verified=True,
        observations=sum(SIZES),
        cycles=512,
        target=0,
        threshold="1/2",
        conditional_error_limit="1/20",
        recognition_max=None if cap is None else str(cap),
        status=status,
        decision=decide(interval),
        interval=None if interval is None else list(map(str, interval)),
        control_alert=bool(alert),
        alert_cycle=alert or None,
        model_verified=False,
        recognition_bound_verified=False,
        randomization_verified=False,
        plan_sha256=p,
        observed_sha256=h,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--observed", type=Path, required=True)
    parser.add_argument(
        "--recognition-max",
        help="Assume the mixture model and an external bound in [0,1] on both recognition probabilities",
    )
    args = parser.parse_args()
    try:
        result = inspect(
            core.load(args.proof), args.plan, args.observed, recognition_max=args.recognition_max
        )
        print(json.dumps(result, sort_keys=True))
    except (ValueError, TypeError, OSError, csv.Error, RecursionError) as exc:
        print(f"Rejected recognition evidence: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
