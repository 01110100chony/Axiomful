"""Independent replay of raw words, probabilities, incidence, exact cuts and paired rates."""

import argparse
import csv
from fractions import Fraction as F
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import numpy as np

from axiom_portable import challenge as v
from .design import P, FROZEN, digest, require
from .run import save

G = 10**10
B = 2**53
N = 8192


@lru_cache(None)
def cutpoints(n, p):
    """Accumulate from n downward, rounding complementary probabilities up."""
    if not p:
        return np.full(n, B, dtype=np.uint64)
    a = p.numerator
    b = p.denominator - a
    base = p.denominator**n
    mass = a**n
    tail = 0
    values = []
    for k in range(n, 0, -1):
        tail += mass
        values.append(B - (B * tail + base - 1) // base)
        mass, res = divmod(mass * k * b, a * (n + 1 - k))
        require(res == 0, "mass recurrence")
    require(tail + mass == base, "law")
    return np.array(values[::-1], dtype=np.uint64)


def raw(pid, x):
    p = P["profiles"][pid]

    def probs(name):
        return [F(a, 100) for a in p[name]]

    a, b = probs("visible")
    u, w = probs("source")
    r, s = probs("operating")
    i, j = probs("probe")
    c, d, t = probs("copy")
    q = w + F(x, 100) * (u - w)
    source = [q, a, b, u + r * (a - u), w + s * (b - w)]
    tags = [(1 - i) / 2 + i * c, (1 - j) / 2 + j * d, t]
    bitgen = np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x]))
    words = (bitgen.random_raw(N * 29).reshape(N, 29) >> 11).T
    pairs = []
    for m in (320, 96, 66, 30):
        pairs.extend(zip([6 * m, m, m, m, m], source, strict=True))
    for n in (100, 220, 320):
        pairs.extend((n, h) for h in tags)
    return np.array(
        [
            np.searchsorted(cutpoints(n, h), row, side="right")
            for row, (n, h) in zip(words, pairs, strict=True)
        ],
        dtype="<u2",
    ).T


def cut(hidden, visible, k):
    a, b = hidden
    c, d = visible
    if k == 1000:
        return (a if a > d else 0, b if b < c else G)
    z = 1000 - k
    return max(0, z * a - k * max(0, d - a)), min(z * G, z * b + k * max(0, b - c))


def clip(box, k, x):
    (a, b), av, bv, ch, dh = box
    u, U = cut(ch, av, k)
    w, W = cut(dh, bv, k)
    m = 1000 - k or 1
    low, ld, high, hd = 0, 1, 1, 1
    for slope, bound in [(u - w, m * b - w), (W - U, W - a * m)]:
        if slope == 0 and bound < 0:
            return (0, 1, 1, k)
        if slope > 0 and high * slope > bound * hd:
            high, hd = bound, slope
        if slope < 0 and low * slope > bound * ld:
            low, ld = -bound, -slope
    if low * hd > high * ld:
        return (0, 1, 1, k)
    missed = 100 * low > x * ld or x * hd > 100 * high
    answer = 1 if 2 * low > ld else (-1 if 2 * high <= hd else 0)
    return (answer, int(missed), 0, k)


