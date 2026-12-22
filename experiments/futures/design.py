"""Locked allocation from the baseline and compressed predictive draws."""

from math import comb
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
ARMS = ("guarded", "triage", "short", "long", *ACTIONS)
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
            "cuts.c",
            "kernel.py",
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


def guard(w, losses):
    d = w + losses
    return w > losses and 40 * sum(comb(d, k) for k in range(w, d + 1)) <= 2**d


def decode(bank):
    V["fields"](bank, "codes chunks accepted")
    h, n = bank["chunks"], bank["accepted"]
    m = CFG["worlds"]
    if not (
        type(h) is type(n) is int and 1 <= h <= CFG["chunks"] and 0 <= n <= min(h * m, 2 * m - 1)
    ):
        raise ValueError("invalid proposal counts")
    if n < m:
        if h != CFG["chunks"] or bank["codes"] != "":
            raise ValueError("unjustified abstention")
        return None
    s = bank["codes"]
    if type(s) is not str or len(s) != 2 * m:
        raise ValueError("missing worlds")
    values = bytes.fromhex(s)
    if values.hex() != s or max(values) > 31:
        raise ValueError("invalid code")
    cells = [0] * 4
    bad = 0
    for j, v in enumerate(values, 1):
        t = 1 + v // 16
        a, b = (v // 4) % 4, v % 4
        cells[int(a == t) + 2 * int(b == t)] += 1
        bad += (a == 3) + (b == 3)
        if j == CFG["short"]:
            short = cells.copy()
    return dict(short=short, long=cells, infeasible=bad)


def allocation(p, banks):
    a = p["request"]["action"] if "error" not in p else "failed"
    if type(banks) is not list or len(banks) != 2 * int(eligible(p)):
        raise ValueError("wrong gate")
    if a not in ACTIONS:
        return {}, dict.fromkeys(ARMS, a)
    b = ACTIONS[1 - ACTIONS.index(a)]
    actions = dict.fromkeys(ARMS, a)
    actions.update(measure="measure", calibrate="calibrate")
    scores = dict(raw=raw(p), banks=[decode(k) for k in banks])
    if banks and scores["banks"][0]:
        for name in ("short", "long"):
            cells = scores["banks"][0][name]
            w, losses = [cells[ACTIONS.index(k) + 1] for k in (b, a)]
            if w > losses:
                actions[name] = b
            if name == "long" and guard(w, losses):
                actions["guarded"] = b
    return scores, actions
