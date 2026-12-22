"""Post-scoring examples, never used for model selection."""

import gzip
import json
from pathlib import Path
import sys
from axiom.adaptive import finish
from axiom_portable.verify import inspect_proof, require, digest
from .audit import read, save, verify_trial
from .design import labels, CFG
from .lookup import inspect
from .summarize import moment, switched


def generate(folder, out):
    rows, _ = read(folder)
    chosen = {}
    for i, r in enumerate(rows):
        if not r["internal"]:
            continue
        y = moment(r)[0]
        if len(r["scores"]["draws"]) == 4:
            chosen.setdefault("precision", i)
        if switched(r, "matched") and not switched(r, "current"):
            if y:
                chosen.setdefault("helped" if y > 0 else "hurt", i)
        if switched(r, "flat") != switched(r, "current"):
            chosen.setdefault("prior", i)
        if switched(r, "catalogue") != switched(r, "matched"):
            chosen.setdefault("composition", i)
    out.mkdir(parents=True, exist_ok=False)
    index = {}
    for name, offset in chosen.items():
        j, i = divmod(offset, CFG["per_shard"])
        with gzip.open(folder / (labels()[j] + ".jsonl.gz")) as fp:
            for _ in range(i + 1):
                raw = json.loads(fp.readline())
        r = rows[offset]
        require(verify_trial(raw, i)[0] == r, "changed record")
        p, c = raw["plan"], raw["counts"]
        forecast = inspect(p, c, j, i)
        a = r["actions"]["triage"]
        pair = raw["branches"][0]
        inc = pair["increments"][a]
        result, _ = finish(p, inc)
        require(digest(result["final"]) == digest(pair["ends"][a]), "wrong endpoint")
        check = inspect_proof(result, pinned=p, initial=c, increment=inc)
        for k, v in [("plan", p), ("counts", c), ("increment", inc), ("result", result)]:
            save(out / f"{name}-{k}.json", v)
        index[name] = dict(
            forecast=forecast, external_gain_percent=100 * moment(r)[0], decision=check["decision"]
        )
    save(out / "index.json", index)
    print({k: (z["forecast"]["shard"], z["forecast"]["replica"]) for k, z in index.items()})


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
