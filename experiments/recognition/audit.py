"""Independent per-path replay, finite probability laws, interval membership and MC checks."""

import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from math import prod
from pathlib import Path

import numpy as np
from scipy.stats import beta

from axiom_portable import recognition as portable
from axiom_portable.verify import GRID, check_box
from .design import BINS, CAPS, N, P, R, TICKS, UNIT, cdf, digest, rates, require
from .run import COMMON, EXTRA, RATE, summary


def inputs(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = [
            {k: (v if k in ("profile", "arm") else int(v) if v else None) for k, v in r.items()}
            for r in csv.DictReader(f)
        ]
    return (
        rows,
        json.loads((folder / "replay.json").read_bytes()),
        json.loads((folder / "bands.json").read_bytes()),
    )


def law(profile, x):
    a, b, u, v, r, s = [
        F(t, 100) for k in ("visible", "source_path", "recognition") for t in profile[k]
    ]
    source = F(x, 100)
    p = [source * u + (1 - source) * v, a, b, u + r * (a - u), v + s * (b - v)]
    require(p == [F(w, UNIT) for w in rates(profile, x)], "physical model")
    poly = [F(1)]
    for _ in range(6):
        poly = [
            lft * (1 - p[0]) + rgt * p[0] for lft, rgt in zip(poly + [0], [0] + poly, strict=True)
        ]
    edges = [int(BINS * sum(poly[:k])) for k in range(1, 7)]
    require(edges == cdf(int(UNIT * p[0])).tolist(), "six unknowns")
    return edges, [int(BINS * t) for t in p[1:]]


def exact_probe(record, i, x, table):
    path = record["paths"][i]
    require(len(path) == N, "incomplete path")
    codes = [16 * q + 8 * a + 4 * b + 2 * c + d for q, a, b, c, d in path]
    counts = portable.totals(codes)
    require(counts == record["counts"][i], "counts")
    hit, alert = portable.blind.scan(codes)
    base = 0 if alert or not hit else (1 if hit > 0 else -1)
    require(bool(alert) == record["alert"][i] and base == record["baseline"][i], "prior rule")
    boxes = [table[str(k)][n] for k, n in zip(TICKS, counts, strict=True)]
    previous = None
    for cap in CAPS:
        q = record["caps"][str(cap)]
        value = portable.project(boxes, F(cap, 100))
        if previous is not None:
            require(
                value is not None and value[0] <= previous[0] <= previous[1] <= value[1], "nesting"
            )
        previous = value
        code = {"above": 1, "at_or_below": -1, "inconclusive": 0}[portable.decide(value)]
        require(code == q["decision"][i] and (value is None) == q["empty"][i], "direction")
        require(
            (value is None or not value[0] <= F(x, 100) <= value[1]) == q["miss"][i], "coverage"
        )


@lru_cache(maxsize=8192)
def check_band(k, n, a, b, rate, offset):
    check_box(k, n, a + offset if a else 0, b - offset if b < GRID else GRID, rate)
    for t, v in ((k, a), (n - k, GRID - b)):
        bound = 0 if t == 0 else beta.ppf(float(rate), t, n - t + 1)
        require(-2e-13 <= bound - v / GRID <= (offset + 1.1) / GRID, "quantile proposal")


def audit(folder):
    rows, records, table = inputs(folder)
    cells = [(p, x) for p in P["profiles"] for x in P["x_percent"]]
    require(len(records) == len(cells) == 48 and len(rows) == 384, "study dimensions")
    require(2 * sum(TICKS) == 40 and N * 10 * 10**9 < BINS, "risk and rounding")
    band_checks = 0
    for t, n in ((12, 3072), (1, 512), (3, 512)):
        require(len(table[str(t)]) == n + 1, "grid size")
        for k, (a, b) in enumerate(table[str(t)]):
            check_band(k, n, a, b, F(t, 800), 0)
            band_checks += 1
    metrics = 0
    for index, (p, x) in enumerate(cells):
        law(p, x)
        record = records[f"{p['id']}/{x}"]
        for i in range(2):
            exact_probe(record, i, x, table)
        group = rows[8 * index : 8 * index + 8]
        arms = [("withhold", None), ("v026", None), *(("bounded", k) for k in CAPS)]
        require(group[0]["open"] == R and group[1]["gain"] == group[1]["loss"] == 0, "comparators")
        for (arm, k), r in zip(arms, group, strict=True):
            require((r["profile"], r["x"], r["arm"], r["cap"]) == (p["id"], x, arm, k), "arm order")
            require(r["correct"] + r["wrong"] + r["open"] == R, "outcomes")
            require(r["gain"] - r["loss"] == r["correct"] - group[1]["correct"], "pairing")
            if k is not None:
                require(r["supported"] == int(k >= max(p["recognition"])), "support")
                require(r["miss"] >= max(r["wrong"], r["empty"]), "set membership")
            for m in COMMON + (EXTRA if k is not None else ()):
                check_band(r[m], R, r[m + "_low"], r[m + "_high"], RATE, 10)
                metrics += 1
            for side, other in (("low", "high"), ("high", "low")):
                require(r["net_" + side] == r["gain_" + side] - r["loss_" + other], "paired band")
    require(2 * metrics * RATE == F(1, 100), "family")
    require(summary(rows) == json.loads((folder / "summary.json").read_bytes()), "summary")
    return dict(
        protocol=digest(),
        laws=len(cells),
        probes=2 * len(cells),
        projections=2 * len(cells) * len(CAPS),
        count_intervals=band_checks,
        mc_intervals=metrics,
        baseline_fallbacks=sum(r["fallbacks"] for r in records.values()),
    )


@lru_cache(maxsize=32768)
def envelope(hl, hu, vl, vu, k):
    # Intersect an affine path from a potential unknown rate to the visible band.
    # Work in integer units of 1/(GRID * max(1,100-k)).
    if k == 100:
        return (0 if vu >= hl else hl, GRID if vl <= hu else hu)
    scale = 100 - k
    return (
        max(0, scale * hl - k * max(vu - hl, 0)),
        min(GRID * scale, scale * hu + k * max(hu - vl, 0)),
    )


def clip(boxes, k, x):
    """Compute the two endpoints by integer cross products, separate from the classification."""
    q, a, b, c, d = boxes
    m = max(1, 100 - k)
    l0, h0 = envelope(*c, *a, k)
    l1, h1 = envelope(*d, *b, k)
    lnum, lden, unum, uden = 0, 1, 1, 1
    for left, right in ((m * q[1] - l1, m * q[1] - l0), (h1 - m * q[0], h0 - m * q[0])):
        if left < 0 and right < 0:
            return None
        if left < 0 and -left * lden > lnum * (right - left):
            lnum, lden = -left, right - left
        if right < 0 and left * uden < unum * (left - right):
            unum, uden = left, left - right
    if lnum * uden > unum * lden:
        return None
    dec = 1 if 2 * lnum > lden else -1 if 2 * unum <= uden else 0
    miss = not (100 * lnum <= x * lden and x * uden <= 100 * unum)
    return (lnum, lden, unum, uden, dec, miss)


def regenerate(pid, x):
    edges, cuts = law(P["profiles"][pid], x)
    raw = np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x]))
    stream = hashlib.sha256()
    counts = []
    decisions = []
    guards = 0
    for start in range(0, R, 256):
        u = (raw.random_raw((256, N, 5)) >> np.uint64(11)).astype(np.int64)
        path = np.empty((256, N, 5), dtype=np.int8)
        path[:, :, 0] = np.digitize(u[:, :, 0], edges)
        for j, v in enumerate(cuts, 1):
            path[:, :, j] = u[:, :, j] < v
        stream.update(path.tobytes())
        counts.extend(path.sum(axis=1).tolist())
        q, a, b, c, d = path.transpose(2, 0, 1)

        def signs(diff, den, limit):
            nonlocal guards
            result = np.zeros(diff.shape, dtype=np.int8)
            for sign in (-1, 1):
                product = np.cumprod(1.0 + diff * sign / den, axis=1)
                hits = product >= limit
                for i, j in zip(*np.nonzero(abs(product - limit) < 1e-10), strict=True):
                    guards += 1
                    hits[i, j] = prod(
                        den + sign * int(y) for y in diff[i, : j + 1]
                    ) >= limit * den ** int(j + 1)
                result[hits] = sign
            return result[np.arange(len(diff)), np.argmax(result != 0, axis=1)]

        alarm = (signs(c - a, 2, 80) != 0) | (signs(d - b, 2, 80) != 0)
        vote = signs(q - 3 * (c + d), 16, 20)
        decisions.extend(np.where(alarm, 0, vote).tolist())
    return counts, decisions, stream.hexdigest(), guards


