"""Shared constants for simulation and portable audit."""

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
CONDITIONS = tuple(CFG["conditions"])
world = BASE["world"]


def inputs():
    return {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("protocol.json", "PROTOCOL.md", CFG["reference"])
    }


def labels():
    return [f"part_{j:02d}" for j in range(CFG["shards"])]
