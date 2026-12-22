"""Post hoc paired examples, including a case going against an average advantage."""

import gzip
import json
from pathlib import Path
import sys

from axiom.adaptive import finish, plan
from axiom_portable.verify import digest, inspect_proof, require
from .archive import bound_model, read, save
from .audit import verify_trial
from .design import CFG, labels
from .summarize import reward, summarize


def generate(root, out):
    model = bound_model(root / "validation", root / "development")
    rows, audit = read(root / "validation", "validation", model)
    report = summarize(rows, audit["failures"])
    require(not audit["failures"] and report["pending"]["n"] > 0, "incomplete validation")
    out.mkdir(parents=True, exist_ok=False)
    index = {}
    for offset, r in enumerate(rows):
        if not r["pending"]:
            continue
        g = r["baseline"]["group"]
        direction = report["strata"][g]["advantage"]
        act = r["actions"]["triage"]
        d = reward(r, "measure") - reward(r, "calibrate")
        winner = "measure" if d > 0 else "calibrate" if d < 0 else None
        if direction == "unresolved":
            name = "unresolved"
        elif not winner:
            continue
        elif winner != direction:
            name = "exception"
        elif act == direction:
            name = direction
        else:
            continue
        if name in index:
            continue
        shard, i = divmod(offset, CFG["per_shard"])
        label = labels("validation")[shard]
        with gzip.open(root / "validation" / (label + ".jsonl.gz"), "rb") as f:
            for _ in range(i + 1):
                trial = json.loads(f.readline())
        require(verify_trial(trial, i, "validation", model)[0] == r, "record mismatch")
        c = trial["counts"]
        p = plan(c, CFG["target"], CFG["threshold"], r["budget"], policy="triage", region="cross")
        require(digest(p) == digest(trial["plan"]), "plan differs")
        inc = trial["increments"][act]
        cert, _ = finish(p, inc)
        require(digest(cert["final"]) == digest(trial["ends"][act]), "terminal differs")
        result = inspect_proof(cert, initial=c, pinned=p, increment=inc)
        for tag, v in [("counts", c), ("plan", p), ("increment", inc), ("result", cert)]:
            save(out / (name + "-" + tag + ".json"), v)
        index[name] = dict(
            shard=label,
            replica=i,
            group=g,
            advantage=direction,
            original_action=act,
            decision=result["decision"],
            paired_decisions={k: v["decision"] for k, v in r["outcomes"].items()},
        )
    save(out / "index.json", index)
    print(index)


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
