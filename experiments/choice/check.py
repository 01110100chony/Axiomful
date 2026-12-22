"""Independent draw replay, score calculation and interval cross-check."""

from collections import Counter
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.special import ndtr

from axiom_portable.verify import require, GRID, PROB_SCALE
from experiments.attribution.check import bounds
from experiments.frequencies.check import population as reference
from experiments.regions.check import assignments, contains
from .design import (
    ARMS,
    ACTIONS,
    B,
    C,
    CFG,
    K,
    N,
    T,
    TARGET,
    inputs,
    labels,
    world,
    SUITES,
    COMPARISONS,
)


def transfer_matrix(spec, *, round_once=False):
    """Validate the exact design separately from its binary64 sampling convention."""
    if len(spec) != 2:
        return np.array([[float(F(value, 100)) for value in row] for row in spec])
    u, v = (F(x, 100) for x in spec)
    exact = [
        [float((1 - u) * F(18 if k == i else 1, 20)) for i in range(3)] + [float(u)]
        for k in range(3)
    ]
    exact.append([float((1 - v) / 3)] * 3 + [float(v)])
    staged = [
        [(1 - float(u)) * (0.9 if k == i else 0.05) for i in range(3)] + [float(u)]
        for k in range(3)
    ]
    staged.append([(1 - float(v)) / 3] * 3 + [float(v)])
    require(np.max(np.abs(np.subtract(exact, staged))) <= 2**-52, "response differs from design")
    return np.array(exact if round_once else staged).T


