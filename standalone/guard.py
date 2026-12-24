"""Two-look calibration guard for binary command mixtures. Standard library only."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import sys

if __package__:
    from . import verify as v
else:
    import runpy
    from types import SimpleNamespace

    v = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("verify.py"))))

G = v.GRID
RATE = F(1, 280)
UNCLEAR = "inconclusive"


def settings(plan):
    v.fields(plan, "source history pilot total threshold tolerance max_gap")
    n, m, h, t = [
        v.integer(plan[key], v.MAX_COUNT, key, 1) for key in ("source", "history", "pilot", "total")
    ]
    v.require(h <= t, "pilot cannot exceed total")
    threshold = v.decimal(plan["threshold"])
    delta = v.decimal(plan["tolerance"])
    gap = v.decimal(plan["max_gap"]) * G
    v.require(gap.denominator == 1, "max_gap must be on the 1e-10 grid")
    return n, m, h, t, threshold, delta, int(gap)


def pair(values, n, key):
    return tuple(v.integer(k, n, key) for k in v.vector(values, 2, key))


def bands(counts, n):
    return tuple(v.binary_band(k, n, RATE) for k in counts)


def distance(old, now):
    """Extrema of the maximum absolute change over two rectangular regions."""
    lo = hi = 0
    for (a, b), (c, d) in zip(old, now, strict=True):
        lo = max(lo, a - d, c - b)
        hi = max(hi, b - c, d - a)
    return lo, hi


def classify(change, delta):
    if change is None:
        return "conflict"
    low, high = change
    if low > G * delta:
        return "exceeded"
    if high <= G * delta:
        return "within"
    return "unresolved"


def assess(q, old, pilot, full, gap, threshold):
    """Return drift bounds in ticks, interval as fractions, and an audit disposition."""
    current = pilot
    if full is not None:
        current = tuple((max(a, c), min(b, d)) for (a, b), (c, d) in zip(pilot, full, strict=True))
        if any(a > b for a, b in current):
            return None, None, "control_conflict"
    change = distance(old, current)
    allowed = [(max(0, a - gap), min(G, b + gap)) for a, b in current]
    iv = v.binary_project(q, *allowed, 0)
    if iv is None:
        return change, None, "source_conflict"
    return change, iv, v.decide(*iv, threshold)


def look(q, old, pilot, full, gap, threshold, delta):
    change, iv, result = assess(q, old, pilot, full, gap, threshold)
    return {
        "drift_ticks": list(change) if change is not None else None,
        "difference_detected": change[0] > 0 if change is not None else None,
        "tolerance_status": classify(change, delta),
        "interval": [str(x) for x in iv] if iv is not None else None,
        "result": result,
    }


def evaluate(plan, data, increment=None, *, assume_model=False):
    n, m, h, t, threshold, delta, gap = settings(plan)
    v.require(type(assume_model) is bool, "invalid model flag")
    v.fields(data, "source history pilot")
    y = v.integer(data["source"], n, "source")
    history = pair(data["history"], m, "history")
    start = pair(data["pilot"], h, "pilot")
    q = v.binary_band(y, n, RATE)
    old = bands(history, m)
    pilot = bands(start, h)
    full = None
    looks = [look(q, old, pilot, None, gap, threshold, delta)]
    if increment is not None:
        v.require(h < t and looks[0]["result"] == UNCLEAR, "no top-up requested")
        v.fields(increment, "additional")
        extra = pair(increment["additional"], t - h, "additional")
        full = bands([i + j for i, j in zip(start, extra, strict=True)], t)
        looks.append(look(q, old, pilot, full, gap, threshold, delta))
    last = looks[-1]
    result = last["result"]
    disposition = last["tolerance_status"]
    history_action = {
        "exceeded": "retire",
        "within": "within_tolerance",
        "unresolved": "quarantine",
        "conflict": "quarantine",
    }[disposition]
    decision = UNCLEAR
    requested = 0
    if not assume_model:
        action = "assumptions_required"
        history_action = "quarantine"
    elif result in ("above", "at_or_below"):
        action = "use_current"
        decision = result
    elif result == UNCLEAR and full is None and h < t:
        action = "recalibrate"
        requested = t - h
    else:
        action = "withhold"
    return dict(
        version="axiom/calibration-guard",
        target=0,
        grid=G,
        tail=[1, 280],
        plan_sha256=v.digest(plan),
        input_sha256=v.digest(data),
        increment_sha256=v.digest(increment) if increment is not None else None,
        model_asserted=assume_model,
        assumptions_verified=False,
        bands_ticks=dict(
            source=list(q),
            history=list(map(list, old)),
            pilot=list(map(list, pilot)),
            cumulative=None if full is None else list(map(list, full)),
        ),
        conditional_looks=looks,
        history_action=history_action,
        decision=decision,
        action=action,
        interval=last["interval"] if assume_model and action != "recalibrate" else None,
        additional_per_state=requested,
        controls_used=2 * (t if full else h),
    )


def commands(parser):
    parser.add_argument("plan", type=Path)
    parser.add_argument("counts", type=Path)
    parser.add_argument("--increment", type=Path, help="additional control block only")
    parser.add_argument(
        "--assume-model",
        action="store_true",
        help="assert preplanned binomial laws and justified source/control gap",
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--out", type=Path, help="new file for the complete report")
    group.add_argument("--check", type=Path, help="compare against a saved report")


def execute(args):
    plan, data = v.load(args.plan), v.load(args.counts)
    more = v.load(args.increment) if args.increment is not None else None
    if args.increment is not None:
        v.require(type(more) is dict, "expected increment object")
    report = evaluate(plan, data, more, assume_model=args.assume_model)
    if args.check is not None:
        saved = v.load(args.check)
        v.require(
            json.dumps(saved, sort_keys=True) == json.dumps(report, sort_keys=True),
            "report does not match external inputs and model flag",
        )
    if args.out is not None:
        with args.out.open("x", encoding="utf8", newline="\n") as out:
            json.dump(report, out, indent=2)
            out.write("\n")
    print(json.dumps(report))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands(parser)
    try:
        execute(parser.parse_args())
    except (ValueError, OSError, RecursionError) as error:
        print(f"calibration guard: {error}", file=sys.stderr)
        sys.exit(2)
