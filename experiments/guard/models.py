"""Exact count laws for the 11 profiles and a protected replay of the hidden arm."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
from functools import cache
import hashlib
from itertools import accumulate, product
from math import comb, prod
from random import Random

from axiom_portable import verify as v
from experiments.ibm.archive import require
from . import study as s

N = 4096
SEEDS = (835097, 219421)
SIZES = (1024, 1024, 128, 1024)
PROFILES = {
    # x, current command response (thousandths)
    "stable": (F(3, 4), 960, 40),
    "tie": (s.HALF, 960, 40),
    "tolerance": (s.HALF, 960, 90),
    "small": (s.HALF, 960, 120),
    "up": (F(9, 20), 960, 240),
    "down": (F(11, 20), 760, 40),
    "reversed": (F(3, 4), 40, 960),
    "singular": (F(3, 4), 500, 500),
    "clean": (s.HALF, 999, 1),
    "twin": (F(131, 230), 960, 40),
    "hidden": (F(9, 20), 960, 40),
    "protected": (F(9, 20), 960, 40),
}
KEYS = tuple(m + "_wrong" for m in s.METHODS) + ("guard_issued", "topup", "joint_failure")
FAMILY = len(KEYS) * len(SEEDS) * len(PROFILES)


def law(name, sizes):
    n, m, h, t = sizes
    x, u, w = PROFILES[name]
    a, b = F(u, 1000), F(w, 1000)
    old = (a, b) if name == "clean" else (F(24, 25), F(1, 25))
    drift = max(abs(a - old[0]), abs(b - old[1]))
    src_b = F(6, 25) if name in ("hidden", "protected") else b
    q = x * a + (1 - x) * src_b
    gap = v.GRID // 5 if name == "protected" else 0
    columns = ((n, q), (m, old[0]), (m, old[1]), (h, a), (h, b), (t - h, a), (t - h, b))
    return x, drift, gap, columns


@cache
def mass(n, p):
    a, b = p.numerator, p.denominator - p.numerator
    weights = tuple(comb(n, j) * a**j * b ** (n - j) for j in range(n + 1))
    require(sum(weights) == p.denominator**n, "binomial total")
    return weights


@cache
def cdf(n, p):
    return tuple(accumulate(mass(n, p)))


def observations(name, seed):
    _, _, _, columns = law(name, SIZES)
    if name in ("hidden", "protected"):
        require(columns == law("twin", SIZES)[3], "twin laws differ")
        name = "twin"
    rng = Random(f"axiom-guard/{seed}/{name}")
    streams = [cdf(n, p) for n, p in columns]
    for _ in range(N):
        yield tuple(bisect_right(col, rng.randrange(col[-1])) for col in streams)


def simulate(name, seed):
    x, d, g, _ = law(name, SIZES)
    stats = Counter()
    raw = hashlib.sha256()
    decisions = hashlib.sha256()
    for i, obs in enumerate(observations(name, seed)):
        result = s.score(obs, SIZES, g, x)
        looks, arms, start, stop = result
        if i < 16:
            s.replay(obs, SIZES, "0.2" if g else "0", result)
        raw.update((",".join(map(str, obs)) + "\n").encode())
        decisions.update(
            (",".join([start, stop, str(len(looks)), *(r[1] for r in arms)]) + "\n").encode()
        )
        stats["joint_failure"] += int(s.failed(looks, x, d))
        s.accumulate(stats, result, SIZES, x)
    limits = {k: list(v.binary_band(stats[k], N, F(1, 200 * FAMILY))) for k in KEYS}
    return dict(
        name=name,
        seed=seed,
        x=str(x),
        drift=str(d),
        gap_ticks=g,
        input_hash=raw.hexdigest(),
        action_hash=decisions.hexdigest(),
        simultaneous_ticks=limits,
        stats=s.rates(stats),
    )


def simulation():
    rows = []
    for seed in SEEDS:
        run = {name: simulate(name, seed) for name in PROFILES}
        for name in ("hidden", "protected"):
            require(run[name]["input_hash"] == run["twin"]["input_hash"], "different observations")
        require(run["hidden"]["action_hash"] == run["twin"]["action_hash"], "different output")
        rows.extend(run.values())
        print("Simulated", seed, flush=True)
    failed = [
        (r["seed"], r["name"])
        for r in rows
        if r["name"] != "hidden" and r["simultaneous_ticks"]["joint_failure"][1] * 20 > v.GRID
    ]
    return dict(
        profiles=rows,
        failed_stress_criteria=failed,
        grid=v.GRID,
        mc_family=FAMILY,
        sample_size=N,
        protocol=s.PROTOCOL,
    )


def exact():
    sizes = 6, 4, 3, 6
    names = ("up", "tie", "reversed", "protected")
    laws = {k: law(k, sizes) for k in names}
    masses = {k: [mass(n, p) for n, p in row[3]] for k, row in laws.items()}
    totals = {k: Counter() for k in names}
    checked = 0
    for obs in product(*(range(n + 1) for n, _ in laws["up"][3])):
        checked += 1
        for g, group in ((0, names[:-1]), (v.GRID // 5, names[-1:])):
            steps = s.path(obs, sizes, g)
            for k in group:
                x, d, _, _ = laws[k]
                weight = prod(col[value] for col, value in zip(masses[k], obs, strict=True))
                stats = totals[k]
                stats["total"] += weight
                stats["joint_failure"] += weight * s.failed(steps, x, d)
                stats["issued"] += weight * (steps[-1][2] in s.DIRECTIONS)
                stats["wrong"] += weight * s.wrong(steps[-1][2], x)
                stats["topup"] += weight * (len(steps) == 2)
    out = {}
    for name, stats in totals.items():
        total = stats.pop("total")
        require(total == prod(sum(col) for col in masses[name]), "missing mass")
        require(
            stats["wrong"] <= stats["joint_failure"] and 20 * stats["joint_failure"] <= total,
            "exact failure",
        )
        out[name] = {key: str(F(num, total)) for key, num in stats.items()}
    return dict(paths_per_profile=checked, probabilities=out)
