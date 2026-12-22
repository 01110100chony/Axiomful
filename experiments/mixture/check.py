"""Independent RNG, directional width, LP forecast and exact-interval cross-checks."""

from collections import Counter
from fractions import Fraction as F
import gzip
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np

from axiom_portable.verify import require
from experiments.transition.check import alternate_width, determinant, baseline, beta_bounds
from experiments.regions.check import contains
from .audit import read, save
from .design import CFG, ARMS, PAIRS, labels, inputs


def replay(rng, r, *, fixed=None):
    idx = [int(rng.integers(n)) for n in (3, 2, 3, 4, 2, 6)]
    if fixed is not None:
        idx[:3] = fixed
    i, b, g, j, side, t = idx
    order = rng.permutation(4).tolist()
    require(r["indices"] == idx and r["order"] == order, "different population draw")
    n = (7168, 8192, 8960)[i]
    budget = (4096, 16384)[b]
    name, base = CFG["matrices"][j]
    matrix = np.array(base)[order]
    require(np.all(matrix.sum(0) == 100) and np.all(matrix >= 0), "invalid response")
    num = 250 + (2 * side - 1) * (35 + 15 * t)
    mix = ("low", "equal", "high")[g]
    weights = np.array([[18, 1, 1], [1, 1, 1], [1, 18, 1]][g])
    x = np.append(weights * (1000 - num), weights.sum() * num)
    q = (matrix @ x) / (weights.sum() * 100000)
    R = matrix / 100

    def cal(size):
        return np.array([rng.multinomial(size // 4, p) for p in R.T]).T.tolist()

    counts = dict(y=rng.multinomial(n, q).tolist(), cal=cal(20480 - n))
    inc = dict(measure=dict(y=rng.multinomial(budget, q).tolist()), calibrate=dict(cal=cal(budget)))
    require(r["counts"] == counts and r["increments"] == inc, "different observations")
    return name, mix, budget, F(num, 1000), R, q


def check_assignment(r):
    s = r["scores"]
    a = r["actions"]
    err = baseline(
        dict(
            r,
            scores={k: v for k, v in s.items() if k not in ("weighted", "masses")},
            actions={k: v for k, v in a.items() if k != "weighted"},
        )
    )
    if not s or not s["determinant"]:
        require(
            a["weighted"] == a["triage"] and s.get("masses") is None and s.get("weighted") is None,
            "bad fallback",
        )
        return err
    c = r["counts"]
    y, cal = c["y"], c["cal"]

    def replace(j, col):
        return determinant([row[:j] + [v] + row[j + 1 :] for row, v in zip(cal, col, strict=True)])

    v = [
        max(F(0), F(sum(map(sum, cal)) * replace(j, y), 4 * sum(y) * determinant(cal)))
        for j in range(4)
    ]
    x = [z / sum(v) for z in v]
    require(list(map(F, s["masses"])) == x, "bad mass estimate")
    w = [replace(3, [int(i == j) for i in range(4)]) for j in range(4)]

    def widths(proof):
        lo, hi = proof["R"]
        return [alternate_width(w, [r[j] for r in lo], [r[j] for r in hi]) for j in range(4)]

    p = r["plan"]
    old, new = widths(p["initial"]), widths(p["forecasts"]["calibrate"]["projection"])
    change = sum(x[j] * (old[j] - new[j]) for j in range(4))
    m = F(s["full"][0], 4)
    require(list(map(F, s["weighted"])) == [m, change], "different contractions")
    choice = a["triage"] if m == change else "measure" if m > change else "calibrate"
    require(a["weighted"] == choice, "different weighted action")
    return err


def check(folder):
    rows, audit = read(folder)
    report = json.loads((folder / "summary.json").read_bytes())
    require(
        not audit["failures"] and report["inputs"] == inputs(), "failed proofs or changed inputs"
    )
    results = {a: Counter() for a in ARMS}
    contrasts = {
        (f"{mix}_{b}", n): Counter()
        for mix, b, n in product(CFG["mixtures"], CFG["budgets"], CFG["main"])
    }
    contrasts.update({(mix, 8192): Counter() for mix in CFG["mixtures"]})
    by_rule = {pair: Counter() for pair in PAIRS}
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(labels()))
    n = 0
    error = 0
    missed = []
    for label, seed in zip(labels(), seeds, strict=True):
        rng = np.random.Generator(np.random.PCG64(seed))
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for i, line in enumerate(f):
                r = json.loads(line)
                s = rows[n]
                n += 1
                name, mix, budget, theta, R, q = replay(rng, r)
                require(
                    s["replica"] == r["replica"] == i
                    and s["indices"] == r["indices"]
                    and s["mixture"] == mix
                    and s["budget"] == budget
                    and s["family"] == name
                    and s["pending"] == bool(r["ends"])
                    and s["main"] == sum(r["counts"]["y"])
                    and s["actions"] == r["actions"]
                    and s["scores"] == r["scores"],
                    "wrong pair",
                )
                error = max(error, check_assignment(r))
                start = contains(r["plan"]["initial"], R, q)
                rewards = {}
                for a, choice in s["actions"].items():
                    obs = s["outcomes"][choice]
                    lo, hi = F(obs["lower"]), F(obs["upper"])
                    ok = int(lo > F(1, 4) and theta > F(1, 4) or hi <= F(1, 4) and theta <= F(1, 4))
                    covered = int(lo <= theta <= hi)
                    require(
                        (ok, covered) == (obs["correct"], obs["covered"]),
                        "wrong endpoint classification",
                    )
                    rewards[a] = ok
                    results[a].update(
                        correct=ok,
                        covered=covered,
                        observed_boxes=int(
                            start and (not s["pending"] or contains(r["ends"][choice], R, q))
                        ),
                        spend=budget * s["pending"],
                    )
                    if not covered:
                        missed.append(
                            dict(
                                shard=label,
                                replica=i,
                                arm=a,
                                choice=choice,
                                theta=str(theta),
                                decision=obs["decision"],
                            )
                        )
                if s["pending"]:
                    for tag in (
                        [f"{mix}_{budget}", mix] if s["main"] == 8192 else [f"{mix}_{budget}"]
                    ):
                        contrasts[tag, s["main"]][rewards["measure"] - rewards["calibrate"]] += 1
                    for a, b in PAIRS:
                        by_rule[a, b][rewards[a] - rewards[b]] += 1
    for arm, total in results.items():
        saved = report["all"]["arms"][arm]
        require(
            total["correct"] == saved["correct"]
            and total["covered"] == saved["covered"]
            and total["spend"] == report["all"]["total_spend"],
            "incorrect aggregate",
        )
    errors = []

    def test(count, e):
        w, lost, m = count[1], count[-1], count.total()
        if m == 0:
            require(e is None, "unexpected claim")
            return
        require(
            (w, lost, m, (w - lost) / m) == (e["wins"], e["losses"], e["n"], e["estimate"]),
            "bad pair difference",
        )
        lo, hi = beta_bounds(w, lost, m, 30)
        errors.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])

    for key, panel in report["panels"].items():
        for g in panel["groups"]:
            test(contrasts[key, g["main"]], g["effect"])
    for mix, g in report["center"].items():
        test(contrasts[mix, 8192], g["effect"])
    left, right = [report["center"][mix]["effect"] for mix in ("low", "high")]
    primary = report["primary"]
    require(
        F(primary["low"]) == F(left["low"]) - F(right["high"])
        and F(primary["high"]) == F(left["high"]) - F(right["low"])
        and primary["estimate"] == left["estimate"] - right["estimate"],
        "wrong primary difference",
    )
    for (a, b), c in by_rule.items():
        test(c, report["comparisons"][a + "_vs_" + b])
    require(
        n == audit["trials"]
        and len(contrasts) + len(by_rule) == 30 == len(errors) // 2
        and min(errors) >= -1e-14
        and max(errors) < 3.01e-10
        and error < 5e-10,
        "independent cross-check failed",
    )
    result = dict(
        matched=n,
        intervals=len(errors) // 2,
        max_outward_difference=max(errors),
        max_forecast_difference=error,
        paths=results,
        missed_targets=missed,
    )
    save(folder / "crosscheck.json", result)
    print(n, "subjects", len(errors) // 2, "intervals", len(missed), "missed paths")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
