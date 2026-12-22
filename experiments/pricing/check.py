"""Independent score reconstruction, historical refit, RNG and endpoint replay."""

from collections import defaultdict
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import gzip
import json
import sys

import numpy as np
from scipy.special import logit, expit
from scipy.optimize import root
from axiom_portable.verify import require
from experiments.transition.check import beta_bounds
from experiments.winner.check import alternative_features, projected
from experiments.winner.audit import read as historical
from .audit import read, save
from .design import ARMS, CFG, model, W

P = ("16/15", "4/3", "8/5")
A = ("measure", "calibrate")


def regressors(plan):
    price = F(plan["calibration_cost"])
    x = [1.0, float(3 - 4 / price)]
    fields = {"price": (x, 0.0)}
    f = alternative_features(plan)
    m, c = [F(plan["request"]["resolution_ticks"][a], 10**12) for a in A]
    raw = float(m * (1 - c) / (m + c - 2 * m * c)) if m != c else 0.5
    if f:
        z = logit(np.clip(raw, 0.005, 0.995))
        a = [1.0, f[1] / 1e4, *[v / 1e4 for v in f[4:9]]]
        fields.update(case_price=(a + x[1:], z), case=(a, z), shift=(x, z))
    return f, raw, fields


def refit(folder):
    rows, audit = historical(folder)
    require(not audit["failures"], "failed history")
    training = defaultdict(list)
    stream = iter(rows)
    for file in sorted(folder.glob("*.jsonl.gz")):
        with gzip.open(file) as src:
            for line in src:
                r = next(stream)
                if not r["pending"]:
                    continue
                m, c = [r["outcomes"][a]["correct"] for a in A]
                if m == c:
                    continue
                plan = json.loads(line)["plan"]
                for k, (x, z) in regressors(plan)[2].items():
                    training[k].append((x, z, m))
    require(
        next(stream, None) is None
        and {k: len(v) for k, v in training.items()} == model()["labels"],
        "historical mismatch",
    )
    errors = {}
    for key, items in training.items():
        x, z, y = map(np.asarray, zip(*items, strict=True))

        def gradient(b):
            return x.T @ (expit(x @ b + z) - y) + 12 * np.r_[0.0, b[1:]]

        fit = root(
            gradient, np.zeros(x.shape[1]), method="lm", options={"xtol": 1e-13, "ftol": 1e-13}
        )
        error = max(abs(fit.x - np.array(model()["coefficients"][key]) / 1e9))
        require(
            fit.success and max(abs(gradient(fit.x))) < 1e-8 and error < 5.01e-10, "different fit"
        )
        errors[key] = float(error)
    return errors


