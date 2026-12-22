"""Potential triage losses, forecast dispersion and decisions from the verified baseline."""

from decimal import Decimal, localcontext
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from math import isqrt
import runpy
import hashlib
import json

HERE = Path(__file__).resolve().parent
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
W = runpy.run_path(str(HERE.parent / "winner/design.py"))
CFG = json.loads((HERE / "protocol.json").read_bytes())
T, ALPHA = F(CFG["threshold"]), F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
ARMS = ("selective", "triage", "score_only", "flip_alert", *ACTIONS)
DETECTORS = ("full", "score", "raw", "gap", "reversal")
S = 10**12
GRID = (
    CFG["main"],
    CFG["budgets"],
    CFG["prices"],
    range(901),
    CFG["matrices"],
    [-1, 1],
    range(CFG["margin_min"], CFG["margin_max"] + 1),
)
population = W["population"]


def labels():
    return [f"part_{i:02d}" for i in range(CFG["shards"])]


def inputs():
    return {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in (
            "protocol.json",
            "PROTOCOL.md",
            "model.json",
            "design.py",
            "fit.py",
            "simulate.py",
            "../winner/design.py",
        )
    }


def scenario(idx):
    if (
        type(idx) is not list
        or len(idx) != len(GRID)
        or any(type(v) is not int or not 0 <= v < len(g) for v, g in zip(idx, GRID))
    ):
        raise ValueError("invalid index")
    n, b, price, h, (name, m), side, a = [g[v] for g, v in zip(GRID, idx, strict=True)]
    return n, CFG["total"] - n, b, price, h, name, m, T + side * F(a, 1000)


def size(b, price):
    n = b / F(price)
    if n <= 0 or n % 4:
        raise ValueError("unbalanced calibration")
    return int(n)


def root_ticks(x):
    v = x * S * S
    n = isqrt(v.numerator // v.denominator)
    return n + int(4 * v > (2 * n + 1) ** 2 or (4 * v == (2 * n + 1) ** 2 and n % 2))


def moments(p, a, side):
    """Mean, total variance and latent/noise variance ratio at one projected endpoint."""
    old = p["initial"]["counts"]
    bundle = p["forecasts"][a]
    cert = bundle["projection"]
    future = cert["counts"]
    z = bundle["points"][side]
    w = [F(sum(col), sum(map(sum, z))) for col in zip(*z)]
    dual = cert["dual"][side]
    g = list(map(V["ratio"], dual))
    sign = 1 - 2 * side
    bound = V["bound"](cert, 4, 4, sign, dual)
    mu = max(bound, -side) - sign * T
    if a == "measure":
        blocks = [(old["y"], future["y"], V["margin_gradient"](g, 4, w))]
    else:
        blocks = [
            (c, d, V["margin_gradient"](g, 4, w, j))
            for j, (c, d) in enumerate(zip(zip(*old["cal"]), zip(*future["cal"]), strict=True))
        ]
    var = F(0)
    ratios = set()
    for c, d, grad in blocks:
        shift, v = V["shift_moments"](c, d, grad)
        mu += shift
        var += v
        ratios.add(F(sum(d) - sum(c), sum(c) + 2))
    if len(ratios) != 1:
        raise ValueError("unbalanced variance split")
    return mu, var, ratios.pop()


def signal(p):
    req = p["request"]
    pick = req["action"]
    other = ACTIONS[1 - ACTIONS.index(pick)]
    a, b = [F(req["resolution_ticks"][k], S) for k in (pick, other)]
    if a < b:
        raise ValueError("unequal spending")
    lo, hi = map(F, req["numerical"]["after"])
    side = int(lo + hi < 2 * T)
    parts = [moments(p, k, side) for k in (pick, other)]
    sd = [root_ticks(v) for m, v, r in parts]
    # Under the local Gaussian approximation the conditional z-score has variance r/A.
    zero = any(not root_ticks(v / (1 + r)) for m, v, r in parts)
    if zero:
        rev = S // 2
    else:
        z = [F(m * S, root_ticks(v / (1 + r))) for m, v, r in parts]
        rev = V["normal_ticks"](z[1] - z[0], sum(r for m, v, r in parts), False)
    return dict(
        selected=pick,
        side=side,
        top=int(a * S),
        other=int(b * S),
        sd=sd,
        reversal=rev,
        neutral=zero,
        price=str(p["calibration_cost"]),
        main=sum(p["initial"]["counts"]["y"]),
    )


def predictors(s):
    a, b = F(s["top"], S), F(s["other"], S)
    mid = a + b - 1
    gap = a - b
    direction = 1 if s["selected"] == "measure" else -1
    x = [
        1,
        mid,
        5 * gap,
        mid**2,
        direction,
        F(s["main"] - 8192, 768),
        3 - 4 / F(s["price"]),
        direction * mid,
    ]
    u, v = [F(t, S) * 100 for t in s["sd"]]
    rev = 4 * F(s["reversal"], S) - 1
    extra = [u, v, 4 * (u - v), rev, rev * mid, 4 * (u - v) * mid]
    return {
        name: [round(f * 10000) for f in vec] for name, vec in (("score", x), ("full", x + extra))
    }


def offsets(s):
    a, b = F(s["top"], S), F(s["other"], S)
    loss, win = (1 - a) * b, a * (1 - b)

    def offset(q):
        q = max(F(1, 1000), min(F(999, 1000), q))
        with localcontext() as ctx:
            ctx.prec = 44
            return round((Decimal(q.numerator) / (q.denominator - q.numerator)).ln() * 10**13)

    return {
        "risk": offset(loss),
        "direction": offset(loss / (loss + win) if loss + win else F(1, 2)),
    }


def scores(s, coef):
    risk = dict(
        raw=round(F((S - s["top"]) * s["other"], S)),
        gap=S - s["top"] + s["other"],
        reversal=s["reversal"],
    )
    out = dict(risk=risk, direction={})
    base = offsets(s)
    for k, x in predictors(s).items():
        for task, v in base.items():
            out[task][k] = W["logistic"](
                v + sum(i * j for i, j in zip(x, coef[task][k], strict=True))
            )
    return out


def decide(s, r, cut):
    flags = {k: r["risk"][k] >= cut[k] for k in DETECTORS}
    a = s["selected"]
    b = ACTIONS[1 - ACTIONS.index(a)]

    def rule(k):
        return b if r["risk"][k] >= S // 10 and r["direction"][k] > S // 2 else a

    return flags, dict(
        triage=a,
        measure="measure",
        calibrate="calibrate",
        selective=rule("full"),
        score_only=rule("score"),
        flip_alert=b if flags["full"] else a,
    )


@lru_cache(maxsize=1)
def model():
    return json.loads((HERE / "model.json").read_bytes())


def allocation(p):
    a = p["request"]["action"] if "error" not in p else "failed"
    if a not in ACTIONS:
        return {}, dict.fromkeys(ARMS, a)
    s = signal(p)
    r = scores(s, model()["coefficients"])
    flags, actions = decide(s, r, model()["cut"])
    return dict(signal=s, flags=flags, **r), actions
