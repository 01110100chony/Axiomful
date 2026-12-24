"""Replay observations and classifications without importing AXIOM or study helpers."""

from bisect import bisect_left
from fractions import Fraction as F
from functools import cache
import csv
import hashlib
import json
from pathlib import Path
from random import Random

import numpy as np
from scipy.special import betaincinv

ROOT = Path(__file__).resolve().parents[2] / "results"
OUT = ROOT / "guard"
D = 10**10
STATES = ("within", "exceeded", "unresolved", "conflict")
# Probabilities of a zero response, command x and two current controls.
MODEL = {
    "stable": ("0.75", 96, 4),
    "tie": ("0.5", 96, 4),
    "tolerance": ("0.5", 96, 9),
    "small": ("0.5", 96, 12),
    "up": ("0.45", 96, 24),
    "down": ("0.55", 76, 4),
    "reversed": ("0.75", 4, 96),
    "singular": ("0.75", 50, 50),
    "twin": ("131/230", 96, 4),
    "clean": ("0.5", 999, 1),
    "hidden": ("0.45", 96, 4),
    "protected": ("0.45", 96, 4),
}


def check(test, message):
    if not test:
        raise ValueError(message)


@cache
def cdf(n, p):
    left = p.denominator - p.numerator
    w = left**n
    weights = [w]
    for k in range(1, n + 1):
        w = w * p.numerator * (n - k + 1) // (left * k)
        weights.append(weights[-1] + w)
    check(weights[-1] == p.denominator**n, "mass")
    return weights


@cache
def grid(n, den):
    i = np.arange(1, n + 1)
    lo = np.concatenate(([0], (D * betaincinv(i, n - i + 1, 1 / den)).astype(np.int64)))
    return np.stack((lo, D - lo[::-1]))


def bands(k, n, den=280):
    return grid(n, den)[:, k]


