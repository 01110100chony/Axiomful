"""Recreate draws, row assignments, path containment and simultaneous intervals."""

from collections import Counter
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from axiom_portable.verify import GRID, require
from experiments.attribution.check import bounds
from experiments.frequencies.check import population
from .design import ALPHA, ARMS, B, C, CFG, K, N, TARGET, T, inputs, labels, world


def recreate(rng, row):
    code = int(rng.integers(10))
    swap = int(rng.integers(2))
    require((row["world"], row["swap"]) == (code, swap), "incorrect subject")
    R, q = population(code)
    if swap:
        R, q = R[[3, 1, 2, 0]], q[[3, 1, 2, 0]]

    def cal(total):
        return np.asarray([rng.multinomial(total // 4, p) for p in R.T]).T.tolist()

    start = dict(y=rng.multinomial(N, q).tolist(), cal=cal(K))
    increments = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()), calibrate=dict(cal=cal(B // C))
    )
    require(start == row["counts"] and increments == row["increments"], "input replay mismatch")
    return R, q


def assignments(table):
    # Independently compute the three contrasts by integer cross multiplication.
    cal = np.array(table["cal"], dtype=np.int64)
    y = np.array(table["y"], dtype=np.int64)
    target = cal[:, TARGET]
    rest = cal.sum(1) - target

    def largest(values):
        return int(np.argmax(np.abs(values)))

    main = largest(3 * target - rest)
    nuisance = largest(N * target - (K // 4) * y)
    signal = largest(3 * (K // 4) * y - N * rest)
    return [main, nuisance, nuisance, nuisance, signal]


def contains(proof, R, q):
    for key, p in (("R", R), ("q", q)):
        low, high = np.asarray(proof[key], dtype=float) / GRID
        if not (np.all(low <= p) and np.all(p <= high)):
            return False
    return True


def check(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    result = json.loads((folder / "summary.json").read_bytes())
    require(
        not audit["failures"] and audit["inputs"] == inputs(), "changed protocol or failed proofs"
    )
    require(ALPHA == F(1, 20) and CFG["focus_share"] == "0.75" and TARGET == 3, "wrong design")
    totals = {arm: Counter() for arm in ARMS}
    effects = {arm: {"correct": [], "saving": [], "swapped_correct": []} for arm in ARMS[1:]}
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(CFG["shards"])
    n = 0
    for label, seed in zip(labels(), seeds, strict=True):
        rng = np.random.Generator(np.random.PCG64(seed))

        def records(ext, key):
            content = gzip.decompress((folder / (label + ext)).read_bytes())
            require(
                hashlib.sha256(content).hexdigest() == audit["cells"][label][key], "hash mismatch"
            )
            return map(json.loads, content.splitlines())

        for i, (r, verified) in enumerate(
            zip(
                records(".jsonl.gz", "records_sha256"),
                records(".verified.gz", "verified_sha256"),
                strict=True,
            )
        ):
            require(
                r["replica"] == i == verified["replica"]
                and r["swap"] == verified["swap"]
                and r["world"] == verified["world"],
                "mismatched subject",
            )
            R, q = recreate(rng, r)
            theta = world(r["world"])[3]
            expected = dict(uniform=None, focus=[3] * 5, cross=assignments(r["counts"]))
            for arm in ARMS:
                a = verified["results"][arm]
                p = r["plans"][arm]
                final = r["finals"][arm]
                require(
                    a["rows"] == expected[arm] and a["action"] == p["request"]["action"],
                    "wrong rows or action",
                )
                ok = contains(p["initial"], R, q)
                total = totals[arm]
                total["baseline_boxes"] += int(ok)
                total["all_observed_boxes"] += int(ok and (final is None or contains(final, R, q)))
                lo, hi = F(a["lower"]), F(a["upper"])
                correct = int((lo > T and theta > T) or (hi <= T and theta <= T))
                require(
                    a["correct"] == correct and int(lo <= theta <= hi) == a["covered"],
                    "wrong classification",
                )
                total["target"] += int(lo <= theta <= hi)
                total["correct"] += correct
                total["blocks"] += int(final is not None)
                if arm == "uniform":
                    base = correct
                    acquired = int(final is not None)
                else:
                    effects[arm]["correct"].append(correct - base)
                    effects[arm]["saving"].append(acquired - int(final is not None))
                    if r["swap"]:
                        effects[arm]["swapped_correct"].append(correct - base)
            n += 1
    require(n == CFG["per_shard"] * CFG["shards"], "incomplete replay")
    errors = []
    for arm, seen in totals.items():
        summary = result["arms"][arm]
        require(
            seen["correct"] == summary["correct"]
            and seen["target"] == summary["covered"]
            and abs(seen["blocks"] * B / n - summary["mean_spend"]) < 1e-9,
            "summary mismatch",
        )
    for arm, groups in effects.items():
        for effect, diffs in groups.items():
            v = result["effects"][arm][effect]
            require(
                v["n"] == len(diffs) and v["estimate"] == sum(diffs) / len(diffs),
                "contrast mismatch",
            )
            lo, hi = bounds(
                diffs.count(1),
                diffs.count(-1),
                len(diffs),
                float(CFG["family_error"]) / (4 * CFG["family"]),
            )
            errors.extend((lo - float(F(v["low"])), float(F(v["high"])) - hi))
    require(
        len(errors) == 2 * CFG["family"] and min(errors) >= -1e-14 and max(errors) < 2.01e-10,
        "interval disagreement",
    )
    report = dict(
        trials=n, arms=totals, intervals=len(errors) // 2, max_outward_difference=max(errors)
    )
    (folder / "crosscheck.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    check(Path(sys.argv[1]))
