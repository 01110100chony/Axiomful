"""Baseline-only predictions. The dollar budget is expressed in main observations."""

from fractions import Fraction as F
from decimal import Decimal, localcontext
from functools import lru_cache
from pathlib import Path
import runpy
import hashlib
import json

HERE = Path(__file__).resolve().parent
W = runpy.run_path(str(HERE.parent / "winner/design.py"))
CFG = json.loads((HERE / "protocol.json").read_bytes())
PRICES = CFG["prices"]
B = CFG["budget"]
ACTIONS = ("measure", "calibrate")
MODELS = ("case_price", "case", "shift", "price")
ARMS = (*MODELS, "triage", "legacy", *ACTIONS)
S = 10**12
GRID = (
    CFG["main"],
    range(901),
    CFG["matrices"],
    [-1, 1],
    range(CFG["margin"][0], CFG["margin"][1] + 1),
)


def inputs():
    return {
        k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
        for k in (
            "protocol.json",
            "PROTOCOL.md",
            "model.json",
            "design.py",
            "fit.py",
            "simulate.py",
            "../winner/model.json",
            "../winner/design.py",
            "../winner/protocol.json",
        )
    }


def labels():
    return [f"part_{i:02d}" for i in range(CFG["shards"])]


def scenario(idx):
    if (
        type(idx) is not list
        or len(idx) != len(GRID)
        or any(type(i) is not int or not 0 <= i < len(g) for i, g in zip(idx, GRID))
    ):
        raise ValueError("bad scenario")
    n, h, (family, m), side, a = [g[i] for i, g in zip(idx, GRID, strict=True)]
    return n, CFG["total"] - n, h, family, m, F(CFG["threshold"]) + side * F(a, 1000)


def blocks(price):
    size = B / F(price)
    if size.denominator != 1 or size % 4:
        raise ValueError("unbalanced price")
    return int(size)


@lru_cache(maxsize=1)
def model():
    return json.loads((HERE / "model.json").read_bytes())


def predictors(price, features):
    # Price acts through the purchasable fraction. Endpoints map to -1 and +1.
    t = round(10000 * (3 - 4 / F(price)))
    out = {"price": [10000, t]}
    if features:
        x = [features[i] for i in (0, 1, 4, 5, 6, 7, 8)]
        out.update(case_price=x + [t], case=x, shift=[10000, t])
    return out


def raw(ticks):
    m, c = (ticks[a] for a in ACTIONS)
    return F(m * (S - c), m * (S - c) + c * (S - m)) if m != c else F(1, 2)


def logit_ticks(q):
    q = max(F(1, 200), min(F(199, 200), q))
    with localcontext() as ctx:
        ctx.prec = 45
        return round((Decimal(q.numerator) / (q.denominator - q.numerator)).ln() * 10**13)


def predict(price, ticks, f, coef):
    baseline = "measure" if ticks["measure"] >= ticks["calibrate"] else "calibrate"
    a = dict.fromkeys(ARMS, baseline)
    a.update(measure="measure", calibrate="calibrate")
    q = raw(ticks)
    probs = {"triage": round(S * q)}
    offset = logit_ticks(q) if f else 0
    if f:
        hist, actions = W["predict"](f, baseline, W["model"]()["coefficients"])
        a["legacy"] = actions["conditional"]
        probs["legacy"] = hist["measure_ticks"]
    for key, x in predictors(price, f).items():
        z = sum(i * j for i, j in zip(x, coef[key], strict=True)) + (
            0 if key == "price" else offset
        )
        a[key] = W["choose"](z, baseline if key != "price" else "measure")
        probs[key] = W["logistic"](z)
    return dict(actions=a, probabilities=probs, middle=f is not None)


def allocate(plan):
    action = plan["request"]["action"]
    if action not in ACTIONS:
        return dict(actions=dict.fromkeys(ARMS, action), probabilities={}, middle=False)
    ticks = plan["request"]["resolution_ticks"]
    r = predict(plan["calibration_cost"], ticks, W["features"](plan), model()["coefficients"])
    if r["actions"]["triage"] != action:
        raise ValueError("budget or tie mismatch")
    return r
