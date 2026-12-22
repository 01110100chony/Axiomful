"""Frozen populations and baseline composition scores."""

from fractions import Fraction as F
import runpy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
legacy = runpy.run_path(str(HERE.parent / "transition/design.py"))
CFG = json.loads((HERE / "protocol.json").read_bytes())
T = F(CFG["threshold"])
ALPHA = F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
ARMS = ("weighted", "triage", "row", "full", *ACTIONS)
PAIRS = tuple(("weighted", a) for a in ARMS[1:]) + (
    ("full", "row"),
    ("full", "triage"),
    ("triage", "measure"),
    ("triage", "calibrate"),
)
GRID = (
    CFG["main"],
    CFG["budgets"],
    list(CFG["mixtures"]),
    CFG["matrices"],
    [-1, 1],
    CFG["margins"],
)


def inputs():
    return {
        k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
        for k in ("protocol.json", "PROTOCOL.md")
    }


def labels():
    return [f"part_{i:02d}" for i in range(CFG["shards"])]


def scenario(indices):
    if (
        type(indices) is not list
        or len(indices) != len(GRID)
        or any(type(i) is not int or not 0 <= i < len(a) for i, a in zip(indices, GRID))
    ):
        raise ValueError("invalid design index")
    n, b, mix, (name, matrix), side, margin = [a[i] for a, i in zip(GRID, indices, strict=True)]
    return n, CFG["total"] - n, b, mix, name, matrix, T + side * F(margin, 1000)


def population(matrix, theta, order, mix):
    r = [[F(x, 100) for x in matrix[i]] for i in order]
    weights = CFG["mixtures"][mix]
    x = [(1 - theta) * a / sum(weights) for a in weights] + [theta]
    q = [sum(a * b for a, b in zip(row, x, strict=True)) for row in r]
    if (
        min(x) < 0
        or min(map(min, r)) < 0
        or any(sum(c) != 1 for c in zip(*r))
        or sum(q) != 1
        or not 0 < theta < 1
    ):
        raise ValueError("invalid population")
    return r, q


def masses(counts):
    """Cramer's rule for balanced calibration, then positive part and normalization."""
    cal, y = counts["cal"], counts["y"]
    values = []
    for j in range(4):
        other = [i for i in range(4) if i != j]
        w = legacy["cofactors"]([[row[i] for i in other] for row in cal])
        column = [row[j] for row in cal]
        den = sum(a * b for a, b in zip(w, column, strict=True))
        if not den:
            return None
        num = sum(a * b for a, b in zip(w, y, strict=True))
        values.append(max(F(0), F(num * sum(column), den * sum(y))))
    return [v / sum(values) for v in values]


def allocation(p):
    scores, actions = legacy["allocation"](p)
    actions["weighted"] = actions["triage"]
    if actions["triage"] not in ACTIONS:
        return scores, actions
    first = p["initial"]
    x = masses(first["counts"])
    if x is None:
        scores.update(masses=None, weighted=None)
        return scores, actions
    w = legacy["cofactors"](first["counts"]["cal"])

    def spread(s):
        return sum(
            v * legacy["width"](w, a, b, s["grid"])
            for v, a, b in zip(x, zip(*s["R"][0]), zip(*s["R"][1]), strict=True)
        )

    main = scores["full"][0] // 4
    cal = spread(first) - spread(p["forecasts"]["calibrate"]["projection"])
    scores.update(masses=list(map(str, x)), weighted=[str(main), str(cal)])
    if main != cal:
        actions["weighted"] = "measure" if main > cal else "calibrate"
    return scores, actions
