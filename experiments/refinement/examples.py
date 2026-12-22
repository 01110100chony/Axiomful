"""Build public examples and a separately tagged stress record."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import finish, plan
from axiom_portable.verify import inspect_proof, load, require
from .audit import rebuild, verify_trial

ROOT = Path(__file__).resolve().parents[2]


def generate(directory):
    directory.mkdir(parents=True, exist_ok=False)
    counts = load(ROOT / "examples/counts.json")
    index = {}

    def save(name, obj):
        (directory / (name + ".json")).write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")

    for name, t, cost in (
        ("measure", "0.45", 4),
        ("calibrate", "0.45", 1),
        ("lower", "0.4403990839742102", 1),
        ("upper", "0.50926401441918464261", 1),
        ("unresolved", "0.44039908397423", 1),
        ("stop", "0.40", 1),
    ):
        p = plan(counts, 3, t, 8192, policy="triage", calibration_cost=cost)
        info = inspect_proof(p, counts=counts)
        req = p["request"]
        save(name + "-plan", p)
        entry = dict(
            threshold=t,
            calibration_cost=cost,
            gate=req["numerical"]["gate"],
            action=req["action"],
            initial_decision=info["decision"],
            constructed_boundary=name in ("lower", "upper", "unresolved"),
        )
        if name in ("measure", "calibrate"):
            require(req["action"] == name, "different request")
            inc = load(ROOT / f"examples/adaptive/{name}-increment.json")
            proof, _ = finish(p, inc)
            checked = inspect_proof(proof, pinned=p, initial=counts, increment=inc)
            save(name + "-result", proof)
            entry["terminal_decision"] = checked["decision"]
        index[name] = entry
    with gzip.open(ROOT / "results/refinement/part_02.jsonl.gz", "rb") as f:
        for _ in range(309):
            row = json.loads(f.readline())
    verify_trial(row, 308)
    for name in ("triage", "resolution"):
        p = rebuild(row["baseline"], "stress", name)
        inspect_proof(p)
        save("stress-" + name, p)
    save("stress-counts", row["baseline"]["first"]["counts"])
    index["stress"] = dict(
        shard="part_02",
        replica=308,
        selection="only discordant correct decision",
        multiplier_step="1/256",
        threshold="0.25",
    )
    save("index", index)


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
