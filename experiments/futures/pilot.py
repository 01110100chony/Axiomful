"""Historical parity check and single-process warm timings before new experiments."""

from time import perf_counter
from pathlib import Path
import json
import gzip
from statistics import median
import numpy as np
from axiom.adaptive import plan
from axiom_portable.verify import require
from .design import eligible, raw, V, T
from .engine import bounds, bank, classify


def pack(c):
    return np.column_stack((c["y"], c["cal"]))


def code(p, proof):
    lo, hi = V["_verify"](proof, proof["counts"], prefix=True, frozen=p["initial"]["region"])
    return ("inconclusive", "above", "at_or_below").index(V["decide"](lo, hi, T))


def run():
    refs = []
    selected = []
    with gzip.open("results/uncertainty/part_00.jsonl.gz") as f:
        for line in f:
            rec = json.loads(line)
            p = rec["plan"]
            if eligible(p):
                selected.append(p)
            for pair in rec["branches"]:
                for proof in pair["ends"].values():
                    box = bounds(pack(proof["counts"])[None], p["initial"]["region"]["rows"])
                    require(classify(box)[0] == code(p, proof), "different historical endpoint")
                    refs.append(int(classify(box)[0]))
    costs = {}

    def baseline(p):
        return plan(
            p["initial"]["counts"],
            3,
            "0.25",
            p["budget"],
            policy="triage",
            region="cross",
            calibration_cost=p["calibration_cost"],
        )

    for key, fn, n in (
        ("plan", baseline, 1),
        ("raw", raw, 1000),
        ("short", lambda p: bank(p, 100, 0, 0, 32), 1),
        ("long", lambda p: bank(p, 100, 0, 0), 1),
    ):
        times = []
        for p in selected[:48]:
            start = perf_counter()
            for _ in range(n):
                fn(p)
            times.append(1000 * (perf_counter() - start) / n)
        costs[key] = median(times)
    return dict(
        historical_codes=np.bincount(refs).tolist(), plans=min(48, len(selected)), median_ms=costs
    )


if __name__ == "__main__":
    result = run()
    print(result)
    Path("experiments/futures/pilot.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n"
    )
