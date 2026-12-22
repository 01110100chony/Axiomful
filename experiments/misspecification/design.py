"""Locked allocation from the baseline and compressed predictive draws."""

from fractions import Fraction as F

from pathlib import Path

import runpy
import hashlib
import json

HERE = Path(__file__).resolve().parent
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
W = runpy.run_path(str(HERE.parent / "winner/design.py"))
CFG = json.loads((HERE / "protocol.json").read_bytes())
T, ALPHA = F(CFG["threshold"]), F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
MODELS = ("current", "flat", "catalogue", "matched")
ARMS = ("triage", *MODELS, *ACTIONS)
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
            *(
                f"../../src/axiom/{p.name}"
                for p in sorted((HERE.parents[1] / "src/axiom").glob("*.py"))
            ),
            "protocol.json",
            "PROTOCOL.md",
            "../futures/cuts.c",
            "../futures/engine.py",
            "../futures/design.py",
            "../futures/protocol.json",
            "catalogue.py",
            "../futures/kernel.py",
            "engine.py",
            "design.py",
            "../../standalone/verify.py",
            "simulate.py",
            "../winner/design.py",
            "../winner/protocol.json",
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


def raw(p):
    req = p["request"]
    a = req["action"]
    b = ACTIONS[1 - ACTIONS.index(a)]
    s = req["resolution_ticks"]
    if not 0 <= s[b] <= s[a] <= S:
        raise ValueError("asymmetric spending")
    return round(F((S - s[a]) * s[b], S))


def eligible(p):
    return "error" not in p and p["request"]["action"] in ACTIONS and raw(p) >= S * F(CFG["gate"])


require = V["require"]
fields = V["fields"]


def checked(rec, n):
    fields(rec, "cells empty digest")
    require(
        type(rec["cells"]) is list
        and len(rec["cells"]) == 4
        and all(type(k) is int and k >= 0 for k in rec["cells"])
        and sum(rec["cells"]) == n,
        "bad simulation counts",
    )
    require(type(rec["empty"]) is int and 0 <= rec["empty"] <= 2 * n, "invalid empties")
    d = rec["digest"]
    require(type(d) is str and len(d) == 64 and bytes.fromhex(d).hex() == d, "bad digest")
    return rec["cells"]


def probabilities(bank, n):
    fields(bank, " ".join(MODELS))
    require(
        (bank["flat"] is None) == (bank["current"] is None) and bank["matched"] is not None,
        "incomplete model",
    )
    out = {}
    for name, rec in bank.items():
        if rec is None:
            out[name] = None
        elif name == "flat":
            fields(rec, "ticks ess maximum")
            ticks = V["vector"](rec["ticks"], 4, "weighted")
            require(
                all(type(k) is int and 0 <= k <= S for k in ticks)
                and abs(sum(ticks) - S) <= 2
                and type(rec["ess"]) is int
                and 1000 <= rec["ess"] <= 1000 * n
                and type(rec["maximum"]) is int
                and round(S / n) <= rec["maximum"] <= S,
                "bad weights",
            )
            out[name] = ticks
        else:
            item = dict(rec)
            h = item.pop("chunks")
            require(
                type(h) is int and 1 <= h <= (1 if name == "matched" else CFG["chunks"]),
                "bad proposal count",
            )
            out[name] = [round(F(S * v, n)) for v in checked(item, n)]
    return out


def allocation(p, internal, i):
    a = p["request"]["action"]
    actions = dict.fromkeys(ARMS, a)
    if a in ACTIONS:
        actions.update(measure="measure", calibrate="calibrate")
    require(eligible(p) == (internal is not None), "incorrect simulation gate")
    if internal is None:
        return {}, actions
    fields(internal, "banks support")
    require(type(internal["support"]) is int and 1 <= internal["support"] <= 96, "invalid support")
    b = ACTIONS[1 - ACTIONS.index(a)]
    ticks = p["request"]["resolution_ticks"]
    raw_gain = ticks[b] - ticks[a]
    banks = V["vector"](internal["banks"], 4 if i % CFG["every"] == 0 else 2, "banks")
    scores = []
    for j, bank in enumerate(banks):
        values = probabilities(bank, CFG["worlds" if j < 2 else "reference"])
        rec = {"raw": [raw_gain, raw(p)]}
        for k, x in values.items():
            if x is None:
                rec[k] = rec["raw"]
            else:
                pos = 1 + ACTIONS.index(b)
                rec[k] = [x[pos] - x[3 - pos], x[pos]]
            if j == 0 and rec[k][0] > 0:
                actions[k] = b
        scores.append(rec)
    return dict(draws=scores), actions
