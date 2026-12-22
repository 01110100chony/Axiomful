"""Observable-only features, frozen regressions and held-out design."""

from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
L = runpy.run_path(str(HERE.parents[1] / "standalone/leakage.py"))
OLD = runpy.run_path(str(HERE.parent / "mixture/design.py"))
T, ALPHA = F(CFG["threshold"]), F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
ARMS = ("augmented", "base", "triage", "weighted", *ACTIONS)
PAIRS = tuple(("augmented", a) for a in ARMS[1:]) + (("triage", "measure"), ("triage", "calibrate"))
GRID = (CFG["main"], range(CFG["steps"]), CFG["matrices"], [-1, 1], CFG["margins"])
S = CFG["feature_scale"]


def inputs():
    return {
        k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
        for k in ("protocol.json", "PROTOCOL.md", "model.json")
    }


def labels():
    return [f"part_{i:02d}" for i in range(CFG["shards"])]


def scenario(indices):
    if (
        type(indices) is not list
        or len(indices) != len(GRID)
        or any(type(i) is not int or not 0 <= i < len(g) for i, g in zip(indices, GRID))
    ):
        raise ValueError("invalid design index")
    n, h, (name, matrix), side, margin = [g[i] for g, i in zip(GRID, indices, strict=True)]
    return n, CFG["total"] - n, CFG["budget"], h, name, matrix, T + side * F(margin, 1000)


def population(matrix, theta, order, h):
    r = [[F(v, 100) for v in matrix[i]] for i in order]
    a = CFG["scale"]
    z = CFG["third"]
    x = [(1 - theta) * b / a for b in (a - z - h, h, z)] + [theta]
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


def features(p, x, d):
    c = p["initial"]["counts"]
    i = p["initial"]["region"]["rows"][0]
    a = [F(v, sum(col)) for v, col in zip(c["cal"][i], zip(*c["cal"]))]
    size = F(sum(c["y"]) - 8192, 768)
    deviation = 12 * (x[3] - T)
    contrast = 8 * (a[3] - sum(a[:3]) / 3 - F(2, 3))
    ticks = p["request"]["resolution_ticks"]
    gap = F(ticks["measure"] - ticks["calibrate"], 10**11)
    basic = [1, size, deviation, abs(deviation), contrast, gap]
    extra = [15 * d * v for v in (1, size, deviation, abs(deviation), gap)]
    return [round(S * v) for v in basic + extra]


@lru_cache(maxsize=1)
def models():
    return json.loads((HERE / "model.json").read_bytes())["coefficients"]


def allocation(p):
    scores, actions = OLD["allocation"](p)
    a = actions["triage"]
    actions = {k: actions.get(k, a) for k in ARMS}
    if "error" in p:
        return {}, actions
    d = L["diagnostic"](p)
    scores["diagnostic"] = d
    if a in ACTIONS and d["masses"]:
        f = features(p, list(map(F, d["masses"])), F(d["shift"]))
        scores["features"] = f
        for name, beta in models().items():
            z = sum(z * b for z, b in zip(f[: len(beta)], beta, strict=True))
            scores[name] = z
            if z:
                actions[name] = "measure" if z > 0 else "calibrate"
    return scores, actions
