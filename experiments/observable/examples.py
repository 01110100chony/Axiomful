"""Descriptive examples from the pooled grid with pinned, portable triage proofs."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import plan, finish
from axiom_portable.verify import digest, inspect_proof, require
from .audit import read, save, verify_trial
from .design import CFG, labels
from .summarize import reward


def generate(folder, out):
    rows, audit = read(folder)
    require(not audit["failures"], "incomplete simulation")
    chosen = {}
    for offset, s in enumerate(rows):
        if not s["pending"]:
            continue
        diff = reward(s, "augmented") - reward(s, "base")
        if diff:
            chosen.setdefault("gain" if diff > 0 else "loss", offset)
        diag = s["scores"]["diagnostic"]
        if s["family"] == "L" and diag["sign"] == "unresolved":
            chosen.setdefault("ambiguous", offset)
        if diag["sign"] != "unresolved" and reward(s, "triage"):
            chosen.setdefault(diag["sign"], offset)
    out.mkdir(parents=True, exist_ok=False)
    index = {}
    for name, offset in chosen.items():
        s = rows[offset]
        shard, i = divmod(offset, CFG["per_shard"])
        label = labels()[shard]
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for _ in range(i + 1):
                r = json.loads(f.readline())
        require(verify_trial(r, i)[0] == s, "record changed")
        c = r["counts"]
        p = plan(c, 3, CFG["threshold"], s["budget"], policy="triage", region="cross")
        require(digest(p) == digest(r["plan"]), "different plan")
        action = p["request"]["action"]
        inc = r["increments"][action]
        cert, _ = finish(p, inc)
        require(digest(cert["final"]) == digest(r["ends"][action]), "different endpoint")
        report = inspect_proof(cert, pinned=p, initial=c, increment=inc)
        for key, obj in [("counts", c), ("plan", p), ("increment", inc), ("result", cert)]:
            save(out / f"{name}-{key}.json", obj)
        index[name] = dict(
            shard=label,
            replica=i,
            main=s["main"],
            calibration=s["calibration"],
            diagnostic=s["scores"]["diagnostic"],
            truth=s["truth"],
            budget=s["budget"],
            weighted_action=s["actions"]["weighted"],
            original_action=action,
            base_action=s["actions"]["base"],
            augmented_action=s["actions"]["augmented"],
            decision=report["decision"],
            paired_decisions={a: o["decision"] for a, o in s["outcomes"].items()},
        )
    save(out / "index.json", index)
    print(list(index))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
