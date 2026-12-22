"""Descriptive examples from the pooled grid with pinned, portable triage proofs."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import plan, finish
from axiom_portable.verify import digest, inspect_proof, require
from .audit import read, save, verify_trial
from .design import B, CFG, labels
from .summarize import reward, summarize


def generate(folder, out):
    rows, audit = read(folder)
    require(not audit["failures"], "incomplete simulation")
    report = summarize(rows, audit["failures"])
    direction = {g["main"]: g["advantage"] for g in report["panels"]["pooled"]["groups"]}
    chosen = {}
    for offset, s in enumerate(rows):
        if not s["pending"]:
            continue
        a = direction[s["main"]]
        if a == "unresolved":
            chosen.setdefault("unresolved", offset)
        elif s["actions"]["triage"] == a and reward(s, "measure") != reward(s, "calibrate"):
            chosen.setdefault(a if reward(s, a) else "exception", offset)
        d = reward(s, "full") - reward(s, "triage")
        if d:
            chosen.setdefault("full-gain" if d > 0 else "full-loss", offset)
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
        p = plan(c, 3, CFG["threshold"], B, policy="triage", region="cross")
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
            advantage=direction[s["main"]],
            original_action=action,
            full_action=s["actions"]["full"],
            decision=report["decision"],
            paired_decisions={a: o["decision"] for a, o in s["outcomes"].items()},
        )
    save(out / "index.json", index)
    print(list(index))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
