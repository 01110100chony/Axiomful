"""Select illustrative cases after evaluation and bind results to their original requests."""

import gzip
import json
from pathlib import Path
import sys
from axiom.adaptive import finish, plan
from axiom_portable.verify import digest, require, inspect_proof
from .audit import read, save, verify_trial
from .design import PRICES, CFG, labels, B
from .lookup import inspect
from .summarize import choice, reward, sign


def generate(folder, out):
    rows, meta = read(folder)
    require(not meta["failures"], "failed proof")
    chosen = {}
    for i, r in enumerate(rows):
        if not r["pending"]:
            continue
        if (
            all(r["choices"][p]["middle"] for p in PRICES)
            and choice(r, PRICES[0], "triage") == "calibrate"
            and choice(r, PRICES[-1], "triage") == "measure"
            and sign(r, PRICES[1])
        ):
            chosen.setdefault("switch", (i, PRICES[1]))
        for p in PRICES:
            if choice(r, p, "case_price") != choice(r, p, "case"):
                chosen.setdefault("ablation", (i, p))
            gap = reward(r, p, "case_price") - reward(r, p, "triage")
            if gap:
                chosen.setdefault("gain" if gap > 0 else "loss", (i, p))
            if sign(r, p) * sign(r, p, 1) < 0:
                chosen.setdefault("reversal", (i, p))
    out.mkdir(parents=True, exist_ok=False)
    index = {}
    for name, (i, p) in chosen.items():
        shard, j = divmod(i, CFG["per_shard"])
        label = labels()[shard]
        with gzip.open(folder / (label + ".jsonl.gz")) as f:
            for _ in range(j + 1):
                r = json.loads(f.readline())
        require(verify_trial(r, j)[0] == rows[i], "record mismatch")
        c = r["counts"]
        inspect(r["plans"], c)
        q = plan(c, 3, "0.25", B, policy="triage", region="cross", calibration_cost=p)
        require(q == r["plans"][p], "different public plan")
        pair = r["pairs"][0]
        a = q["request"]["action"]
        if a == "measure":
            inc = {"y": pair["measure"]}
        else:
            chunks = [pair["chunks"][k] for k in PRICES[PRICES.index(p) :]]
            inc = {"cal": [[sum(z[h][col] for z in chunks) for col in range(4)] for h in range(4)]}
        result, _ = finish(q, inc)
        require(
            digest(result["final"]) == digest(pair["ends"][p if a == "calibrate" else a]),
            "different result",
        )
        report = inspect_proof(result, pinned=q, initial=c, increment=inc)
        for suffix, data in [
            ("counts", c),
            ("plans", r["plans"]),
            ("plan", q),
            ("increment", inc),
            ("result", result),
        ]:
            save(out / f"{name}-{suffix}.json", data)
        index[name] = dict(
            shard=label,
            replica=j,
            price=p,
            action=a,
            decision=report["decision"],
            predictions=r["choices"][p],
            outcomes=[{k: v["decision"] for k, v in pair.items()} for pair in rows[i]["pairs"]],
        )
    save(out / "index.json", index)
    print(list(index), index.get("switch"))


if __name__ == "__main__":
    generate(Path(sys.argv[1]), Path(sys.argv[2]))