def replay(r, rng):
    idx = [int(rng.integers(k)) for k in (2, 901, 4, 2, 51)]
    order = rng.permutation(4).tolist()
    require(idx == r["indices"] and order == r["order"], "different subject")
    i, h, j, side, u = idx
    n = (8192, 8960)[i]
    t = 250 + (2 * side - 1) * (45 + u)
    mat = np.array(CFG["matrices"][j][1])[order]
    q = mat @ np.array([(900 - h) * (1000 - t), h * (1000 - t), 100 * (1000 - t), 1000 * t]) / 1e8

    def cal(per):
        return np.asarray([rng.multinomial(per, col / 100) for col in mat.T]).T.tolist()

    require(
        dict(y=rng.multinomial(n, q).tolist(), cal=cal((20480 - n) // 4)) == r["counts"],
        "initial draw mismatch",
    )
    for pair in r["pairs"]:
        require(pair["measure"] == rng.multinomial(16384, q).tolist(), "main mismatch")
        for price, size in zip(reversed(P), (2560, 512, 768), strict=True):
            require(pair["chunks"][price] == cal(size), "wrong chunk")
    return F(t, 1000)


def assignment(plan, s):
    f, raw, fields = regressors(plan)
    ticks = plan["request"]["resolution_ticks"]
    err = max(abs(projected(plan, a)[0] - ticks[a] / 1e12) for a in A)
    default = A[int(ticks["measure"] < ticks["calibrate"])]
    actions = dict.fromkeys(ARMS, default)
    actions.update(measure="measure", calibrate="calibrate")
    probs = {"triage": raw}
    if f:
        fields["legacy"] = (np.asarray(f) / 1e4, 0)
    for k, (x, z) in fields.items():
        b = (
            W["model"]()["coefficients"]["conditional"]
            if k == "legacy"
            else model()["coefficients"][k]
        )
        eta = np.dot(x, b) / 1e9 + z
        probs[k] = expit(eta)
        if eta:
            actions[k] = A[int(eta < 0)]
    require(
        actions == s["actions"]
        and s["middle"] == bool(f)
        and probs.keys() == s["probabilities"].keys(),
        "changed policy",
    )
    delta = max(abs(v - s["probabilities"][k] / 1e12) for k, v in probs.items())
    require(delta < 1e-11 and err < 5e-10, "forecast error")
    return float(err), float(delta)


def check(folder, history):
    fit = refit(history)
    rows, meta = read(folder)
    require(not meta["failures"], "failed proofs")
    summary = json.loads((folder / "summary.json").read_bytes())
    data = defaultdict(list)
    repeats = defaultdict(int)
    brier = defaultdict(list)
    errors = []
    offset = 0
    for j, file in enumerate(sorted(folder.glob("*.jsonl.gz"))):
        rng = np.random.default_rng(np.random.SeedSequence(384612905, spawn_key=(j,)))
        with gzip.open(file) as src:
            for line in src:
                r = json.loads(line)
                t = replay(r, rng)
                s = rows[offset]
                offset += 1
                require(
                    r["choices"] == s["choices"] and r["indices"] == s["indices"], "case mismatch"
                )
                for pair in s["pairs"]:
                    for o in pair.values():
                        lower, h = F(o["lower"]), F(o["upper"])
                        decision = (
                            "above"
                            if lower > F(1, 4)
                            else "at_or_below"
                            if h <= F(1, 4)
                            else "inconclusive"
                        )
                        require(
                            o["decision"] == decision
                            and o["correct"]
                            == int(decision == ("above" if t > F(1, 4) else "at_or_below"))
                            and o["covered"] == int(lower <= t <= h),
                            "wrong verdict",
                        )
                if not s["pending"]:
                    require(
                        all(
                            set(v["actions"].values()) == {r["plans"][p]["request"]["action"]}
                            for p, v in s["choices"].items()
                        ),
                        "bad stop",
                    )
                    continue
                first, second = s["pairs"]
                for p in P:
                    v = s["choices"][p]
                    errors.append(assignment(r["plans"][p], v))
                    keys = {
                        a: ("measure" if k == "measure" else p) for a, k in v["actions"].items()
                    }
                    y = {a: first[k]["correct"] for a, k in keys.items()}
                    for a in ARMS[1:]:
                        data[p, "operational", a].append(y["case_price"] - y[a])
                    data[p, "measure_vs_calibrate", ""].append(y["measure"] - y["calibrate"])
                    if v["middle"] and y["measure"] != y["calibrate"]:
                        for a in ("price", "triage"):
                            data[p, "conditional", a].append(y["case_price"] - y[a])
                        for a, q in v["probabilities"].items():
                            brier[p, a].append((q / 1e12 - y["measure"]) ** 2)
                    if second[p]["correct"] != second["measure"]["correct"]:
                        for a, k in keys.items():
                            repeats[p, a] += second[k]["correct"]
                for a, b in combinations(P, 2):
                    data["", "calibration_gain", a + " vs " + b].append(
                        first[a]["correct"] - first[b]["correct"]
                    )
    deviations = []
    for (p, kind, key), v in data.items():
        g = (summary["prices"][p] if p else summary)[kind]
        e = g[key] if key else g
        w, losses, n = v.count(1), v.count(-1), len(v)
        require(
            (e["wins"], e["losses"], e["n"], e["estimate"]) == (w, losses, n, (w - losses) / n),
            "wrong estimate",
        )
        lo, hi = beta_bounds(w, losses, n, 33)
        deviations.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])
    for p in P:
        g = summary["prices"][p]
        for a in ARMS:
            require(g["repeat"]["hits"][a] == repeats[p, a], "wrong repeat score")
        for a in ARMS[:-2]:
            require(
                abs(g["middle"]["models"][a]["brier"] - np.mean(brier[p, a])) < 1e-13,
                "wrong Brier loss",
            )
    require(
        offset == 4800
        and len(deviations) == 66
        and min(deviations) >= -1e-14
        and max(deviations) < 3.01e-10,
        "bad intervals",
    )
    result = dict(
        subjects=offset,
        plans_scored=len(errors),
        intervals=len(data),
        max_outward_error=max(deviations),
        fit_errors=fit,
        max_projection_error=max(x for x, y in errors),
        max_probability_error=max(y for x, y in errors),
    )
    save(folder / "crosscheck.json", result)
    print(result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
