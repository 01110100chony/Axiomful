"""Independent draw replay, direct decision counts and beta-quantile cross-check."""

from collections import Counter
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta

from axiom_portable.verify import require
from experiments.frequencies.check import population
from .design import B, C, CFG, CONDITIONS, K, N, T, inputs, labels, world


def draws(rng, row):
    code = int(rng.integers(10))
    require(code == row["world"], "population mismatch")
    R, q = population(code)

    def cal(size):
        return np.array([rng.multinomial(size // 4, col) for col in R.T]).T.tolist()

    counts = dict(y=rng.multinomial(N, q).tolist(), cal=cal(K))
    require(counts == row["baseline"]["first"]["counts"], "different baseline")
    future = dict(measure=dict(y=rng.multinomial(B, q).tolist()), calibrate=dict(cal=cal(B // C)))
    require(future == row["increments"], "different increments")


def endpoints(k, n, tail):
    return (
        float(beta.ppf(tail, k, n - k + 1)) if k else 0,
        float(beta.isf(tail, k + 1, n - k)) if k < n else 1,
    )


def crosscheck(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    summary = json.loads((folder / "summary.json").read_bytes())
    require(audit["inputs"] == inputs() and not audit["failures"], "changed design or failed proof")
    stats = {c: Counter() for c in CONDITIONS}
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(CFG["shards"])
    n = 0
    for label, seed in zip(labels(), seeds, strict=True):
        rng = np.random.Generator(np.random.PCG64(seed))

        def read(suffix, key):
            data = gzip.decompress((folder / (label + suffix)).read_bytes())
            require(hashlib.sha256(data).hexdigest() == audit["cells"][label][key], "changed data")
            return map(json.loads, data.splitlines())

        for i, (r, s) in enumerate(
            zip(
                read(".jsonl.gz", "records_sha256"),
                read(".verified.gz", "verified_sha256"),
                strict=True,
            )
        ):
            require(i == r["replica"] == s["replica"] and r["world"] == s["world"], "wrong pair")
            draws(rng, r)
            theta = world(r["world"])[3]
            for condition in CONDITIONS:
                count = stats[condition]
                pair = s["results"][condition]
                choice = r["baseline"]["choices"][condition]
                a, b = pair["control"], pair["triage"]
                require(
                    a["action"] == choice["control"]["action"]
                    and b["action"] == choice["triage"]["request"]["action"],
                    "wrong action",
                )
                diag = pair["numerical"]
                lo, hi = map(F, diag["outer"])
                x, y = map(F, diag["inner"])
                possible = lo <= T < hi and (T < x or y <= T)
                require(
                    possible == diag["attempted"] == (choice["triage"]["candidate"] is not None),
                    "incorrect attempt",
                )
                count["attempt"] += int(possible)
                count["saving"] += int(a["spend"] > b["spend"])
                correct = []
                for key, rec in (("control", a), ("triage", b)):
                    lower, upper = F(rec["lower"]), F(rec["upper"])
                    ok = int((lower > T and theta > T) or (upper <= T and theta <= T))
                    require(
                        ok == rec["correct"] and rec["covered"] == int(lower <= theta <= upper),
                        "wrong classification",
                    )
                    correct.append(ok)
                    count[key] += ok
                count["wins"] += int(correct[1] > correct[0])
                count["losses"] += int(correct[1] < correct[0])
            n += 1
    require(n == CFG["shards"] * CFG["per_shard"], "wrong denominator")
    errors = []
    tail = float(CFG["family_error"]) / (2 * CFG["family"])
    for name, counts in stats.items():
        for arm in ("control", "triage"):
            require(summary[name][arm]["correct"] == counts[arm], "wrong reward")
        for key, e in summary[name]["effects"].items():
            if key == "correct_gain":
                lower, upper = endpoints(counts["wins"], n, tail / 2)
                a, b = endpoints(counts["losses"], n, tail / 2)
                lower, upper = lower - b, upper - a
                point = (counts["wins"] - counts["losses"]) / n
            else:
                lower, upper = endpoints(counts[key], n, tail)
                point = counts[key] / n
            require(e["estimate"] == point, "wrong estimate")
            errors.extend([lower - float(F(e["low"])), float(F(e["high"])) - upper])
    require(
        len(errors) == 2 * CFG["family"] and min(errors) >= -1e-14 and max(errors) < 2.01e-10,
        "interval cross-check failed",
    )
    result = dict(matched_trials=n, intervals=len(errors) // 2, max_outward_difference=max(errors))
    (folder / "crosscheck.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result)


if __name__ == "__main__":
    crosscheck(Path(sys.argv[1]))
