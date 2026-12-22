"""Numerical cross-check with independently reconstructed populations, scores and fit."""

from collections import Counter
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import sys

import numpy as np

from axiom_portable.verify import require
from experiments.attribution.check import bounds
from experiments.choice.check import projected
from experiments.regions.check import contains
from .archive import read, save
from .design import CFG, labels, SPLITS, PAIRS, inputs


def replay(rng, split, row):
    # Rebuild all probabilities from integer units, independently of Fraction assembly.
    responses = CFG[split]["responses"]
    indices = [int(rng.integers(n)) for n in (3, 2, len(responses), 2, 3)]
    i, j, d, side, margin = indices
    order = rng.permutation(4).tolist()
    require(row["indices"] == indices and row["order"] == order, "changed design draw")
    n, k = CFG["sizes"][i]
    b = CFG["budgets"][j]
    name, scale, matrix = responses[d]
    numerator = 25000 + (2 * side - 1) * scale * (80 + 20 * margin)
    mass = [(100000 - numerator) * w for w in (45, 35, 20)] + [100 * numerator]
    raw = np.asarray(matrix, dtype=np.int64)[order]
    q = (raw @ mass) / 1_000_000_000
    r = raw / 100
    require(
        np.all(raw.sum(axis=0) == 100)
        and np.all(raw >= 0)
        and min(mass) > 0
        and sum(mass) == 10_000_000,
        "invalid response law",
    )

    def draw(size):
        return np.array([rng.multinomial(size // 4, p) for p in r.T]).T.tolist()

    counts = dict(y=rng.multinomial(n, q).tolist(), cal=draw(k))
    inc = dict(measure=dict(y=rng.multinomial(b, q).tolist()), calibrate=dict(cal=draw(b)))
    require(row["counts"] == counts and row["increments"] == inc, "RNG mismatch")
    return name, F(numerator, 100000), r, q


def baseline(row, training):
    p = row["plan"]
    req = p["request"]
    counts = row["counts"]
    cal = np.array(counts["cal"], dtype=np.int64)
    y = np.array(counts["y"], dtype=np.int64)
    n = int(y.sum())
    k = int(cal.sum())
    actual = cal[:, 3]
    rest = cal[:, :3].sum(axis=1)
    delta = np.abs(3 * actual - rest)
    nuisance = int(np.argmax(abs(n * actual - (k // 4) * y)))
    selected = [
        int(np.argmax(delta)),
        nuisance,
        nuisance,
        nuisance,
        int(np.argmax(abs(3 * (k // 4) * y - n * rest))),
    ]
    require(p["initial"]["region"]["rows"] == selected, "different cross assignment")
    if not p["forecasts"]:
        require(
            row["baseline"] == {} and set(row["actions"].values()) == {req["action"]},
            "changed stop",
        )
        return 0
    z = F(4 * int(delta.max()), 3 * k)
    i, j = row["indices"][:2]
    g = f"{i}_{j}_" + ("high" if 2 * z >= 1 else "low")
    m, c = (req["resolution_ticks"][a] for a in ("measure", "calibrate"))
    gap = F(m - c, 10**12)
    key = g + "_" + ("near" if 10 * abs(gap) <= 1 else "negative" if gap < 0 else "positive")
    tie = "measure" if n <= k else "calibrate"
    first = "measure" if m > c else "calibrate" if c > m else tie
    features = dict(group=g, contrast=str(z), gap=m - c, bin=key)
    actions = dict(triage=first, balance=tie, measure="measure", calibrate="calibrate")
    if training is not None:
        n0, d = training[key]
        estimate = (F(d, 20) + gap) / (1 + F(n0, 20))
        features.update(estimate=str(estimate))
        actions["learned"] = "measure" if estimate > 0 else "calibrate" if estimate < 0 else first
    require(row["baseline"] == features and row["actions"] == actions, "wrong features or choices")
    return max(
        abs(projected(p, a)[0] - req["resolution_ticks"][a] / 10**12)
        for a in ("measure", "calibrate")
    )


def check(root):
    model = json.loads((root / "model.json").read_bytes())
    summary = json.loads((root / "summary.json").read_bytes())
    require(summary["inputs"] == inputs(model), "different analysis model")
    training = {
        f"{i}_{j}_{b}_{t}": [0, 0]
        for i in range(3)
        for j in range(2)
        for b in ("low", "high")
        for t in ("negative", "near", "positive")
    }
    effects = {
        f"{i}_{j}_{b}": Counter() for i in range(3) for j in range(2) for b in ("low", "high")
    }
    pairs = {a + "_vs_" + b: Counter() for a, b in PAIRS}
    tally = {a: Counter() for a in ("triage", "learned", "balance", "measure", "calibrate")}
    totals = Counter()
    max_error = 0
    for split in SPLITS:
        dev = split == "development"
        folder = root / split
        verified, audit = read(folder, split, None if dev else model)
        require(not audit["failures"], "incomplete paths")
        if dev:
            require(
                {k: v["records_sha256"] for k, v in audit["cells"].items()} == model["development"],
                "changed development streams",
            )
        seeds = np.random.SeedSequence(CFG[split]["seed"]).spawn(len(labels(split)))
        for label, seed in zip(labels(split), seeds, strict=True):
            rng = np.random.Generator(np.random.PCG64(seed))
            with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
                for i, line in enumerate(f):
                    r = json.loads(line)
                    s = verified[totals[split]]
                    totals[split] += 1
                    name, theta, R, q = replay(rng, split, r)
                    require(
                        s["replica"] == r["replica"] == i
                        and s["response"] == name
                        and s["actions"] == r["actions"]
                        and s["baseline"] == r["baseline"]
                        and s["indices"] == r["indices"]
                        and s["pending"] == bool(r["ends"]),
                        "pair mismatch",
                    )
                    max_error = max(max_error, baseline(r, None if dev else training))
                    hits = {}
                    start = contains(r["plan"]["initial"], R, q)
                    for arm, a in r["actions"].items():
                        obs = s["outcomes"][a]
                        lo, hi = F(obs["lower"]), F(obs["upper"])
                        correct = int(
                            (lo > F(1, 4) and theta > F(1, 4))
                            or (hi <= F(1, 4) and theta <= F(1, 4))
                        )
                        covered = int(lo <= theta <= hi)
                        require(
                            correct == obs["correct"] and covered == obs["covered"],
                            "wrong reward or coverage",
                        )
                        hits[arm] = correct
                        if not dev:
                            tally[arm].update(
                                correct=correct,
                                covered=covered,
                                observed_boxes=int(
                                    start and (not s["pending"] or contains(r["ends"][a], R, q))
                                ),
                                spend=s["budget"] * s["pending"],
                            )
                    if not s["pending"]:
                        continue
                    difference = hits["measure"] - hits["calibrate"]
                    if dev:
                        cell = training[s["baseline"]["bin"]]
                        cell[0] += 1
                        cell[1] += difference
                    else:
                        effects[s["baseline"]["group"]][difference] += 1
                        for a, b in PAIRS:
                            pairs[a + "_vs_" + b][hits[a] - hits[b]] += 1
        require(totals[split] == audit["trials"], "missing subjects")
        if dev:
            require(
                {k: [v["n"], v["d"]] for k, v in model["bins"].items()} == training,
                "training differs",
            )
    for arm, t in tally.items():
        a = summary["all"]["arms"][arm]
        require(
            t["correct"] == a["correct"]
            and t["covered"] == a["covered"]
            and t["spend"] == summary["all"]["total_spend"],
            "aggregate mismatch",
        )
    errors = []
    for key, count in (effects | pairs).items():
        e = summary["comparisons"][key] if key in pairs else summary["strata"][key]["effect"]
        w, lost, n = count[1], count[-1], count.total()
        if not n:
            require(e is None, "unexpected empty claim")
            continue
        require(
            (e["wins"], e["losses"], e["n"], e["estimate"]) == (w, lost, n, (w - lost) / n),
            "wrong effect",
        )
        lo, hi = bounds(w, lost, n, 0.05 / 72)
        errors.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])
    require(
        len(effects) + len(pairs) == 18
        and min(errors) >= -1e-14
        and max(errors) < 2.01e-10
        and max_error < 5e-10,
        "independent check failed",
    )
    report = dict(
        matched=totals,
        fit_bins=len(training),
        intervals=len(errors) // 2,
        max_outward_difference=max(errors),
        max_forecast_difference=max_error,
        validation=tally,
    )
    save(root / "crosscheck.json", report)
    print(report)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
