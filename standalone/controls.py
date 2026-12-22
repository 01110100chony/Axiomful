"""Portable checker for the fixed AXIOM paired-control experiment. Needs verify.py beside it."""

import argparse
from fractions import Fraction as F
import json
from pathlib import Path
import sys

if __package__:
    from . import verify as core
else:
    # Isolated Python (-I -S) has no local package on the import path.
    import runpy
    from types import SimpleNamespace

    core = SimpleNamespace(**runpy.run_path(str(Path(__file__).with_name("verify.py"))))

VERSION = "axiom/paired-1"
MODES = ("ordinary", "fixed", "shared")
RATES = (F(3, 200), F(1, 200), F(1, 200))
GRID = core.GRID


def samples(counts):
    core.require(core.dimensions(counts) == (2, 2), "binary experiment required")
    y = counts["y"]
    a, b = zip(*counts["cal"], strict=True)
    n, h = sum(y), sum(a)
    core.require(
        h == sum(b) and (n, h) in {(4608, 256), (4096, 512), (3072, 1024)}, "unregistered design"
    )
    return ((y[0], n), (a[0], h), (b[0], h))


def interpret(boxes, mode):
    """Invert a simultaneous band with a certified positive response contrast."""
    core.require(mode in MODES, "invalid mode")
    (ql, qu), (al, au), (bl, bu) = boxes
    loss = [str(F(GRID - au + bl, GRID)), str(F(GRID - al + bu, GRID))]
    out = dict(contrast_loss=loss, interval=None, decision="inconclusive")
    if al <= bu:
        return dict(out, status="order_unresolved")
    if qu < bl or ql > au:
        return dict(out, status="incompatible", decision=None)
    lo = max(F(0), F(ql - bu, au - bu))
    hi = min(F(1), F(qu - bl, al - bl))
    core.require(lo <= hi, "invalid projection")
    width = F(1, 40) if mode == "fixed" else F(0)
    if lo > F(1, 2) + width:
        out["decision"] = "above"
    elif hi <= F(1, 2) - width:
        out["decision"] = "at_or_below"
    # Offline estimates refer to the effective population before correction.
    return dict(out, interval=[str(lo), str(hi)], status="compatible")


def inspect(data, counts, mode):
    """Pin both the counts and intended design externally. No trust in stored conclusions."""
    core.fields(data, "version mode counts boxes")
    core.require(data["version"] == VERSION and data["mode"] == mode, "wrong version or mode")
    observed = samples(data["counts"])
    samples(counts)
    core.require(counts == data["counts"], "counts mismatch")
    boxes = core.vector(data["boxes"], 3, "boxes")
    for box, (k, n), rate in zip(boxes, observed, RATES, strict=True):
        lo, hi = core.vector(box, 2, "interval")
        core.check_box(k, n, lo, hi, rate)
    result = interpret(boxes, mode)
    return dict(
        verified=True,
        mode=mode,
        counts_sha256=core.digest(counts),
        alpha="1/20",
        threshold="1/2",
        target=0,
        interval_population="source" if mode == "shared" else "effective",
        **result,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proof", type=Path)
    parser.add_argument("--counts", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=MODES)
    args = parser.parse_args()
    try:
        result = inspect(core.load(args.proof), core.load(args.counts), args.mode)
    except (ValueError, OSError, TypeError, RecursionError) as error:
        print(f"Rejected paired proof: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 3 if result["status"] == "incompatible" else 0


if __name__ == "__main__":
    sys.exit(main())
