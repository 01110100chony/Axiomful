"""Frozen design shared by generation and independent standard-library audit."""

from fractions import Fraction as F
from pathlib import Path
import hashlib
import json

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
N, K, B, C = (CFG[name] for name in ("main", "calibration", "budget", "cost"))
T = F(CFG["threshold"])
TARGET = CFG["target"]
ALPHA = F(CFG["alpha"])
ACTIONS = ("measure", "calibrate")
POLICIES = (*CFG["candidates"], "sensitivity", *CFG["controls"])


def inputs():
    return {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("protocol.json", "PROTOCOL.md")
    }


def labels():
    return [f"part_{j:02d}" for j in range(CFG["shards"])]


def world(index):
    if type(index) is not int or not 0 <= index < 2 * len(CFG["responses"]):
        raise ValueError("invalid population")
    name, u, v, delta = CFG["responses"][index // 2]
    theta = T + (1 if index % 2 else -1) * F(delta)
    return name, u, v, theta