def recreate(rng, r, *, round_once=False):
    suite = r["suite"]
    if suite == "reference":
        j = int(rng.integers(10))
        swap = int(rng.integers(2))
        order = list(range(4))
        if swap:
            order[0], order[3] = 3, 0
        R, q = reference(j)
        R, q = R[order], q[order]
    else:
        j = int(rng.integers(12))
        order = rng.permutation(4).tolist()
        spec = CFG["transfer"][j // 2][2]
        R = transfer_matrix(spec, round_once=round_once)[order]
        theta = world(suite, j)[1]
        x = np.array([float((1 - theta) * F(a, 20)) for a in (9, 7, 4)] + [float(theta)])
        q = R @ x
    require(order == r["order"] and j == r["world"], "wrong population")
    require(
        np.allclose(R.sum(0), 1) and R.min() >= 0 and np.isclose(q.sum(), 1),
        "invalid generating law",
    )

    def calibration(total):
        return np.array([rng.multinomial(total // 4, col) for col in R.T]).T.tolist()

    counts = dict(y=rng.multinomial(N, q).tolist(), cal=calibration(K))
    inc = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()), calibrate=dict(cal=calibration(B // C))
    )
    require(counts == r["counts"] and inc == r["increments"], "input mismatch")
    return R, q


def projected(p, action):
    """Evaluate signed weak duality directly and the variance by a full covariance matrix."""
    bundle = p["forecasts"][action]
    cert = bundle["projection"]
    old = p["initial"]["counts"]
    new = cert["counts"]
    # Reconstruct the integer linear inequalities separately from the generator.
    eye = np.eye(16, dtype=np.int64)
    columns = np.tile(np.eye(4, dtype=np.int64), (4, 1)).T
    rows = np.repeat(np.eye(4, dtype=np.int64), 4, axis=1)
    low, high = np.array(cert["R"])
    left, right = np.array(cert["q"])
    G = np.vstack(
        (
            low.reshape(-1, 1) * np.tile(columns, (4, 1)) - GRID * eye,
            GRID * eye - high.reshape(-1, 1) * np.tile(columns, (4, 1)),
            -GRID * rows,
            GRID * rows,
        )
    )
    h = np.r_[np.zeros(32, dtype=np.int64), -left, right]
    total = 0.0
    limits = []
    for side, dual in enumerate(cert["dual"]):
        sign = 1 - 2 * side
        den = max(b for a, b in dual)
        require(all(den % b == 0 for _, b in dual), "non-dyadic projected dual")
        scaled = np.array([a * (den // b) for a, b in dual], dtype=object)
        level = min(scaled @ G + sign * GRID * den * columns[TARGET].astype(object)) - scaled @ h
        opt = F(int(level), den * GRID)
        edge = max(F(0), opt) if not side else min(F(1), -opt)
        limits.append(edge)
        z = np.array(bundle["points"][side], dtype=float)
        mass = z.sum(axis=0) / z.sum()
        dual = np.array([a / b for a, b in dual])
        margin = sign * float(edge - T)
        variance = 0.0
        if action == "measure":
            blocks = [(old["y"], new["y"], dual[32:36] - dual[36:])]
        else:
            g = (dual[:16] - dual[16:32]).reshape(4, 4) * mass
            blocks = zip(np.array(old["cal"]).T, np.array(new["cal"]).T, g.T, strict=True)
        for initial, final, gradient in blocks:
            prior = np.array(initial) + 0.5
            concentration = prior.sum()
            prob = prior / concentration
            r = sum(final) - sum(initial)
            shift = r * prob - (np.array(final) - initial)
            cov = (
                (np.diag(prob) - np.outer(prob, prob))
                * r
                * (concentration + r)
                / (1 + concentration)
            )
            variance += float(gradient @ cov @ gradient) / (sum(final) ** 2)
            margin += float(shift @ gradient) / sum(final)
        total += (
            float(ndtr(margin / np.sqrt(variance)))
            if variance > 0
            else float(margin > 0 or (side and margin == 0))
        )
    return min(total, 1.0), limits[1] - limits[0]


def verify_choice(row):
    p = row["plan"]
    r = p["request"]
    require(assignments(row["counts"]) == p["initial"]["region"]["rows"], "wrong cross assignment")
    if not p["forecasts"]:
        require(set(row["actions"].values()) == {r["action"]}, "different stop")
        return 0
    estimates = {a: projected(p, a) for a in ACTIONS}
    m, c = (r["resolution_ticks"][a] for a in ACTIONS)
    lo, hi = map(F, r["numerical"]["after"])
    ratio = (estimates["calibrate"][1] - estimates["measure"][1]) / (hi - lo)
    w = round(ratio * 10**12)
    signed = 18 * m - 22 * c + 40 * w + 2 * 10**12
    require(
        r["adjustment"]["relative_width_ticks"] == w and r["adjustment"]["signed_score"] == signed,
        "wrong width or score",
    )
    a = row["actions"]
    require(
        a["adjusted"] == ("measure" if signed >= 0 else "calibrate")
        and a["triage"] == ("measure" if m >= c else "calibrate"),
        "assignment mismatch",
    )
    return max(
        abs(estimates[name][0] - r["resolution_ticks"][name] / PROB_SCALE) for name in ACTIONS
    )


def check(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    summary = json.loads((folder / "summary.json").read_bytes())
    require(audit["inputs"] == inputs() and not audit["failures"], "failed or different simulation")
    totals = {k: {a: Counter() for a in ARMS} for k in SUITES}
    diff = {k: {pair: [] for pair in COMPARISONS} for k in SUITES}
    n = 0
    max_error = 0
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(labels()))
    for label, seed in zip(labels(), seeds, strict=True):
        rng = np.random.Generator(np.random.PCG64(seed))

        def read(ext, key):
            content = gzip.decompress((folder / (label + ext)).read_bytes())
            require(
                hashlib.sha256(content).hexdigest() == audit["cells"][label][key], "changed data"
            )
            return map(json.loads, content.splitlines())

        for i, (r, s) in enumerate(
            zip(
                read(".jsonl.gz", "records_sha256"),
                read(".verified.gz", "verified_sha256"),
                strict=True,
            )
        ):
            require(
                r["replica"] == s["replica"] == i
                and s["world"] == r["world"]
                and s["suite"] == r["suite"]
                and r["actions"] == s["actions"],
                "pair mismatch",
            )
            R, q = recreate(rng, r)
            max_error = max(max_error, verify_choice(r))
            suite = r["suite"]
            theta = world(suite, r["world"])[1]
            scores = {}
            start = contains(r["plan"]["initial"], R, q)
            for arm, action in r["actions"].items():
                a = s["outcomes"][action]
                lo, hi = F(a["lower"]), F(a["upper"])
                ok = int((lo > T and theta > T) or (hi <= T and theta <= T))
                scores[arm] = ok
                require(
                    ok == a["correct"] and int(lo <= theta <= hi) == a["covered"],
                    "wrong classification",
                )
                t = totals[suite][arm]
                t["target"] += int(lo <= theta <= hi)
                t["correct"] += ok
                t["observed_boxes"] += int(
                    start and (not s["pending"] or contains(r["ends"][action], R, q))
                )
            if s["pending"]:
                for pair in COMPARISONS:
                    diff[suite][pair].append(scores[pair[0]] - scores[pair[1]])
            n += 1
    errors = []
    for suite in SUITES:
        result = summary["suites"][suite]
        for arm in ARMS:
            require(
                result["all"]["arms"][arm]["correct"] == totals[suite][arm]["correct"],
                "wrong total",
            )
        for pair, d in diff[suite].items():
            e = result["effects"]["_vs_".join(pair)]
            require(e["estimate"] == sum(d) / len(d) and e["n"] == len(d), "wrong estimate")
            lo, hi = bounds(
                d.count(1), d.count(-1), len(d), float(CFG["family_error"]) / (4 * CFG["family"])
            )
            errors.extend((lo - float(F(e["low"])), float(F(e["high"])) - hi))
    require(
        n == audit["trials"]
        and len(errors) == 2 * CFG["family"]
        and min(errors) >= -1e-14
        and max(errors) < 2.01e-10
        and max_error < 5e-10,
        "independent checks failed",
    )
    report = dict(
        matched_trials=n,
        intervals=len(errors) // 2,
        max_outward_difference=max(errors),
        max_forecast_difference=max_error,
        paths=totals,
    )
    print(report)
    (folder / "crosscheck.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