def change(old, fresh):
    lower = np.maximum(
        0, np.maximum(*(p[0] - q[1] for p, q in ((old[0], fresh[0]), (fresh[0], old[0]))))
    )
    upper = np.maximum(old[0][1] - fresh[0][0], fresh[0][1] - old[0][0])
    for a, b in ((old[1], fresh[1]), (fresh[1], old[1])):
        lower = np.maximum(lower, a[0] - b[1])
        upper = np.maximum(upper, a[1] - b[0])
    bad = (fresh[0][0] > fresh[0][1]) | (fresh[1][0] > fresh[1][1])
    code = np.select([bad, upper <= D // 20, lower > D // 20], [3, 0, 1], default=2)
    return lower, upper, code


def classify(q, controls, x, gap=0):
    (a, b), (c, d) = controls
    invalid = (a > b) | (c > d)
    a, c = np.maximum(a - gap, 0), np.maximum(c - gap, 0)
    b, d = np.minimum(b + gap, D), np.minimum(d + gap, D)
    # Compare with the image of [0,1/2] and of (1/2,1] directly.
    compatible = (q[0] <= np.maximum(b, d)) & (q[1] >= np.minimum(a, c))
    above = ((a < c) & (2 * q[1] < a + c)) | ((b > d) & (2 * q[0] > b + d))
    below = ((a > c) & (2 * q[1] <= a + c)) | ((b < d) & (2 * q[0] >= b + d))
    result = np.select([invalid, ~compatible, above, below], [-3, -2, 1, -1], default=0)
    i, t = x.numerator, x.denominator
    contains = (i * a + (t - i) * c <= t * q[1]) & (i * b + (t - i) * d >= t * q[0]) & ~invalid
    return result, contains


def model(row):
    name = row["name"]
    x0, a, b = MODEL[name]
    x = F(x0)
    scale = 1000 if name == "clean" else 100
    ua, ub = F(a, scale), F(b, scale)
    old = (ua, ub) if name == "clean" else (F(24, 25), F(1, 25))
    twin = name in ("protected", "hidden")
    q = x * ua + (1 - x) * (F(6, 25) if twin else ub)
    shift = max(abs(ua - old[0]), abs(ub - old[1])) * D
    gap = D // 5 if name == "protected" else 0
    rng = Random("axiom-guard/{}/{}".format(row["seed"], "twin" if twin else name))
    streams = [
        cdf(n, p)
        for n, p in zip(
            (1024, 1024, 1024, 128, 128, 896, 896), (q, *old, ua, ub, ua, ub), strict=True
        )
    ]
    draws = [[bisect_left(col, rng.randint(1, col[-1])) for col in streams] for _ in range(4096)]
    encoded = "".join(",".join(map(str, d)) + "\n" for d in draws).encode()
    check(hashlib.sha256(encoded).hexdigest() == row["input_hash"], name)
    y, i, j, k, l2, r, s = np.asarray(draws, dtype=np.int64).T
    z = bands(y, 1024)
    before = bands(i, 1024), bands(j, 1024)
    pilot = bands(k, 128), bands(l2, 128)
    full = bands(k + r, 1024), bands(l2 + s, 1024)
    base, cover = classify(z, pilot, x, gap)
    extra = base == 0
    current = [
        np.where(extra, np.stack((np.maximum(u[0], v[0]), np.minimum(u[1], v[1]))), u)
        for u, v in zip(pilot, full, strict=True)
    ]
    final, covered = classify(z, current, x, gap)
    old_rule, _ = classify(bands(y, 1024, 120), (bands(i, 1024, 120), bands(j, 1024, 120)), x)
    fresh, _ = classify(bands(y, 1024, 120), (bands(k + r, 1024, 120), bands(l2 + s, 1024, 120)), x)
    joint = ~cover | ~covered
    stats = row["stats"]
    for stage, region in (("pilot", pilot), ("final", current)):
        low, high, status = change(before, region)
        if stage == "pilot":
            alarm_only = np.where((status == 1) | (base < -1), 0, old_rule)
        joint |= (status == 3) | (low > int(shift)) | (high < int(shift))
        for idx, kind in enumerate(STATES):
            check(np.count_nonzero(status == idx) == stats[stage + "_" + kind], (name, stage, kind))
    check(np.count_nonzero(extra) == stats["topup"], name)
    check(np.count_nonzero(joint) == stats["joint_failure"], name)
    for key, action in (
        ("old", old_rule),
        ("guard", final),
        ("no_alarm", alarm_only),
        ("full", fresh),
    ):
        check(
            np.count_nonzero(action == (-1 if x > F(1, 2) else 1)) == stats[key + "_wrong"],
            (name, key),
        )
        check(np.count_nonzero(abs(action) == 1) == stats[key + "_issued"], (name, key))
    for key, limits in row["simultaneous_ticks"].items():
        check(grid(4096, 33600)[:, stats[key]].tolist() == limits, (name, key))


def archive():
    with (ROOT / "ibm" / "shots.csv").open() as f:
        shots = {r["path"]: r for r in csv.DictReader(f)}
    with (OUT / "archive.csv").open() as f:
        data = list(csv.DictReader(f))
    check(len(data) == 320, "archive size")
    for row in data:
        n, m, h, pct = (int(row[k]) for k in ("n", "m", "pilot", "x_percent"))
        j = row["snapshot"]

        def vector(snapshot, key):
            return "".join(format(byte, "08b") for byte in bytes.fromhex(shots[snapshot][key]))

        rng = Random("axiom-ibm-1/" + j + "/mix")
        a, b = (vector(j, k) for k in ("zero", "one"))
        y = sum((a if rng.randint(1, 100) <= pct else b)[i] == "0" for i in range(n, 2 * n))
        counts = [
            y,
            *(vector(row["history"], k)[:m].count("0") for k in ("zero", "one")),
            a[:h].count("0"),
            b[:h].count("0"),
            a[h:n].count("0"),
            b[h:n].count("0"),
        ]
        check(counts == [int(row[k]) for k in "yabcdef"], j)
        _, i, k, u, w, r, s = counts
        old = (bands(i, m), bands(k, m))
        initial = (bands(u, h), bands(w, h))
        full = (bands(u + r, n), bands(w + s, n))
        q = bands(y, n)
        x = F(pct, 100)
        gap = int(F(row["gap"]) * D)
        decision, _ = classify(q, initial, x, gap)
        low, high, status = change(old, initial)
        check(
            (low, high, STATES[int(status)])
            == (int(row["lower_tick"]), int(row["upper_tick"]), row["pilot_status"]),
            j,
        )
        extra = decision == 0 and n > h
        if extra:
            joined = [
                (max(c[0], d[0]), min(c[1], d[1])) for c, d in zip(initial, full, strict=True)
            ]
            decision, _ = classify(q, joined, x, gap)
            status = change(old, joined)[2]
        check(
            STATES[int(status)] == row["final_status"]
            and int(row["cost"]) == 2 * (n if extra else h),
            j,
        )
        label = {
            -3: "control_conflict",
            -2: "source_conflict",
            -1: "at_or_below",
            0: "inconclusive",
            1: "above",
        }
        check(label[int(decision)] == row["guard"], j)


if __name__ == "__main__":
    archive()
    rows = json.loads((OUT / "models.json").read_bytes())["profiles"]
    check(len(rows) == 24, "missing profile")
    for row in rows:
        model(row)
    print("320 archived cases and 24 sets of 4096 model evaluations agree")
