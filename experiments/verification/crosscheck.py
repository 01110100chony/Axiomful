"""Independent numerical and combinatorial replay. No AXIOM imports."""

from bisect import bisect_left
import csv
from fractions import Fraction as F
from functools import cache
import hashlib
from itertools import product
import json
from math import comb
from pathlib import Path
from random import Random

import numpy as np
from scipy.special import betaincinv
from scipy.stats import hypergeom

RESULTS = Path(__file__).resolve().parents[2] / "results"
DIR = RESULTS / "verification"
G = 10**10


def check(ok, label):
    if not ok:
        raise ValueError(label)


def cp(n, k, missing=0, den=280):
    def low(j):
        p = betaincinv(np.maximum(1, j), n - j + 1, 1 / den)
        return np.where(j == 0, 0, np.floor(p * G) / G)

    return low(k), 1 - low(n - k - missing)


def corners(q, r, s, controls):
    x, u, v = [], [], []
    for y, z, o in product(q, r, s):
        cells = [y * z, y * (1 - z), (1 - y) * o, (1 - y) * (1 - o)]
        x.append(cells[0] + cells[2])
        with np.errstate(invalid="ignore", divide="ignore"):
            u.append(cells[0] / (cells[0] + cells[2]))
            v.append(cells[1] / (cells[1] + cells[3]))
    interval = np.min(x, axis=0), np.max(x, axis=0)
    cols = [(np.min(values, axis=0), np.max(values, axis=0)) for values in (u, v)]
    diffs = [(low - d, h - c) for (low, h), (c, d) in zip(cols, controls, strict=True)]
    lower = np.maximum(0, np.maximum.reduce([np.maximum(low, -h) for low, h in diffs]))
    upper = np.maximum.reduce([np.maximum(abs(low), abs(h)) for low, h in diffs])
    return interval, cols, diffs, (lower, upper)


@cache
def first(N, n, k):
    # Invert SciPy tails, resolving equality by integer summation.
    if N == n or not k:
        return k
    low = k - 1
    high = N - n + k
    while low + 1 < high:
        mid = (low + high) // 2
        value = hypergeom.sf(k - 1, N, mid, n)
        if abs(value - 1 / 280) < 1e-12:
            exact = sum(comb(mid, i) * comb(N - mid, n - i) for i in range(k, min(mid, n) + 1))
            keep = exact * 280 > comb(N, n)
        else:
            keep = value > 1 / 280
        if keep:
            high = mid
        else:
            low = mid
    return high


def finite(N, n, k):
    return first(N, n, k) / N, 1 - first(N, n, n - k) / N


def archive():
    with (RESULTS / "ibm/shots.csv").open() as f:
        shots = {r["path"]: r for r in csv.DictReader(f)}
    with (DIR / "archive.csv").open() as f:
        rows = list(csv.DictReader(f))
    check(len(rows) == 480, "archive length")

    def vectors(key):
        return [
            np.unpackbits(np.frombuffer(bytes.fromhex(shots[key][k]), dtype="uint8"))
            for k in ("zero", "one")
        ]

    for row in rows:
        src = row["snapshot"]
        pct, h, n, y = (int(row[k]) for k in ("percent", "h", "n", "y"))
        a, b = vectors(src)
        rng = Random(f"axiom-ibm-1/{src}/mix")
        zero = np.array([rng.randint(1, 100) <= pct for _ in range(n)])
        bits = np.where(zero, a[n:], b[n:])
        check(y == np.sum(bits == 0), "readouts")
        ref = src if row["calibration"] == "local" else row["history"]
        control = vectors(ref)
        t = len(control[0]) // 2
        ks = [np.count_nonzero(v[:t] == 0) for v in control]
        actual = [np.mean(bits[c] == 0) - k / t for c, k in zip((zero, ~zero), ks, strict=True)]
        check(abs(float(F(row["x"])) - np.mean(zero)) < 1e-13, "realized prevalence")
        check(abs(float(F(row["gap"])) - max(map(abs, actual))) < 1e-13, "true gap")
        fband = []
        pband = []
        for j in (0, 1):
            ids = np.flatnonzero(bits == j).tolist()
            Random(f"verification-1/{src}/{pct}/{j}").shuffle(ids)
            m = min(h, len(ids))
            k = int(zero[ids[:m]].sum())
            check((m, k) == (int(row[f"m{j}"]), int(row[f"k{j}"])), "selection")
            fband.append(finite(len(ids), m, k))
            pband.append(cp(m, k))
        results = {
            "finite": corners([y / n] * 2, *fband, [[k / t] * 2 for k in ks]),
            "process": corners(cp(n, y), *pband, [cp(t, k) for k in ks]),
        }
        for target, (x, _, _, g) in results.items():
            for field, band in (("prevalence", x), ("max_gap", g)):
                for side, value in zip(("lo", "hi"), band, strict=True):
                    check(abs(float(F(row[f"{target}_{field}_{side}"])) - value) < 1e-9, "endpoint")
            lo, hi = [F(row[f"{target}_max_gap_{side}"]) for side in ("lo", "hi")]
            status = "within" if hi <= F(1, 20) else "exceeded" if lo > F(1, 20) else "unresolved"
            decision = "above" if x[0] > 0.5 else "at_or_below" if x[1] <= 0.5 else "inconclusive"
            check(
                row[target + "_status"] == status and row[target + "_decision"] == decision,
                "classification",
            )
    print("Checked 480 archived comparisons and 3840 endpoints", flush=True)


