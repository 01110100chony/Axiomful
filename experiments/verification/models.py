"""Known-law experiments, including a false or incomplete reference record."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
from functools import cache
import hashlib
from random import Random

from axiom_portable import verification as a, verify as v
from experiments.ibm.archive import require

N = 4096
M = 2048
R = 2048
SEEDS = (312731, 859173)
BUDGETS = (64, 256, 1024)
T = F(1, 2)
D = F(1, 20)
C = (F(24, 25), F(1, 25))
PROFILES = {
    "twin": (F(131, 230), *C),
    "hidden": (F(9, 20), C[0], F(6, 25)),
    "boundary": (T, C[0], F(9, 100)),
    "rare": (F(1, 50), F(19, 25), C[1]),
    "reversed": (F(11, 20), C[1], C[0]),
}
KEYS = ("issued", "wrong", "within", "exceeded", "joint_failure")
MC_TAIL = F(1, 42000)


@cache
def cdf(n, p):
    successes, failures = p.numerator, p.denominator - p.numerator
    w = failures**n
    sums = [w]
    for j in range(n):
        w = w * (n - j) * successes // ((j + 1) * failures)
        sums.append(sums[-1] + w)
    require(sums[-1] == p.denominator**n, "bad cdf")
    return sums


def draw(rng, n, p):
    sums = cdf(n, p)
    return bisect_right(sums, rng.randrange(sums[-1]))


def inside(interval, truth):
    return interval[0] <= truth <= interval[1]


def ordinary(y, cal):
    tail = F(1, 120)
    iv = v.binary_project(
        v.binary_band(y, N, tail), *(v.binary_band(k, n, tail) for k, n in cal), 0
    )
    return v.decide(*iv, T) if iv else "inconclusive"


def observations(name, seed):
    x, u, w = PROFILES[name]
    q = x * u + (1 - x) * w
    r, s = x * u / q, x * (1 - u) / (1 - q)
    key = "twin" if name == "hidden" else name
    shared = Random(f"verification/{key}/{seed}")
    audits = {h: Random(f"verification/{name}/{seed}/{h}") for h in BUDGETS}
    for _ in range(R):
        y = draw(shared, N, q)
        cal = [(draw(shared, M, c), M) for c in C]
        for h, rng in audits.items():
            sample = [
                (min(h, size), draw(rng, min(h, size), p), 0) for size, p in ((y, r), (N - y, s))
            ]
            yield h, y, cal, sample


def outcomes(data, truth):
    x, u, w = truth
    true_gap = max(abs(u - C[0]), abs(w - C[1]))
    inputs = a.process(*data)
    bx, rates, signed, gap = a.contrast(*inputs)
    decision = v.decide(*bx, T)
    fail = not inside(bx, x) or any(not inside(i, c) for i, c in zip(inputs[3], C, strict=True))
    if rates is not None:
        for i, p in enumerate((u, w)):
            fail |= not inside(rates[i], p) or not inside(signed[i], p - C[i])
        fail |= not inside(gap, true_gap)
    issued = decision != "inconclusive"
    return {
        "issued": int(issued),
        "wrong": int(issued and ((decision == "above") != (x > T))),
        a.status(gap, D): 1,
        "joint_failure": int(fail),
    }


def simulate():
    rows = []
    shared = {}
    for seed in SEEDS:
        for name, truth in PROFILES.items():
            arms = [name] + (["unknown", "falsified"] if name == "hidden" else [])
            counts = {(arm, h): Counter() for arm in arms for h in BUDGETS}
            digests = {key: hashlib.sha256() for key in counts}
            locked = hashlib.sha256()
            for h, y, cal, sample in observations(name, seed):
                if h == BUDGETS[0]:
                    locked.update(f"{y},{cal[0][0]},{cal[1][0]}\n".encode())
                    base = ordinary(y, cal)
                for arm in arms:
                    m, k, _ = sample[0]
                    first = {"unknown": (m, k, m - k), "falsified": (m, m, 0)}.get(arm, sample[0])
                    audit = [first, sample[1]]
                    row = counts[arm, h]
                    row.update(outcomes((y, N, audit, cal), truth))
                    row.update(
                        n=1,
                        ordinary_issued=int(base != "inconclusive"),
                        ordinary_wrong=int(
                            base != "inconclusive" and ((base == "above") != (truth[0] > T))
                        ),
                        labels=m + sample[1][0],
                        unavailable=first[2],
                    )
                    vals = [y, cal[0][0], cal[1][0], *first, *sample[1]]
                    digests[arm, h].update((",".join(map(str, vals)) + "\n").encode())
            if name == "twin":
                shared[seed] = locked.hexdigest()
            if name == "hidden":
                require(shared[seed] == locked.hexdigest(), "mismatched worlds")
            for (arm, h), stats in counts.items():
                require(stats["n"] == R, "replicate count")
                limits = {k: v.binary_band(stats[k], R, MC_TAIL) for k in KEYS}
                rows.append(
                    dict(
                        arm=arm,
                        seed=seed,
                        h=h,
                        streams=digests[arm, h].hexdigest(),
                        locked=locked.hexdigest(),
                        stats={
                            k: stats[k]
                            for k in (
                                *KEYS,
                                "unsupported",
                                "unresolved",
                                "ordinary_issued",
                                "ordinary_wrong",
                                "n",
                                "labels",
                                "unavailable",
                            )
                        },
                        limits=limits,
                        criterion=None
                        if arm == "falsified"
                        else limits["joint_failure"][1] <= v.GRID // 20,
                    )
                )
            print("Simulated", seed, name, flush=True)
    require(len(rows) * len(KEYS) == 210, "MC allocation")
    return dict(grid=v.GRID, tail=str(MC_TAIL), cells=rows)
