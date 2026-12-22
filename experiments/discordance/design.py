"""Frozen historical discordance model and equal-price paired test."""

from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
OLD = runpy.run_path(str(HERE.parent / "observable/design.py"))
T, ALPHA = F(CFG["threshold"]), F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
ARMS = ("gated", "unrestricted", "triage", "augmented", *ACTIONS)
PAIRS = tuple(("gated", a) for a in ARMS[1:]) + (("triage", "measure"), ("triage", "calibrate"))
GRID = (CFG["main"], range(CFG["steps"]), CFG["matrices"], [-1, 1], CFG["margins"])


def inputs():
    return {
        k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
        for k in ("protocol.json", "PROTOCOL.md", "model.json", "../observable/model.json")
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
    if any(
        CFG[k] != OLD["CFG"][k]
        for k in (
            "scale",
            "third",
            "target",
            "threshold",
            "total",
            "main",
            "budget",
            "alpha",
            "cost",
            "region",
            "protection",
        )
    ):
        raise ValueError("incompatible previous model")
    return OLD["population"](matrix, theta, order, h)


def cell(p):
    ticks = p["request"]["resolution_ticks"]
    k = sum(sum(ticks.values()) >= cut * 2 * 10**10 for cut in CFG["mean_cut_percent"])
    n = sum(p["initial"]["counts"]["y"])
    return k, f"{n}_{p['request']['action']}"


@lru_cache(maxsize=1)
def model():
    return json.loads((HERE / "model.json").read_bytes())


def predict(p):
    k, key = cell(p)
    b = model()["bins"][k]
    group = b["groups"][key]
    rate = F(b["discordant"] + 1, b["n"] + 2)
    win = F(group["measure"] + 1, sum(group.values()) + 2)
    a = p["request"]["action"]
    best = a if win == F(1, 2) else "measure" if win > F(1, 2) else "calibrate"
    high = rate >= F(CFG["risk_cut"])
    return dict(
        bin=k,
        discordance=str(rate),
        measure_given_discordance=str(win),
        expected_gain=str(rate * (2 * win - 1)),
        risk="high" if high else "low",
        unrestricted=best,
        gated=best if high else a,
    )


def allocation(p):
    prior, actions = OLD["allocation"](p)
    a = actions["triage"]
    chosen = {k: actions.get(k, a) for k in ARMS}
    if a not in ACTIONS:
        return {}, chosen
    forecast = predict(p)
    chosen.update(gated=forecast["gated"], unrestricted=forecast["unrestricted"])
    return dict(forecast=forecast, prior=prior, ticks=p["request"]["resolution_ticks"]), chosen
