"""Independent assignment DP, integer probes and an optional full-path audit."""

import argparse
import csv
from fractions import Fraction as F
import hashlib
import json
from math import comb, factorial, prod
from pathlib import Path

import numpy as np
from scipy.stats import beta
from axiom_portable.verify import GRID, check_box
from experiments.temporal.audit import by_slot
from experiments.temporal.design import cycle_law, require
from .design import P, R, N, UNIT, BINS, probabilities, cutpoints, digest
from .run import METRICS, summarize


def law(profile, x, j):
    """Independent role probabilities, assignment DP and score moments."""
    a, b = [F(z, 100) for z in profile["baseline"]]
    adversary = profile["id"] == "anticipating"
    if adversary:
        changes = [10] * 10
    elif "slot_percent" in profile:
        changes = profile["slot_percent"]
    else:
        changes = [profile["epoch_percent"][j]] * 10
    probs = []
    for delta in changes:

        def rate(v, main):
            fraction = F(abs(delta), 100) if main or not adversary else F(0)
            u = (1 - fraction) * v + fraction * int(delta > 0)
            result = (a * u + b * (1 - u)) * UNIT
            require(result.denominator == 1, "fractional unit")
            return int(result)

        probs.append((rate(F(x, 100), True), rate(1, False), rate(0, False)))
    probs = tuple(probs)
    require(probs == probabilities(profile, x, j), "physical generator")
    nums = by_slot(probs, False)
    den = 90 * UNIT**10
    require(sum(nums) == den and cycle_law(probs, False) == (nums, den), "assignment probabilities")
    scores = [0] * 17
    for i, w in enumerate(nums):
        scores[8 + i // 4 - 4 * ((i // 2) % 2 + i % 2)] += w
    mean = F(sum((i - 8) * mass for i, mass in enumerate(scores)), den)
    if adversary:
        q = F(9 * x + 100, 1000)
        expected = [F(comb(8, k)) * q**k * (1 - q) ** (8 - k) for k in range(9)]
        require([F(w, den) for w in scores] == [0] * 4 + expected + [0] * 4, "role leakage model")
        if x == 50:
            require(mean == F(2, 5), "anticipation sign")
    else:
        target = F(4, 5) * (F(x, 100) - F(1, 2)) * sum(F(u - v, UNIT) for _, u, v in probs)
        require(mean == target and sum(u - v for _, u, v in probs) >= 0, "conditional sign")
    edges = [sum(scores[:i]) * BINS // den for i in range(1, 17)]
    require(edges == cutpoints(probs).tolist(), "quantized CDF")
    return np.array(edges, dtype=np.int64)


def direct(seq):
    pos = neg = 1
    bound = 20
    answer = None
    for t, d in enumerate(seq, 1):
        pos *= 16 + int(d)
        neg *= 16 - int(d)
        bound *= 16
        if answer is None and max(pos, neg) >= bound:
            answer = (t, 1 if pos >= bound else -1)
    require(t == 512, "full path")
    return (*(answer or (t, 0)), int(pos >= bound) - int(neg >= bound))


def inputs(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = [
            {k: (v if k == "profile" else int(v)) for k, v in r.items()} for r in csv.DictReader(f)
        ]
    return rows, json.loads((folder / "replay.json").read_bytes())


def audit(folder):
    rows, probes = inputs(folder)
    cells = [(p["id"], x) for p in P["profiles"] for x in P["population_percent"]]
    require(
        [(r["profile"], r["x"]) for r in rows] == cells and len(probes) == len(cells) == 42, "grid"
    )
    rate = F(1, 84000)
    require(2 * rate * 42 * 10 == F(1, 100), "MC allocation")
    require(F(16 * 512, BINS) < F(1, 10**9), "CDF perturbation")
    z = 2 * R * F(14, 1000) ** 2
    require(sum(z**k / factorial(k) for k in range(40)) > 1 / rate, "saving radius")
    cases = 0
    for profile in P["profiles"]:
        for x in P["population_percent"]:
            for j in range(2 if profile["id"] == "feedback" else 4):
                law(profile, x, j)
                cases += 1
    require(np.array_equal(law(P["profiles"][-1], 50, 0), law(P["profiles"][0], 55, 0)), "mimic")
    for r in rows:
        for arm in ("seq", "fixed"):
            require(sum(r[arm + "_" + m] for m in ("correct", "wrong", "open")) == R, "partition")
        require(
            r["seq_open"] <= r["fixed_open"]
            and r["gain"] - r["loss"] == r["seq_correct"] - r["fixed_correct"],
            "pairing",
        )
        for m in METRICS:
            k = r[m]
            low, high = r[m + "_low"], r[m + "_high"]
            check_box(
                k, R, max(0, low + 10) if low else 0, high - 10 if high < GRID else GRID, rate
            )
            for count, lim in [(k, low), (R - k, GRID - high)]:
                q = 0 if count == 0 else beta.ppf(float(rate), count, R - count + 1)
                require(-1e-13 <= q - lim / GRID < 1.2e-9, "MC endpoint")
        for tail, other in [("low", "high"), ("high", "low")]:
            require(r["net_" + tail] == r["gain_" + tail] - r["loss_" + other], "gain interval")
        saved = 1 - F(r["cycles"], R * N)
        width = F(14, 1000) + F(1, 10**9)
        require(0 <= max(0, saved - width) * GRID - r["saved_low"] < 1, "saving lower bound")
        require(0 <= r["saved_high"] - min(1, saved + width) * GRID < 1, "saving upper bound")
        q = probes[f"{r['profile']}/{r['x']}"]
        require(len(q["scores"]) == 4, "probe count")
        for path, t, u, v in zip(q["scores"], q["cycles"], q["seq"], q["fixed"], strict=True):
            require(direct(path) == (t, u, v), "integer replay")
    summary = json.loads((folder / "summary.json").read_bytes())
    require(summary == summarize(rows, rate) and summary["protocol"] == digest(), "summary")
    weights = [F(comb(8, k) * 11**k * 9 ** (8 - k), 20**8) for k in range(9)]
    moment = sum(w * F(20 - k, 16) ** 4 for k, w in enumerate(weights))
    mu = sum(w * F(16, 12 + k) for k, w in enumerate(weights))
    floor = 1 - 20 * mu**512 - F(1, 20**4)
    require(moment <= 1 and floor > F(9969, 10000), "anticipation bound")
    return dict(
        kernel_checks=cases,
        exact_paths=4 * len(rows),
        mc_intervals=9 * len(rows),
        savings_intervals=len(rows),
        integer_fallbacks=sum(r["fallbacks"] for r in probes.values()),
        fourth_moment=str(moment),
        reciprocal_mean=str(mu),
        anticipating_lower_floor_12=int(floor * 10**12),
    )


def independent_paths(pid, x):
    """Regenerate from high raw bits. Choose the feedback branch before drawing its score."""
    profile = P["profiles"][pid]
    bitgen = np.random.PCG64DXSM(np.random.SeedSequence([P["seed"], pid, x]))
    rng = (bitgen.random_raw((R, N)) >> np.uint64(11)).astype(np.int64)
    out = np.empty((R, N), dtype=np.int8)
    if profile["id"] == "feedback":
        rules = [law(profile, x, i) for i in (0, 1)]
        prev = np.zeros(R, dtype=bool)
        for t in range(N):
            for branch in (False, True):
                mask = prev == branch
                out[mask, t] = np.digitize(rng[mask, t], rules[int(branch)]) - 8
            prev = out[:, t] > 0
    else:
        for j in range(4):
            cols = slice(j * 128, (j + 1) * 128)
            out[:, cols] = np.digitize(rng[:, cols], law(profile, x, j)) - 8
    return out


def full(folder):
    rows, probes = inputs(folder)
    reversals = []
    near = 0
    for r in rows:
        name, x = r["profile"], r["x"]
        pid = next(i for i, p in enumerate(P["profiles"]) if p["id"] == name)
        paths = independent_paths(pid, x)
        ref = probes[f"{name}/{x}"]
        require(hashlib.sha256(paths.tobytes()).hexdigest() == ref["sha256"], "score stream")
        require(paths[[0, 1, -2, -1]].tolist() == ref["scores"], "probes")
        first = np.zeros(R, dtype=int)
        fixed = first.copy()
        cycles = np.full(R, N)
        for start in range(0, R, 2048):
            span = slice(start, start + 2048)
            block = paths[span]
            side = np.zeros(block.shape, dtype=np.int8)
            # Exact dyadic factors, all prefix products normal in binary64.
            # The 1e-10 absolute guard at 20 exceeds the product rounding envelope.
            for sign in (-1, 1):
                w = np.cumprod((16 + sign * block) / 16.0, axis=1)
                passed = w >= 20
                for i, t in zip(*np.nonzero(np.abs(w - 20) < 1e-10), strict=True):
                    passed[i, t] = prod(
                        16 + sign * int(d) for d in block[i, : t + 1]
                    ) >= 20 * 16 ** int(t + 1)
                    near += 1
                side[passed] = sign
            i = np.arange(len(block))
            t = np.where(side.any(axis=1), np.argmax(side != 0, axis=1), N - 1)
            first[span], fixed[span], cycles[span] = side[i, t], side[:, -1], t + 1
        truth = 1 if x > 50 else -1
        for arm, decisions in [("seq", first), ("fixed", fixed)]:
            for suffix, code in [("wrong", -truth), ("open", 0), ("correct", truth)]:
                require(np.sum(decisions == code) == r[arm + "_" + suffix], "full counts")
        require(np.sum((first == truth) & (fixed != truth)) == r["gain"], "discordance")
        require(np.sum((fixed == truth) & (first != truth)) == r["loss"], "loss")
        require(np.sum(cycles) == r["cycles"] and np.sum(cycles < N) == r["earlier"], "total cost")
        require(
            np.quantile(cycles, [0.5, 0.9], method="inverted_cdf").tolist()
            == [r["median"], r["p90"]],
            "quantiles",
        )
        rev = np.flatnonzero(first * fixed == -1)
        require(len(rev) == r["reversal"], "reversals")
        for i in rev:
            path = paths[i].tolist()
            t, u, v = direct(path)
            require((t, u, v) == (cycles[i], first[i], fixed[i]), "opposing signs")
            reversals.append(
                dict(profile=name, x=x, index=int(i), cycles=t, seq=u, fixed=v, scores=path)
            )
        print(name, x, flush=True)
    return dict(
        paths=R * len(rows), products=2 * R * N * len(rows), fallbacks=near, reversals=reversals
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    files = {"audit.json": audit(args.folder)}
    if args.full:
        files["crosscheck.json"] = full(args.folder)
    for name, result in files.items():
        path = args.folder / name
        if args.record:
            with path.open("x", encoding="utf8", newline="\n") as f:
                f.write(json.dumps(result, indent=2) + "\n")
        else:
            require(json.loads(path.read_bytes()) == result, "stale " + name)
        print(name, {k: v for k, v in result.items() if k != "reversals"})
