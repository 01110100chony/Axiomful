"""Frozen design and baseline-only choice functions. Standard library only."""

from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
S = 10**12
T = F(CFG["threshold"])
ALPHA = F(CFG["alpha"])
SPLITS = ("development", "validation")
ACTIONS = ("measure", "calibrate")
ARMS = ("triage", "balance", *ACTIONS)
PAIRS = (
    ("learned", "triage"),
    ("learned", "balance"),
    ("learned", "measure"),
    ("learned", "calibrate"),
    ("triage", "measure"),
    ("triage", "calibrate"),
)
BANDS = ("low", "high")
GAPS = ("negative", "near", "positive")


def inputs(model=None):
    result = {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("protocol.json", "PROTOCOL.md")
    }
    if model is not None:
        result["model"] = hashlib.sha256(
            json.dumps(model, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    return result


def labels(split):
    if split not in SPLITS:
        raise ValueError("invalid split")
    return [f"{split}_{i:02d}" for i in range(CFG[split]["shards"])]


def groups():
    return [
        f"{i}_{j}_{b}"
        for i, j, b in product(range(len(CFG["sizes"])), range(len(CFG["budgets"])), BANDS)
    ]


def scenario(split, indices):
    if split not in SPLITS or type(indices) is not list or len(indices) != 5:
        raise ValueError("invalid scenario")
    grid = (
        CFG["sizes"],
        CFG["budgets"],
        CFG[split]["responses"],
        [-1, 1],
        CFG["margin_factors_percent"],
    )
    if any(type(i) is not int or not 0 <= i < len(a) for i, a in zip(indices, grid)):
        raise ValueError("invalid index")
    (n, k), b, (name, scale, matrix), sign, factor = [a[i] for i, a in zip(indices, grid)]
    theta = T + sign * F(scale * factor, 100000)
    return n, k, b, name, matrix, theta


def contrast(counts):
    columns = list(zip(*counts["cal"], strict=True))
    normalized = [[F(x, sum(col)) for x in col] for col in columns]
    return max(abs(t - (a + b + c) / 3) for a, b, c, t in zip(*normalized, strict=True))


def features(p):
    counts = p["initial"]["counts"]
    n, k = sum(counts["y"]), sum(map(sum, counts["cal"]))
    i = CFG["sizes"].index([n, k])
    j = CFG["budgets"].index(p["budget"])
    z = contrast(counts)
    band = BANDS[z >= F(CFG["contrast_cut"])]
    group = f"{i}_{j}_{band}"
    ticks = p["request"]["resolution_ticks"]
    gap = ticks["measure"] - ticks["calibrate"]
    cut = S * F(CFG["gap_cut"])
    gap_group = GAPS[0 if gap < -cut else 2 if gap > cut else 1]
    return dict(group=group, contrast=str(z), gap=gap, bin=group + "_" + gap_group)


def rank(f, model, tie):
    row = model["bins"][f["bin"]]
    w = CFG["shrinkage"]
    signed = row["d"] * S + w * f["gap"]
    a = "measure" if signed > 0 else "calibrate" if signed < 0 else tie
    return a, str(F(signed, S * (row["n"] + w)))


def allocation(p, model):
    arms = ARMS + (("learned",) if model is not None else ())
    action = "failed" if "error" in p else p["request"]["action"]
    if action not in ACTIONS:
        return {}, dict.fromkeys(arms, action)
    x = p["initial"]["counts"]
    f = features(p)
    actions = dict(
        triage=action,
        balance="measure" if sum(x["y"]) <= sum(map(sum, x["cal"])) else "calibrate",
        measure="measure",
        calibrate="calibrate",
    )
    if model is not None:
        actions["learned"], f["estimate"] = rank(f, model, action)
    return f, actions


def validate_model(model):
    if model.get("protocol") != inputs() or set(model["bins"]) != {
        g + "_" + h for g in groups() for h in GAPS
    }:
        raise ValueError("model design mismatch")
    for row in model["bins"].values():
        if (
            set(row) != {"n", "d"}
            or any(type(v) is not int for v in row.values())
            or abs(row["d"]) > row["n"]
        ):
            raise ValueError("invalid training bin")
    if sum(r["n"] for r in model["bins"].values()) != model["pending"]:
        raise ValueError("wrong training count")
    return model
