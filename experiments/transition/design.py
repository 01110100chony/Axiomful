"""Frozen populations and two exact directional contraction scores."""

from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
T = F(CFG["threshold"])
ALPHA = F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
ARMS = ("triage", "row", "full", *ACTIONS)
PAIRS = (
    ("full", "row"),
    ("full", "triage"),
    ("full", "measure"),
    ("full", "calibrate"),
    ("triage", "measure"),
    ("triage", "calibrate"),
)
PANELS = ("pooled", *CFG["geometries"])
B = CFG["budget"]


def inputs():
    return {
        k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
        for k in ("protocol.json", "PROTOCOL.md")
    }


def labels():
    return [f"part_{i:02d}" for i in range(CFG["shards"])]


def scenario(indices):
    grid = (CFG["main"], CFG["matrices"], CFG["geometries"], [-1, 1], CFG["margins"])
    if (
        type(indices) is not list
        or len(indices) != 5
        or any(type(i) is not int or not 0 <= i < len(a) for i, a in zip(indices, grid))
    ):
        raise ValueError("invalid design index")
    n, (name, h, m), geometry, side, margin = [a[i] for a, i in zip(grid, indices)]
    r = [row.copy() for row in m]
    if geometry == "tilted":
        for i, step in ((1, h), (3, -h)):
            r[i][0] += step
            r[i][1] -= step
    theta = T + side * F(margin, 1000)
    return n, CFG["total"] - n, name, geometry, r, theta


def population(matrix, theta, order):
    r = [[F(x, 100) for x in matrix[i]] for i in order]
    q = [sum(row[:3]) * (1 - theta) / 3 + theta * row[3] for row in r]
    if (
        min(map(min, r)) < 0
        or any(sum(c) != 1 for c in zip(*r))
        or sum(q) != 1
        or not 0 < theta < 1
    ):
        raise ValueError("invalid population")
    return r, q


def cofactors(cal):
    def minor(skip):
        (a, b, c), (d, e, f), (g, h, i) = [r[:3] for j, r in enumerate(cal) if j != skip]
        return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)

    return [(-1) ** (i + 3) * minor(i) for i in range(4)]


def width(w, lo, hi, grid):
    """Range of the linear functional in integer grid units."""
    order = sorted(range(4), key=w.__getitem__)

    def fill(indices):
        left = grid - sum(lo)
        if left < 0:
            raise ValueError("empty simplex box")
        total = 0
        for i in indices:
            if hi[i] < lo[i]:
                raise ValueError("inverted interval")
            mass = min(left, hi[i] - lo[i])
            total += mass * w[i]
            left -= mass
        if left:
            raise ValueError("empty simplex box")
        return total

    return fill(reversed(order)) - fill(order)


def score(p, w):
    first = p["initial"]
    m = p["forecasts"]["measure"]["projection"]
    c = p["forecasts"]["calibrate"]["projection"]

    def main(s):
        return width(w, *s["q"], s["grid"])

    def calibration(s):
        return sum(
            width(w, a, b, s["grid"]) for a, b in zip(zip(*s["R"][0]), zip(*s["R"][1]), strict=True)
        )

    return [4 * (main(first) - main(m)), calibration(first) - calibration(c)]


def allocation(p):
    a = "failed" if "error" in p else p["request"]["action"]
    if a not in ACTIONS:
        return {}, dict.fromkeys(ARMS, a)
    first = p["initial"]
    cal = first["counts"]["cal"]
    j = first["region"]["rows"][0]
    w = cofactors(cal)
    det = sum(w[i] * cal[i][3] for i in range(4))
    row = score(p, [int(i == j) for i in range(4)])
    full = score(p, w) if det else None

    def choose(s):
        if not s or s[0] == s[1]:
            return a
        return "measure" if s[0] > s[1] else "calibrate"

    return dict(determinant=det, row=row, full=full), dict(
        triage=a, row=choose(row), full=choose(full), measure="measure", calibrate="calibrate"
    )
