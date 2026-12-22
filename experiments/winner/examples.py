"""Descriptive examples from the pooled grid with pinned, portable triage proofs."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import plan, finish
from axiom_portable.verify import digest, inspect_proof, require
from .audit import read, save, verify_trial
from .design import CFG, labels
from .summarize import reward, sign


def generate(folder, out):
    rows, audit = read(folder)
    require(not audit["failures"], "incomplete simulation")
    chosen = {}
    for offset, s in enumerate(rows):
        if not s["pending"]:
            continue
        if not s["scores"]["middle"]:
            chosen.setdefault("outside", offset)
            continue
        x, y = sign(s), sign(s, "repeat")
        if x * y < 0:
            chosen.setdefault("reversal", offset)
        if x and s["scores"]["confident"] and reward(s, "conditional"):
            chosen.setdefault("strong-" + s["actions"]["conditional"], offset)
        if not x and s["scores"]["confident"]:
            chosen.setdefault("strong-tie", offset)
        if x and s["scores"]["confident"] and not reward(s, "conditional"):
            chosen.setdefault("confident-error", offset)
        diff = reward(s, "conditional") - reward(s, "triage")
        if diff:
            chosen.setdefault("gain" if diff > 0 else "loss", offset)
        if x and s["price"] == 2 and reward(s, "conditional"):
            chosen.setdefault("transfer", offset)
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
        p = plan(
            c,
            3,
            CFG["threshold"],
            s["budget"],
            policy="triage",
            region="cross",
            calibration_cost=s["price"],
        )
        require(digest(p) == digest(r["plan"]), "different plan")
        action = p["request"]["action"]
        inc = r["branches"][0]["increments"][action]
        cert, _ = finish(p, inc)
        require(
            digest(cert["final"]) == digest(r["branches"][0]["ends"][action]), "different endpoint"
        )
        report = inspect_proof(cert, pinned=p, initial=c, increment=inc)
        for key, obj in [("counts", c), ("plan", p), ("increment", inc), ("result", cert)]:
            save(out / f"{name}-{key}.json", obj)
        index[name] = dict(
            shard=label,
            replica=i,
            main=s["main"],
            calibration=s["calibration"],
            price=s["price"],
            conditional=s["actions"]["conditional"],
            direct=s["actions"]["direct"],
            measure_ticks=s["scores"].get("measure_ticks"),
            budget=s["budget"],
            original_action=action,
            repeat_decisions={a: o["decision"] for a, o in s["repeat"].items()},
            decision=report["decision"],
            paired_decisions={a: o["decision"] for a, o in s["outcomes"].items()},
        )
    save(out / "index.json", index)
    print(list(index))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
