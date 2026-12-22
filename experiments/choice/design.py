"""Frozen development boundary and independent test suites."""

from fractions import Fraction as F
from pathlib import Path
import hashlib
import json
import runpy

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
REF = HERE / CFG["reference"]
BASE = runpy.run_path(str(REF.with_name("design.py")))
N, K, B, C, T, ALPHA, TARGET, ACTIONS = (
    BASE[k] for k in ("N", "K", "B", "C", "T", "ALPHA", "TARGET", "ACTIONS")
)
THRESHOLD = BASE["CFG"]["threshold"]
ARMS = tuple(CFG["arms"])
SUITES = tuple(CFG["suites"])
COMPARISONS = (
    ("adjusted", "triage"),
    *((arm, a) for arm in ("triage", "adjusted") for a in ACTIONS),
)


def inputs():
    data = {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("protocol.json", "PROTOCOL.md", CFG["reference"])
    }
    selection = HERE.parents[1] / "results/choice-development/selection.json"
    data["selection.json"] = hashlib.sha256(selection.read_bytes()).hexdigest()
    if (
        data["selection.json"] != CFG["selection_sha256"]
        or json.loads(selection.read_bytes())["weights"] != CFG["coefficients"][1:]
    ):
        raise ValueError("changed development choice")
    return data


def labels():
    return [f"{s}_{j:02d}" for s in SUITES for j in range(CFG["shards_per_suite"])]


def world(suite, index):
    if suite == "reference":
        name, _, _, theta = BASE["world"](index)
        return name, theta
    if suite != "transfer" or type(index) is not int or not 0 <= index < 2 * len(CFG["transfer"]):
        raise ValueError("invalid population")
    name, margin, _ = CFG["transfer"][index // 2]
    return name, T + (1 if index % 2 else -1) * F(margin)
