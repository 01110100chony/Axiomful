"""Select illustrative examples after scoring. Always finish the actual triage plan."""

import gzip
import json
from pathlib import Path
import sys
from axiom.adaptive import plan, finish
from axiom_portable.verify import digest, inspect_proof, require
from .audit import read, save, verify_trial
from .design import CFG, labels
from .lookup import inspect
from .summarize import flag, delta


def generate(folder, out):
    rows, meta = read(folder)
    require(not meta["failures"], "failed proof")
    selected = {}
    for i, s in enumerate(rows):
        if not s["pending"]:
            continue
        x, y = delta(s), delta(s, "repeat")
        change = s["actions"]["selective"] != s["actions"]["triage"]
        if flag(s) and x == y == 1:
            selected.setdefault("repeated-loss", i)
        if flag(s) and x < 0 and not change:
            selected.setdefault("protected-win", i)
        if not flag(s) and x == 1:
            selected.setdefault("missed", i)
        if change and x:
            selected.setdefault("helped" if x > 0 else "hurt", i)
        if x * y < 0:
            selected.setdefault("reversal", i)
        if s["control"] and s["control"]["actions"]["triage"] != s["actions"]["triage"]:
            selected.setdefault("matched", i)
    out.mkdir(parents=True, exist_ok=False)
    index = {}
    for name, offset in selected.items():
        s = rows[offset]
        shard, i = divmod(offset, CFG["per_shard"])
        label = labels()[shard]
        with gzip.open(folder / (label + ".jsonl.gz")) as f:
            for _ in range(i + 1):
                r = json.loads(f.readline())
        require(verify_trial(r, i)[0] == s, "different record")
        c = r["counts"]
        p = plan(
            c, 3, "0.25", s["budget"], policy="triage", region="cross", calibration_cost=s["price"]
        )
        require(digest(p) == digest(r["plan"]), "different plan")
        alert = inspect(p, c)
        a = s["actions"]["triage"]
        inc = r["branches"][0]["increments"][a]
        cert, _ = finish(p, inc)
        require(digest(cert["final"]) == digest(r["branches"][0]["ends"][a]), "unexpected endpoint")
        report = inspect_proof(cert, pinned=p, initial=c, increment=inc)
        for key, z in [("counts", c), ("plan", p), ("increment", inc), ("result", cert)]:
            save(out / f"{name}-{key}.json", z)
        if name == "matched":
            save(out / "matched-companion.json", r["control"]["plan"])
        index[name] = dict(
            shard=label,
            replica=i,
            decision=report["decision"],
            baseline=alert,
            first={a: o["decision"] for a, o in s["outcomes"].items()},
            repeat={a: o["decision"] for a, o in s["repeat"].items()},
        )
    save(out / "index.json", index)
    print(list(index))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
