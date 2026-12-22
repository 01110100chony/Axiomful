"""Frozen inputs and pre-acquisition selectors for a held-out winner study."""

from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
OLD = runpy.run_path(str(HERE.parent / "discordance/design.py"))
CFG = json.loads((HERE / "protocol.json").read_bytes())
T, ALPHA = F(CFG["threshold"]), F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
ARMS = ("conditional", "direct", "guarded", "triage", "table", *ACTIONS)
CONTROLS = ("direct", "triage", "table", *ACTIONS)
GRID = (
    CFG["main"],
    CFG["costs"],
    range(CFG["steps"]),
    CFG["matrices"],
    [-1, 1],
    range(CFG["margin_min"], CFG["margin_max"] + 1),
)
S = CFG["feature_scale"]
C = CFG["coefficient_scale"]


def inputs():
    return {
        k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
        for k in ("protocol.json", "PROTOCOL.md", "model.json", "../discordance/model.json")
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
    n, c, h, (name, m), side, margin = [g[i] for g, i in zip(GRID, indices, strict=True)]
    return n, CFG["total"] - n, CFG["budget"], c, h, name, m, T + side * F(margin, 1000)


def population(matrix, theta, order, h):
    a = CFG["scale"]
    z = CFG["third"]
    x = [(1 - theta) * b / a for b in (a - z - h, h, z)] + [theta]
    r = [[F(v, 100) for v in matrix[i]] for i in order]
    q = [sum(v * w for v, w in zip(row, x, strict=True)) for row in r]
    if (
        min(x) < 0
        or min(map(min, r)) < 0
        or any(sum(c) != 1 for c in zip(*r))
        or sum(q) != 1
        or not 0 < theta < 1
    ):
        raise ValueError("invalid population")
    return r, q, x


def features(p):
    request = p["request"]
    m, c = [F(request["resolution_ticks"][k], 10**12) for k in ACTIONS]
    u = (m + c) / 2
    left, right = CFG["middle"]
    if not left <= 100 * u < right:
        return None
    initial = p["initial"]
    counts = initial["counts"]
    i = initial["region"]["rows"][0]
    row = [F(v, sum(col)) for v, col in zip(counts["cal"][i], zip(*counts["cal"]), strict=True)]
    L = OLD["OLD"]["L"]
    _, _, shift, _ = L["estimate"](counts, i, T, L["directions"](counts["cal"]))
    lo, hi = map(F, request["numerical"]["after"])
    location = (hi + lo - 2 * T) / (hi - lo)
    width = 20 * (hi - lo) - 3
    size = F(sum(counts["y"]) - 8192, 768)
    contrast = 8 * (row[3] - sum(row[:3]) / 3 - F(2, 3))
    gap = 5 * (m - c)
    proxy = (m - c) / (m + c - 2 * m * c)
    mid = 3 * (u - F(1, 2))
    leak = 15 * shift
    fields = [
        1,
        mid,
        gap,
        proxy,
        size,
        location,
        width,
        contrast,
        leak,
        mid * gap,
        mid * size,
        mid * leak,
        location * gap,
        location * leak,
        contrast * gap,
    ]
    return [round(S * v) for v in fields]


@lru_cache(maxsize=1)
def model():
    return json.loads((HERE / "model.json").read_bytes())


def logistic(z):
    with localcontext() as ctx:
        ctx.prec = 45
        return int((Decimal(10**12) / (1 + (-Decimal(z) / (C * S)).exp())).to_integral_value())


def choose(z, default):
    return default if z == 0 else "measure" if z > 0 else "calibrate"


def predict(f, default, coefficients):
    linear = {k: sum(x * y for x, y in zip(f, b, strict=True)) for k, b in coefficients.items()}
    actions = {k: choose(z, default) for k, z in linear.items()}
    q = logistic(linear["conditional"])
    confident = max(q, 10**12 - q) >= F(CFG["confidence"]) * 10**12
    actions["guarded"] = actions["conditional"] if confident else default
    return dict(features=f, linear=linear, measure_ticks=q, confident=confident), actions


def allocation(p):
    a = "failed" if "error" in p else p["request"]["action"]
    actions = dict.fromkeys(ARMS, a)
    if a not in ACTIONS:
        return {}, actions
    prev = OLD["predict"](p)
    actions.update(measure="measure", calibrate="calibrate", table=prev["gated"])
    f = features(p)
    scores = dict(middle=f is not None, ticks=p["request"]["resolution_ticks"], table=prev)
    if f is not None:
        out, selected = predict(f, a, model()["coefficients"])
        scores.update(out)
        actions.update(selected)
    return scores, actions