def full(folder):
    rows, records, table = inputs(folder)
    index = {(r["profile"], r["x"], r["arm"], r["cap"]): r for r in rows}
    guards = 0
    for pid, profile in enumerate(P["profiles"]):
        name = profile["id"]
        for x in P["x_percent"]:
            truth = 1 if x > 50 else -1
            counts, base, sha, g = regenerate(pid, x)
            guards += g
            require(sha == records[f"{name}/{x}"]["sha256"], "stream digest")
            baseline = index[name, x, "v026", None]
            require(
                base.count(truth) == baseline["correct"]
                and base.count(-truth) == baseline["wrong"],
                "baseline",
            )
            checks = {k: [0] * 6 for k in CAPS}
            for values, b0 in zip(counts, base, strict=True):
                boxes = [table[str(t)][j] for t, j in zip(TICKS, values, strict=True)]
                previous = None
                for k in CAPS:
                    ans = clip(boxes, k, x)
                    if previous is not None:
                        low, m, u, v = previous[:4]
                        require(
                            ans is not None
                            and ans[0] * m <= low * ans[1]
                            and ans[2] * v >= u * ans[3],
                            "nested set",
                        )
                    previous = ans
                    choice, miss = ans[4:] if ans is not None else (0, True)
                    e = checks[k]
                    e[0] += choice == truth
                    e[1] += choice == -truth
                    e[2] += miss
                    e[3] += ans is None
                    e[4] += choice == truth and b0 != truth
                    e[5] += choice != truth and b0 == truth
            for k, values in checks.items():
                row = index[name, x, "bounded", k]
                require(
                    [row[t] for t in ("correct", "wrong", "miss", "empty", "gain", "loss")]
                    == values,
                    "endpoint audit",
                )
            print(name, x, flush=True)
    return dict(
        streams=len(records),
        pairs=R * len(records),
        intervals=R * len(records) * len(CAPS),
        nested_pairs=R * len(records) * (len(CAPS) - 1),
        baseline_guard_replays=guards,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    files = {"audit.json": audit(args.folder)}
    if args.full:
        files["crosscheck.json"] = full(args.folder)
    for name, data in files.items():
        path = args.folder / name
        if args.record:
            with path.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(data, indent=2) + "\n")
        else:
            require(json.loads(path.read_bytes()) == data, "different " + name)
        print(name, data)