@cache
def law(n, p):
    # Work downwards from P(n), complementing the accumulated mass.
    a, b = p.numerator, p.denominator - p.numerator
    total = p.denominator**n
    data = [total]
    weight = a**n
    for j in range(n, 0, -1):
        data.append(data[-1] - weight)
        weight = weight * j * b // ((n - j + 1) * a)
    check(data[-1] == weight, "cdf")
    return data[::-1]


def count(rng, n, p):
    table = law(n, p)
    return bisect_left(table, rng.randint(1, table[-1]))


def observations(arm, seed, h):
    name = "hidden" if arm in ("unknown", "falsified") else arm
    x, u, v = map(
        F,
        {
            "twin": ("131/230", ".96", ".04"),
            "hidden": (".45", ".96", ".24"),
            "rare": (".02", ".76", ".04"),
            "boundary": (".5", ".96", ".09"),
            "reversed": (".55", ".04", ".96"),
        }[name],
    )
    key = "twin" if name == "hidden" else name
    draws = Random(f"verification/{key}/{seed}")
    refs = Random(f"verification/{name}/{seed}/{h}")
    q = x * u + (1 - x) * v
    rows = []
    for _ in range(2048):
        y = count(draws, 4096, q)
        controls = [count(draws, 2048, p) for p in (F(".96"), F(".04"))]
        m0, m1 = min(y, h), min(4096 - y, h)
        k0 = count(refs, m0, x * u / q)
        k1 = count(refs, m1, x * (1 - u) / (1 - q))
        rows.append(
            [
                y,
                *controls,
                m0,
                m0 if arm == "falsified" else k0,
                m0 - k0 if arm == "unknown" else 0,
                m1,
                k1,
                0,
            ]
        )
    stream = "".join(",".join(map(str, z)) + "\n" for z in rows)
    return (
        np.array(rows).T,
        hashlib.sha256(stream.encode()).hexdigest(),
        tuple(map(float, (x, u, v))),
    )


def outside(pair, p):
    return (pair[0] > p + 1e-13) | (pair[1] < p - 1e-13)


def models():
    data = json.loads((DIR / "models.json").read_bytes())
    check(len(data["cells"]) == 42, "profiles")
    for row in data["cells"]:
        observations_, digest, (x, u, v) = observations(row["arm"], row["seed"], row["h"])
        check(digest == row["streams"], "draws")
        y, a, b, m, k, missing, t, i, _ = observations_
        controls = cp(2048, a), cp(2048, b)
        iv, columns, diffs, gap = corners(cp(4096, y), cp(m, k, missing), cp(t, i), controls)
        above, below = iv[0] > 0.5, iv[1] <= 0.5
        supported = (iv[0] > 0) & (iv[1] < 1)
        missed = outside(iv, x) | outside(controls[0], 0.96) | outside(controls[1], 0.04)
        for j, (response, c) in enumerate(((u, 0.96), (v, 0.04))):
            missed |= supported & (outside(columns[j], response) | outside(diffs[j], response - c))
        missed |= supported & outside(gap, max(abs(u - 0.96), abs(v - 0.04)))
        lo, hi = cp(4096, y, den=120)
        (al, ah), (bl, bh) = [cp(2048, j, den=120) for j in (a, b)]
        ok = (hi >= bl) & (lo <= ah)
        up = ok & (lo > (ah + bh) / 2 + 1e-13)
        down = ok & (hi <= (al + bl) / 2 + 1e-13)
        counts = dict(
            issued=above | below,
            wrong=below if x > 0.5 else above,
            within=supported & (gap[1] <= 0.05 + 1e-13),
            exceeded=supported & (gap[0] > 0.05 + 1e-13),
            joint_failure=missed,
            unsupported=~supported,
            ordinary_issued=up | down,
            ordinary_wrong=down if x > 0.5 else up,
            labels=m + t,
            unavailable=missing,
        )
        for key, vals in counts.items():
            check(int(vals.sum()) == row["stats"][key], (row["arm"], row["h"], key))
        for key, pair in row["limits"].items():
            limits = cp(2048, row["stats"][key], den=42000)
            check(np.max(abs(np.array(limits) * G - pair)) < 0.01, "MC grid")
    print("Checked 86016 model evaluations, 210 simultaneous intervals", flush=True)


if __name__ == "__main__":
    archive()
    models()
