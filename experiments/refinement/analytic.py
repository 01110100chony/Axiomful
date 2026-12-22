"""Post-study deterministic validation against exact elimination for two states."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys

from axiom.boxes import boxes
from axiom.certificate import infer_with_witnesses
from axiom.lp import InferenceError
from axiom.model import Sample
from axiom.refinement import refine_endpoint
from axiom_portable.verify import GRID, bound, require

LEVELS = (0, 5, 20, 50, 80, 95, 100)


def eliminate(response, measured):
    """Intersect the q0 interval with the image of each possible mass of state 1."""
    low, high = response
    left, right = measured
    a = [max(int(low[0, j]), GRID - int(high[1, j])) for j in range(2)]
    b = [min(int(high[0, j]), GRID - int(low[1, j])) for j in range(2)]
    u = max(int(left[0]), GRID - int(right[1]))
    v = min(int(right[0]), GRID - int(left[1]))
    if u > v or any(x > y for x, y in zip(a, b, strict=True)):
        return None
    lo, hi = F(0), F(1)
    # Each pair represents slope * x <= rhs.
    for slope, rhs in ((a[1] - a[0], v - a[0]), (b[0] - b[1], b[0] - u)):
        if slope > 0:
            hi = min(hi, F(rhs, slope))
        elif slope < 0:
            lo = max(lo, F(rhs, slope))
        elif rhs < 0:
            return None
    return (lo, hi) if lo <= hi else None


def validate():
    totals = Counter()
    gaps = []
    for y, j, k in product(LEVELS, repeat=3):
        counts = dict(y=[y, 100 - y], cal=[[j, k], [100 - j, 100 - k]])
        alpha = F(1, 40)
        truth = eliminate(*boxes(Sample.parse(counts, 1, alpha)))
        totals["tables"] += 1
        try:
            first, initial, _ = infer_with_witnesses(counts, 1, alpha)
        except InferenceError:
            require(truth is None, "abstention on a feasible table")
            totals["infeasible_rejected"] += 1
            continue
        require(truth is not None, "accepted empty interval")
        totals["feasible"] += 1
        for side, sign, old, true in zip(("lower", "upper"), (1, -1), initial, truth, strict=True):
            candidate = refine_endpoint(first, side)
            score = max(sign * old, bound(first, 2, 2, sign, candidate))
            gap = sign * true - score
            require(gap >= 0, "invalid refined bound")
            gaps.append(gap)
            totals["endpoints"] += 1
            totals["strictly_tighter"] += int(score > sign * old)
            totals["exact_after"] += int(gap == 0)
            totals["exact_before"] += int(old == true)
    return dict(levels=LEVELS, total_per_stream=100, **totals, max_residual=str(max(gaps)))


if __name__ == "__main__":
    report = validate()
    print(report)
    (Path(sys.argv[1]) / "analytic.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf8"
    )
