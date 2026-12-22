"""Independent sampling, cofactor, interval, training and performance checks."""

from collections import Counter
from fractions import Fraction as F
import gzip
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
from axiom_portable.verify import GRID, require
from experiments.transition.check import beta_bounds, determinant
from experiments.mixture.check import check_assignment
from .audit import read, save
from .design import OLD, CFG, ARMS, PAIRS, labels, inputs, models
from .fit import training


def replay(rng, r):
    idx = [int(rng.integers(m)) for m in (2, 901, 4, 2, 6)]
    order = rng.permutation(4).tolist()
    require(idx == r["indices"] and order == r["order"], "wrong design draw")
    i, h, j, sign, u = idx
    n = (8192, 8960)[i]
    name, m = CFG["matrices"][j]
    a = np.array(m)[order]
    require(np.all(a.sum(0) == 100) and np.all(a >= 0), "invalid matrix")
    t = 250 + (2 * sign - 1) * (35 + 15 * u)
    x = np.array([(900 - h) * (1000 - t), h * (1000 - t), 100 * (1000 - t), 1000 * t])
    nums = a @ x
    q = nums / 10**8

    def cal(k):
        return np.array([rng.multinomial(k // 4, col / 100) for col in a.T]).T.tolist()

    counts = dict(y=rng.multinomial(n, q).tolist(), cal=cal(20480 - n))
    inc = dict(measure=dict(y=rng.multinomial(16384, q).tolist()), calibrate=dict(cal=cal(16384)))
    require(counts == r["counts"] and inc == r["increments"], "wrong observed streams")
    first = r["plan"]["initial"]
    row = first["region"]["rows"][0]
    leak = F(int(a[row, :3] @ x[:3]), 10**8)
    shift = leak - F(int(sum(a[row, :3])) * (1000 - t), 300000)
    inside = True
    for key, v in (("R", a * 10**8), ("q", nums * 100)):
        lo, hi = first[key]
        inside = inside and bool(np.all(v >= lo) and np.all(v <= hi))
    return name, F(t, 1000), leak, shift, inside


def support(w, box):
    """Bounds by summing sharp nested upper-set probabilities."""
    left, h = box
    levels = sorted(set(w))
    lo = hi = levels[0] * GRID
    for a, b in zip(levels, levels[1:]):
        top = [i for i, z in enumerate(w) if z >= b]
        rest = [i for i, z in enumerate(w) if z < b]
        lo += (b - a) * max(sum(left[i] for i in top), GRID - sum(h[i] for i in rest))
        hi += (b - a) * min(sum(h[i] for i in top), GRID - sum(left[i] for i in rest))
    return lo, hi


def bounds(p, ws):
    f = p["initial"]
    lo, hi = [0] * 4, [GRID] * 4
    cols = list(zip(*[list(zip(*m)) for m in f["R"]]))
    if ws:
        for j, w in enumerate(ws):
            left, u = support(w, f["q"])
            a, b = zip(*(support(w, c) for c in cols))
            ll = min(v for k, v in enumerate(a) if k != j)
            uu = max(v for k, v in enumerate(b) if k != j)
            if b[j] > uu:
                lo[j] = max(0, (left - uu) * GRID // (b[j] - uu))
            if a[j] > ll:
                hi[j] = min(GRID, ((u - ll) * GRID + a[j] - ll - 1) // (a[j] - ll))
    a, b = [F(v) * GRID for v in p["request"]["numerical"]["outer"]]
    lo[3] = max(lo[3], a.__floor__())
    hi[3] = min(hi[3], b.__ceil__())
    i = f["region"]["rows"][0]
    a, b = [m[i] for m in f["R"]]
    # Use all corners over row calibration uncertainty and both target endpoints.
    box = (lo, hi)
    leak_lo = support(a[:3] + [0], box)[0]
    leak_hi = support(b[:3] + [0], box)[1]
    shifts = []
    for r in product(*zip(a[:3], b[:3])):
        costs = [2 * r[k] - r[k - 1] - r[k - 2] for k in range(3)]
        shifts.extend(support(costs + [0], box))
    residuals = []
    for q, t, row in product([v[i] for v in f["q"]], [lo[3], hi[3]], [a, b]):
        residuals.append(
            (q * GRID - row[3] * t, 3 * (q * GRID - row[3] * t) - (GRID - t) * sum(row[:3]))
        )
    L, D = zip(*residuals)
    return [
        [F(max(leak_lo, min(L)), GRID**2), F(min(leak_hi, max(L)), GRID**2)],
        [F(max(min(shifts), min(D)), 3 * GRID**2), F(min(max(shifts), max(D)), 3 * GRID**2)],
    ]


def validate(r):
    p, c, s = r["plan"], r["counts"], r["scores"]
    d = s["diagnostic"]
    i = d["row"]
    cal, y = c["cal"], c["y"]
    require(i == p["initial"]["region"]["rows"][0], "changed focus")
    det = determinant(cal)

    def replace(j, v):
        return determinant([a[:j] + [b] + a[j + 1 :] for a, b in zip(cal, v)])

    ws = None
    k = sum(map(sum, cal)) // 4
    n = sum(y)
    if det:
        ws = [
            [replace(j, [int(a == b) for a in range(4)]) * (1 if det > 0 else -1) for b in range(4)]
            for j in range(4)
        ]
        vals = [max(0, replace(j, y) * (1 if det > 0 else -1)) for j in range(4)]
        x = [F(v, sum(vals)) for v in vals]
        require(x == list(map(F, d["masses"])), "changed inverse")
    else:
        require(d["masses"] is None, "unmarked fallback")
        x = [F(1, 4)] * 4
    u = cal[i]
    leak = sum(F(z, k) * v for z, v in zip(u[:3], x[:3]))
    shift = leak - sum(u[:3]) * (1 - x[3]) / (3 * k)
    residual = F(y[i], n) - F(sum(u), 4 * k)
    require(
        [leak, shift, residual] == [F(d[a]) for a in ("leakage", "shift", "residual")],
        "bad estimates",
    )
    L, D = bounds(p, ws)
    require(
        L == list(map(F, d["leakage_bounds"])) and D == list(map(F, d["shift_bounds"])),
        "bad bounds",
    )
    require(
        d["sign"] == ("negative" if D[1] < 0 else "positive" if D[0] > 0 else "unresolved"),
        "bad sign",
    )
    legacy_actions = OLD["allocation"](p)[1]
    actions = r["actions"]
    require(
        all(
            actions[k] == legacy_actions[k] for k in ("triage", "weighted", "measure", "calibrate")
        ),
        "bad control",
    )
    err = check_assignment(
        dict(
            r,
            actions=legacy_actions,
            scores={
                k: v
                for k, v in s.items()
                if k in ("determinant", "full", "row", "weighted", "masses")
            },
        )
    )
    for key, beta in models().items():
        want = actions["triage"]
        if det and r["ends"]:
            ticks = p["request"]["resolution_ticks"]
            gap = F(ticks["measure"] - ticks["calibrate"], 10**8)
            dev = 12000 * x[3] - 3000
            basic = [
                1000,
                1000 * int(n == 8960),
                dev,
                abs(dev),
                F(8000 * (3 * u[3] - sum(u[:3]) - 2 * k), 3 * k),
                gap,
            ]
            v = [round(z) for z in basic + [15 * shift * basic[j] for j in (0, 1, 2, 3, 5)]]
            z = sum(a * b for a, b in zip(v, beta))
            require(v == s["features"] and z == s[key], "different model score")
            if z:
                want = "measure" if z > 0 else "calibrate"
        require(want == actions[key], "wrong choice")
    return err, shift, residual, L, D


def fit_check(source):
    X, y = zip(*training(source))
    errors = {}
    for name, beta in models().items():
        A = np.asarray(X, dtype=float)[:, : len(beta)] / 1000
        penalty = np.eye(len(beta)) * 8
        penalty[0, 0] = 0
        coef = np.linalg.lstsq(np.vstack((A, penalty)), np.r_[y, np.zeros(len(beta))], rcond=None)[
            0
        ]
        errors[name] = float(np.max(abs(coef - np.array(beta) / 10**12)))
        require(errors[name] < 5.1e-13, "independent ridge fit failed")
    return errors


def check(folder, source):
    rows, audit = read(folder)
    summary = json.loads((folder / "summary.json").read_bytes())
    require(
        not audit["failures"] and summary["inputs"] == inputs(), "failed proofs or changed inputs"
    )
    pairs = {a + "_vs_" + b: Counter() for a, b in PAIRS}
    accuracies = {k: Counter() for k in ("zero", "residual")}
    bands = {k: Counter() for k in ("low", "middle", "high")}
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(labels()))
    totals = Counter()
    offset = 0
    error = 0
    for label, seed in zip(labels(), seeds, strict=True):
        rng = np.random.default_rng(seed)
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for i, line in enumerate(f):
                r = json.loads(line)
                s = rows[offset]
                offset += 1
                name, t, leak, delta, inside = replay(rng, r)
                require(
                    s["family"] == name
                    and s["indices"] == r["indices"]
                    and i == r["replica"] == s["replica"]
                    and r["scores"] == s["scores"]
                    and r["actions"] == s["actions"]
                    and s["pending"] == bool(r["ends"])
                    and F(s["truth"]["leakage"]) == leak
                    and F(s["truth"]["shift"]) == delta,
                    "changed record",
                )
                err, d, res, L, D = validate(r)
                error = max(error, err)
                covered = L[0] <= leak <= L[1] and D[0] <= delta <= D[1]
                require(not inside or covered, "box inclusion did not imply diagnostic coverage")
                totals.update(
                    boxes=int(inside),
                    both_covered=int(covered),
                    shift_accurate=int(abs(d - delta) <= F(1, 50)),
                )
                for key, v in (("zero", 0), ("residual", res)):
                    accuracies[key][
                        int(abs(d - delta) <= F(1, 50)) - int(abs(v - delta) <= F(1, 50))
                    ] += 1
                scores = {}
                for arm in ARMS:
                    o = s["outcomes"][r["actions"][arm]]
                    a, b = F(o["lower"]), F(o["upper"])
                    ok = int(a > F(1, 4) and t > F(1, 4) or b <= F(1, 4) and t < F(1, 4))
                    require(
                        ok == o["correct"] and int(a <= t <= b) == o["covered"], "decision error"
                    )
                    scores[arm] = ok
                    totals[arm] += ok
                if s["pending"]:
                    for a, b in PAIRS:
                        pairs[a + "_vs_" + b][scores[a] - scores[b]] += 1
                    key = "low" if 100 * d < -3 else "high" if 100 * d > 3 else "middle"
                    bands[key][scores["measure"] - scores["calibrate"]] += 1
    errors = []
    for data, results in [
        (accuracies, summary["accuracy"]),
        (pairs, summary["policies"]),
        (bands, {k: v["effect"] for k, v in summary["bands"].items()}),
    ]:
        for k, c in data.items():
            e = results[k]
            n = c.total()
            if not n:
                require(e is None, "empty population")
                continue
            require(
                (n, c[1], c[-1], (c[1] - c[-1]) / n)
                == (e["n"], e["wins"], e["losses"], e["estimate"]),
                "wrong pairs",
            )
            lo, hi = beta_bounds(c[1], c[-1], n, 12)
            errors.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])
    require(
        all(totals[k] == summary["all"]["arms"][k]["correct"] for k in ARMS)
        and totals["shift_accurate"] == summary["estimates"]["all"]["shift"]["accurate"]
        and offset == audit["trials"] == 9000
        and len(errors) == 24
        and min(errors) >= -1e-14
        and max(errors) < 3.01e-10
        and error < 5e-10,
        "independent cross-check failed",
    )
    out = dict(
        matched=offset,
        intervals=12,
        totals=totals,
        max_outward_difference=max(errors),
        max_forecast_difference=error,
        ridge_errors=fit_check(source),
    )
    save(folder / "crosscheck.json", out)
    print(out)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
