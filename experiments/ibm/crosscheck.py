"""Separate numerical check from packed vectors. No AXIOM implementation imports."""

from collections import Counter, defaultdict
import csv
from fractions import Fraction as F
from functools import cache
from math import isclose, isqrt
from pathlib import Path
from random import Random

from scipy.special import betaincinv
from scipy.stats import fisher_exact

ROOT = Path(__file__).resolve().parents[2] / "results" / "ibm"
GRID = 10**10


def check(ok, case):
    if not ok:
        raise ValueError(case)


@cache
def band(k, n, method):
    if method == "binary":

        def tick(j):
            if not j:
                return 0
            p = float(betaincinv(j, n - j + 1, 1 / 120))
            return int(p * GRID)

        return F(tick(k), GRID), 1 - F(tick(n - k), GRID)
    cost = {"archive_5": 5, "archive_13": 13}[method]
    h = isqrt(cost * GRID**2 // (2 * n))
    if 2 * n * h * h < cost * GRID**2:
        h += 1
    return max(F(), F(k, n) - F(h, GRID)), min(F(1), F(k, n) + F(h, GRID))


def projected(y, a, b):
    # Feasible ends are among the intersections and the unit endpoints.
    candidates = {F(), F(1)}
    for i in (0, 1):
        if a[i] != b[i]:
            candidates.add((y[1 - i] - b[i]) / (a[i] - b[i]))
    valid = [
        x
        for x in candidates
        if 0 <= x <= 1 and a[0] * x + b[0] * (1 - x) <= y[1] and a[1] * x + b[1] * (1 - x) >= y[0]
    ]
    return (str(min(valid)), str(max(valid))) if valid else ("", "")


def split(raw, permute):
    j = raw["path"]
    halves = []
    for state, key in enumerate(("zero", "one")):
        n = int(raw["shots"]) // 2
        stream = f"{int(raw[key], 16):0{n * 2}b}"
        if permute:
            indices = list(range(n * 2))
            Random("axiom-ibm-1/" + j + "/" + str(state)).shuffle(indices)
            stream = "".join(map(stream.__getitem__, indices))
        halves.append((stream[:n].count("0"), stream[n:]))
    return (halves[0][0], halves[1][0], n), [p[1] for p in halves]


def validate(shots, cases):
    groups = defaultdict(list)
    controls = {}
    expected = {}
    for j, s in shots.items():
        groups[j.rsplit("/", 1)[0], s["chain"], s["basis"]].append(j)
        for shuffle in (False, True):
            cal, streams = split(s, shuffle)
            if not shuffle:
                controls[j] = cal
                for x, vector in zip((100, 0), streams):
                    expected[j, "pure", x, "binary"] = (
                        j,
                        cal,
                        vector.count("0"),
                        len(vector) * x // 100,
                    )
            rng = Random("axiom-ibm-1/" + j + "/mix")
            indices = [rng.randint(1, 100) for _ in streams[0]]
            for x in (25, 50, 55, 75):
                sample = [streams[int(u > x)][i] for i, u in enumerate(indices)]
                for method in ["binary", "archive_5", "archive_13"] if shuffle else ["binary"]:
                    expected[j, "randomized" if shuffle else "ordered", x, method] = (
                        j,
                        cal,
                        sample.count("0"),
                        sum(u <= x for u in indices),
                    )
    for group in groups.values():
        if len(group) > 1:
            group.sort(key=lambda s: int(s.split("job_")[1]))
            for first, second in zip(group, group[1:] + group[:1]):
                for x in (0, 100):
                    expected[second, "transfer", x, "binary"] = (
                        first,
                        controls[first],
                        *expected[second, "pure", x, "binary"][2:],
                    )
    sizes = Counter(key[1] for key in expected)
    for row in cases:
        j, arm, x, method = row["path"], row["arm"], int(row["x_percent"]), row["method"]
        key = j, arm, x, method
        source, (a, b, m), y, k = expected.pop(key)
        n = int(shots[j]["shots"]) // 2
        check(
            source == row["calibration"]
            and (n, m, y, a, b, k)
            == tuple(int(row[col]) for col in ("n", "m", "y", "a", "b", "chosen_zero")),
            key,
        )
        interval = projected(band(y, n, method), band(a, m, method), band(b, m, method))
        check(interval == (row["low"], row["high"]), key)
        verdict = "refused"
        if interval[0]:
            low, high = map(F, interval)
            verdict = "above" if 2 * low > 1 else "at_or_below" if 2 * high <= 1 else "inconclusive"
        check(verdict == row["verdict"], key)
        if arm in ("pure", "transfer"):
            z = a if x else b
            p = fisher_exact([[y, n - y], [z, m - z]]).pvalue
            check(
                isclose(p, float(row["fisher_p"]), rel_tol=1e-8, abs_tol=1e-290)
                and (p <= 0.05 / sizes[arm]) == bool(int(row["rejected"])),
                key,
            )
    check(not expected, "missing rows")
    return dict(sizes)


def sensitivity(shots, rows):
    groups = defaultdict(list)
    for j, s in shots.items():
        groups[j.rsplit("/", 1)[0], s["chain"], s["basis"]].append(j)
    pairs = {}
    for group in groups.values():
        if len(group) > 1:
            ordered = sorted(group, key=lambda s: int(s.split("job_")[1]))
            pairs.update(zip(ordered, ordered[-1:] + ordered[:-1], strict=True))
    pending = {
        (j, x, arm, h)
        for j in pairs
        for x in (25, 45, 50, 55, 75)
        for arm, h in (("same", 0), ("other", 0), ("other", 5), ("other", 10))
    }
    check(len(pending) == 360, "incomplete transfer match")
    for row in rows:
        j, x, arm, h = row["path"], int(row["x_percent"]), row["arm"], int(row["radius_pp"])
        pending.remove((j, x, arm, h))
        src = j if arm == "same" else pairs[j]
        (a, b, m), _ = split(shots[src], False)
        (_, _, n), vectors = split(shots[j], False)
        rng = Random("axiom-ibm-1/" + j + "/mix")
        sample = [int(rng.randrange(100) >= x) for _ in range(n)]
        y = sum(vectors[s][i] == "0" for i, s in enumerate(sample))
        check(
            row["calibration"] == src
            and (n, m, y, a, b, n - sum(sample))
            == tuple(int(row[k]) for k in ("n", "m", "y", "a", "b", "chosen_zero")),
            j,
        )
        q = band(y, n, "binary")
        u, w = band(a, m, "binary"), band(b, m, "binary")

        def expanded(rad):
            return [(max(F(), left - rad), min(F(1), r + rad)) for left, r in (u, w)]

        lo, hi = projected(q, *expanded(F(h, 100)))
        check((lo, hi) == (row["low"], row["high"]), j)
        answer = (
            "above"
            if lo and F(lo) > F(1, 2)
            else "at_or_below"
            if hi and F(hi) <= F(1, 2)
            else "inconclusive"
            if lo
            else "refused"
        )
        check(
            row["verdict"] == answer
            and int(row["wrong"])
            == int((answer == "above" and x <= 50) or (answer == "at_or_below" and x > 50)),
            j,
        )
        ticks = int(row["needed_ticks"])
        check(0 <= ticks <= GRID, j)
        for k in range(max(0, ticks - 1), ticks + 1):
            left, r = projected(q, *expanded(F(k, GRID)))
            check(bool(left and F(left) <= F(x, 100) <= F(r)) == (k == ticks), j)
    check(not pending, "missing sensitivity inputs")


def main():
    with (ROOT / "shots.csv").open(encoding="ascii") as f:
        shots = {row["path"]: row for row in csv.DictReader(f)}
    check(len(shots) == 352, "missing snapshots")
    with (ROOT / "cases.csv").open(encoding="ascii") as f:
        print(
            "Reconstructed counts, projections, decisions and Fisher checks",
            validate(shots, csv.DictReader(f)),
        )
    with (ROOT / "sensitivity.csv").open(encoding="ascii") as f:
        sensitivity(shots, csv.DictReader(f))
    print("360 transfer sensitivity rows and minimum widenings agree")


if __name__ == "__main__":
    main()
