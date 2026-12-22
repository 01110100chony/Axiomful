"""Independent RNG, directional width, LP forecast and exact-interval cross-checks."""

from collections import Counter
from fractions import Fraction as F
import gzip
from itertools import permutations, product
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta

from axiom_portable.verify import GRID, require
from experiments.choice.check import projected
from experiments.regions.check import contains
from .audit import read, save
from .design import CFG, ARMS, PAIRS, PANELS, labels, inputs

PERMS = [
    (p, (-1) ** sum(p[i] > p[j] for i in range(4) for j in range(i + 1, 4)))
    for p in permutations(range(4))
]


def determinant(a):
    return sum(sign * a[0][i] * a[1][j] * a[2][k] * a[3][h] for (i, j, k, h), sign in PERMS)


def alternate_width(w, lo, hi):
    """Layer-cake representation of w dot p and sharp bounds on every upper set."""
    levels = sorted(set(w))
    result = 0
    for left, right in zip(levels, levels[1:]):
        upper = min(
            sum(v for c, v in zip(w, hi) if c >= right),
            GRID - sum(v for c, v in zip(w, lo) if c < right),
        )
        lower = max(
            sum(v for c, v in zip(w, lo) if c >= right),
            GRID - sum(v for c, v in zip(w, hi) if c < right),
        )
        require(upper >= lower, "empty projection")
        result += (right - left) * (upper - lower)
    return result


def contractions(p, w):
    def spread(proof):
        main = alternate_width(w, *proof["q"])
        lower, upper = proof["R"]
        total = sum(
            alternate_width(w, [r[i] for r in lower], [r[i] for r in upper]) for i in range(4)
        )
        return 4 * main, total

    a, b = spread(p["forecasts"]["measure"]["projection"])
    c, d = spread(p["forecasts"]["calibrate"]["projection"])
    require((c, b) == spread(p["initial"]), "untouched projected boxes changed")
    return [c - a, b - d]


def replay(rng, r, *, size_index=None):
    i, j, g, side, t = [int(rng.integers(n)) for n in (9, 4, 2, 2, 5)]
    if size_index is not None:
        i = size_index
    order = rng.permutation(4).tolist()
    require(r["indices"] == [i, j, g, side, t] and r["order"] == order, "different population draw")
    n = CFG["main"][i]
    k = 20480 - n
    name, h, base = CFG["matrices"][j]
    change = np.outer([0, 1, 0, -1], [1, -1, 0, 0]) * g * h
    matrix = np.array(base) + change
    require(
        np.all(matrix.sum(0) == 100)
        and np.all(matrix >= 0)
        and np.array_equal(matrix.sum(1), np.sum(base, axis=1))
        and np.array_equal(matrix[:, 3], np.array(base)[:, 3]),
        "unmatched family",
    )
    matrix = matrix[order]
    num = 250 + (2 * side - 1) * CFG["margins"][t]
    x = [1000 - num] * 3 + [3 * num]
    q = (matrix @ x) / 300000
    R = matrix / 100

    def cal(size):
        return np.array([rng.multinomial(size // 4, p) for p in R.T]).T.tolist()

    counts = dict(y=rng.multinomial(n, q).tolist(), cal=cal(k))
    inc = dict(measure=dict(y=rng.multinomial(16384, q).tolist()), calibrate=dict(cal=cal(16384)))
    require(r["counts"] == counts and r["increments"] == inc, "different observations")
    return name, ("flat", "tilted")[g], F(num, 1000), R, q


def baseline(r):
    p = r["plan"]
    req = p["request"]
    c = r["counts"]
    cal = np.array(c["cal"], dtype=np.int64)
    y = np.array(c["y"])
    n, k = int(y.sum()), int(cal.sum())
    target, other = cal[:, 3], cal[:, :3].sum(1)
    priority = int(np.argmax(abs(3 * target - other)))
    rest = int(np.argmax(abs(n * target - (k // 4) * y)))
    last = int(np.argmax(abs(3 * (k // 4) * y - n * other)))
    require(
        p["initial"]["region"]["rows"] == [priority, rest, rest, rest, last], "wrong row choices"
    )
    if not p["forecasts"]:
        require(not r["scores"] and set(r["actions"].values()) == {req["action"]}, "changed gate")
        return 0
    m, b = (req["resolution_ticks"][a] for a in ("measure", "calibrate"))
    a = "measure" if m > b or (m == b and n <= k) else "calibrate"
    det = determinant(c["cal"])
    w = [determinant([row[:3] + [int(i == j)] for i, row in enumerate(c["cal"])]) for j in range(4)]
    require(
        [sum(w[i] * int(cal[i, j]) for i in range(4)) for j in range(4)] == [0, 0, 0, det],
        "wrong dual direction",
    )
    row = contractions(p, [int(i == priority) for i in range(4)])
    full = contractions(p, w) if det else None
    require(r["scores"] == dict(row=row, full=full, determinant=det), "different widths")

    def pick(v):
        if not v or v[0] == v[1]:
            return a
        return ("calibrate", "measure")[v[0] > v[1]]

    require(
        r["actions"]
        == dict(row=pick(row), full=pick(full), triage=a, measure="measure", calibrate="calibrate"),
        "choice mismatch",
    )
    return max(
        abs(projected(p, key)[0] - req["resolution_ticks"][key] / 10**12)
        for key in ("measure", "calibrate")
    )


def beta_bounds(w, lost, n, family=33):
    tail = 0.05 / (4 * family)

    def cp(k, m):
        return (
            beta.ppf(tail, k, m + 1 - k) if k else 0,
            beta.isf(tail, k + 1, m - k) if k < m else 1,
        )

    d = w + lost
    points = [a * (2 * b - 1) for a, b in product(cp(d, n), cp(w, d))]
    return min(points), max(points)


def check(folder):
    rows, audit = read(folder)
    report = json.loads((folder / "summary.json").read_bytes())
    require(
        not audit["failures"] and report["inputs"] == inputs(), "failed proofs or changed inputs"
    )
    results = {a: Counter() for a in ARMS}
    contrasts = {(panel, n): Counter() for panel in PANELS for n in CFG["main"]}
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
                name, geometry, theta, R, q = replay(rng, r)
                require(
                    s["replica"] == r["replica"] == i
                    and s["indices"] == r["indices"]
                    and s["geometry"] == geometry
                    and s["family"] == name
                    and s["pending"] == bool(r["ends"])
                    and s["main"] == sum(r["counts"]["y"])
                    and s["actions"] == r["actions"]
                    and s["scores"] == r["scores"],
                    "wrong pair",
                )
                error = max(error, baseline(r))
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
                        spend=16384 * s["pending"],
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
                    for tag in ("pooled", geometry):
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
        lo, hi = beta_bounds(w, lost, m)
        errors.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])

    for key, panel in report["panels"].items():
        for g in panel["groups"]:
            test(contrasts[key, g["main"]], g["effect"])
    for (a, b), c in by_rule.items():
        test(c, report["comparisons"][a + "_vs_" + b])
    require(
        n == audit["trials"]
        and len(contrasts) + len(by_rule) == 33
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
    print(result)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