def recalc(arm, path, x, r, tab):
    n = 320 if arm == "plugin" else (int(arm) if arm.isdigit() else 0)
    idx = [640, 320, 100, 0].index(n) + 1
    m = [320, 416, 482, 512][idx - 1]
    counts = [sum(path[i : idx * 5 : 5]) for i in range(5)]
    box = [
        tab[f"{size}_{tick}_{1000 if n else 800}"][cnt]
        for size, tick, cnt in zip((m * 6, m, m, m, m), (12, 1, 1, 3, 3), counts, strict=True)
    ]
    if n:
        c, d, p = [sum(path[20 + i : 20 + 3 * (4 - idx) : 3]) for i in range(3)]
        if arm == "plugin":
            k = (
                1000
                if 2 * p <= n
                else max(0, min(1000, -(-(2 * max(c, d) - n) * 1000 // (2 * p - n))))
            )
        else:
            k = v.cap_milli(
                tab[f"{n}_4_1000"][c][1], tab[f"{n}_4_1000"][d][1], tab[f"{n}_2_1000"][p][0]
            )
    else:
        k = {"full": 1000, "fixed": 250, "oracle": r}[arm]
    return clip(box, k, x), box


def check_cell(pid, x, probe, tab, risks, full):
    profile = P["profiles"][pid]
    key = profile["id"]
    r = 10 * max(profile["operating"])
    paths = probe["counts"]
    if full:
        words = raw(pid, x)
        require(hashlib.sha256(words.tobytes()).hexdigest() == probe["sha256"], "raw stream")
        require(words[[0, -1]].tolist() == paths, "probes")
        paths = words.tolist()
    expected = {"full", "oracle", "fixed", "plugin", "100", "320", "640"}
    require(set(probe["outcomes"]) == expected, "arms")
    all_results = {}
    for arm, h in probe["outcomes"].items():
        arr = []
        for i, path in enumerate(paths):
            row, box = recalc(arm, path, x, r, tab)
            arr.append(row)
            if i in (0, len(paths) - 1):
                iv = v.rec.project(box, F(row[3], 1000))
                verdict = {"above": 1, "at_or_below": -1, "inconclusive": 0}[v.rec.decide(iv)]
                require(
                    row[:3] == (verdict, iv is None or not iv[0] <= F(x, 100) <= iv[1], iv is None),
                    "rational probe",
                )
        mat = np.array(arr, dtype="<i2")
        if full:
            require(hashlib.sha256(mat.tobytes()).hexdigest() == h, "outcomes " + arm)
        all_results[arm] = mat.T
    if not full:
        return
    truth = 1 if x > 50 else -1
    for arm in expected | {"withhold"}:
        row = risks[key, x, arm]
        dec = np.zeros(N, dtype=int) if arm == "withhold" else all_results[arm][0]
        good = dec == truth
        bad = dec == -truth

        def match(k, a):
            require(int(row[k]) == a, f"{key}/{x}/{arm}/{k}")

        for field, t in [("correct", good), ("wrong", bad), ("open", dec == 0)]:
            match(field, np.count_nonzero(t))
        if arm != "withhold":
            _, miss, empty, cap = all_results[arm]
            match("under", (cap < r).sum())
            match("cap_sum", cap.sum(dtype=np.int64))
            match("miss", miss.sum())
            match("empty", empty.sum())
            match("joint", np.count_nonzero((cap < r) | bad | (miss > 0)))
            for i, name in enumerate(["q25", "median", "q75"], 1):
                match(name, np.sort(cap)[i * N // 4 - 1])
        for ref, prefix in [("full", ""), ("oracle", "oracle_"), ("fixed", "fixed_")]:
            if row[prefix + "gain"] != "":
                other = all_results[ref][0] == truth
                match(prefix + "gain", np.count_nonzero(good & ~other))
                match(prefix + "loss", np.count_nonzero(~good & other))


def verify(folder, full=False):
    require(digest() == FROZEN, "unfrozen protocol")
    probes = json.loads((folder / "replay.json").read_bytes())
    tab = json.loads((folder / "bands.json").read_bytes())
    with (folder / "risks.csv").open() as f:
        records = list(csv.DictReader(f))
    risks = {(r["profile"], int(r["x"]), r["arm"]): r for r in records}
    require(len(records) == len(risks) == 400 and len(probes) == 50, "missing cells")
    for pid, p in enumerate(P["profiles"]):
        for x in (40, 50, 52, 55, 60):
            check_cell(pid, x, probes[f"{p['id']}/{x}"], tab, risks, full)
    seen = set()
    events = 0
    for r in records:
        arm = r["arm"]
        expected = (
            arm != "plugin"
            and (arm != "fixed" or int(r["truth_milli"]) <= 250)
            and not (arm.isdigit() and r["profile"] in ("aware", "biased"))
        )
        require(str(int(expected)) == r["supported"], "transfer classification")
        for field in (
            "correct wrong open gain loss oracle_gain oracle_loss fixed_gain fixed_loss "
            "miss empty under joint"
        ).split():
            if r[field]:
                k = int(r[field])
                low = int(r[field + "_low"])
                high = int(r[field + "_high"])
                events += 1
                if (k, low, high) not in seen:
                    v.core.check_box(
                        k, N, low + 1 if low else 0, high - 1 if high < G else G, F(1, 780000)
                    )
                    seen.add((k, low, high))
        for prefix in ("", "oracle_", "fixed_"):
            if r[prefix + "gain"]:
                for a, b in (("low", "high"), ("high", "low")):
                    require(
                        int(r[prefix + "net_" + a])
                        == int(r[prefix + "gain_" + a]) - int(r[prefix + "loss_" + b]),
                        "paired limits",
                    )
    require(events == 3900, "MC events")
    total = 0
    for key, table in tab.items():
        n, k, d = map(int, key.split("_"))
        require(len(table) == n + 1, "table length")
        if full:
            for j, (lower, h) in enumerate(table):
                v.core.check_box(j, n, lower, h, F(k, d))
        total += len(table)
    return (
        dict(
            protocol=FROZEN,
            streams=50,
            word_count=50 * N * 29,
            paths=50 * N,
            intervals=50 * N * 7,
            paired_rows=400,
            mc_bounds=events,
            grid_bands=total,
            portable_projections=700,
        )
        if full
        else None
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record and not args.full:
        parser.error("--record requires --full")
    report = verify(args.folder, args.full)
    if report:
        save(args.folder, "crosscheck.json", json.dumps(report, indent=2) + "\n", args.record)
    print(report or "700 projections and 3900 Monte Carlo intervals checked")
