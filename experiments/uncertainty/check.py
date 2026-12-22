"""Separate replay of historical regressions, dispersion, samples, policies and intervals."""

from collections import defaultdict
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import ndtr, expit, logit
from scipy.optimize import root
from scipy.stats import beta
from axiom_portable.verify import require, GRID
from experiments.choice.check import projected
from experiments.transition.check import beta_bounds
from experiments.pricing.audit import read as read_training
from .audit import read, save
from .design import ARMS, CFG, DETECTORS, model

A = ("measure", "calibrate")
S = 10**12


def statistics(p, a, side):
    bundle = p["forecasts"][a]
    cert = bundle["projection"]
    old = p["initial"]["counts"]
    new = cert["counts"]
    low, high = np.asarray(cert["R"]) / GRID
    left, right = np.asarray(cert["q"]) / GRID
    weights = np.array([x / y for x, y in cert["dual"][side]])
    lmat, hmat = weights[:16].reshape(4, 4), weights[16:32].reshape(4, 4)
    main = weights[32:36] - weights[36:]
    term = np.sum(lmat * low - hmat * high, axis=0)
    sign = 1 - 2 * side
    term[3] += sign
    level = (
        np.min(term[None, :] - lmat + hmat - main[:, None])
        + weights[32:36] @ left
        - weights[36:] @ right
    )
    margin = max(level, -side) - sign * 0.25
    z = np.asarray(bundle["points"][side], dtype=float)
    mass = z.sum(axis=0) / z.sum()
    blocks = (
        [(old["y"], new["y"], main)]
        if a == "measure"
        else zip(
            np.array(old["cal"]).T, np.array(new["cal"]).T, ((lmat - hmat) * mass).T, strict=True
        )
    )
    variance = 0.0
    for baseline, future, g in blocks:
        prior = np.array(baseline) + 0.5
        conc = prior.sum()
        prob = prior / conc
        new_n = sum(future)
        draws = new_n - sum(baseline)
        ratio = draws / conc
        margin += g @ (draws * prob + np.asarray(baseline) - future) / new_n
        covariance = (np.diag(prob) - np.outer(prob, prob)) * draws * conc / (conc + 1) / new_n**2
        variance += g @ covariance @ g
    return np.sqrt(variance * (1 + ratio)), margin, np.sqrt(variance), ratio


def regressors(p):
    ticks = p["request"]["resolution_ticks"]
    a, b = sorted(A, key=lambda k: -ticks[k])
    require(a == p["request"]["action"], "different triage")
    left, right = map(F, p["request"]["numerical"]["after"])
    side = int(F(1, 4) - left > right - F(1, 4))
    first, second = [statistics(p, k, side) for k in (a, b)]
    u, v = [round(float(t[0]) * S) for t in (first, second)]
    den1, den2 = [round(float(t[2]) * S) for t in (first, second)]
    rev = (
        ndtr((second[1] * S / den2 - first[1] * S / den1) / np.sqrt(first[3] + second[3]))
        if den1 and den2
        else 0.5
    )
    x, y = F(ticks[a], S), F(ticks[b], S)
    mid = x + y - 1
    t = 1 if a == A[0] else -1
    base = [
        1,
        mid,
        5 * (x - y),
        mid * mid,
        t,
        int(sum(p["initial"]["counts"]["y"]) == 8960),
        3 - 4 / F(p["calibration_cost"]),
        t * mid,
    ]
    reversal = 4 * float(rev) - 1
    more = [
        F(u, 10**10),
        F(v, 10**10),
        F(4 * (u - v), 10**10),
        reversal,
        reversal * float(mid),
        F(4 * (u - v), 10**10) * mid,
    ]
    features = [
        round(1e4 * float(i)) if type(i) is not F else round(10000 * i) for i in base + more
    ]
    risk = y * (1 - x)
    denom = x + y - 2 * x * y
    off = logit(np.clip([float(risk), float(risk / denom) if denom else 0.5], 0.001, 0.999))
    return (
        np.array(features) / 1e4,
        off,
        dict(raw=float(risk), gap=float(1 - x + y), reversal=float(rev)),
        (u, v),
        side,
    )


def compute(p):
    x, z, scores, sd, side = regressors(p)
    direction = {}
    for i, (task, target) in enumerate([("risk", scores), ("direction", direction)]):
        for k, b in model()["coefficients"][task].items():
            target[k] = float(expit(z[i] + x[: len(b)] @ b / 1e9))
    return x, z, scores, direction, sd, side


def refit(folder):
    rows, meta = read_training(folder)
    require(not meta["failures"], "bad labels")
    it = iter(rows)
    data = []
    for path in sorted(folder.glob("*.jsonl.gz")):
        with gzip.open(path) as f:
            for line in f:
                r = next(it)
                if not r["pending"]:
                    continue
                for price, plan in json.loads(line)["plans"].items():
                    first = r["pairs"][0]
                    gain = first["measure"]["correct"] - first[price]["correct"]
                    y = gain if plan["request"]["action"] == "calibrate" else -gain
                    data.append((*compute(plan)[:3], y))
    require(next(it, None) is None and len(data) == 8451, "history size")
    x = np.array([v[0] for v in data])
    z = np.array([v[1] for v in data])
    y = np.array([v[-1] for v in data])
    errors = {}
    for i, name in enumerate(("risk", "direction")):
        keep = np.ones(len(y), bool) if i == 0 else y != 0
        for k, num in (("score", 8), ("full", 14)):
            f = x[keep, :num]

            def grad(b):
                return (
                    f.T @ (expit(z[keep, i] + f @ b) - (y[keep] > 0)) / 3 + 12 * np.r_[0.0, b[1:]]
                )

            fit = root(grad, np.zeros(num), method="lm", options={"xtol": 1e-13, "ftol": 1e-13})
            error = float(max(abs(fit.x - np.array(model()["coefficients"][name][k]) / 1e9)))
            require(
                fit.success and max(abs(grad(fit.x))) < 1e-8 and error < 5.1e-10, "refit mismatch"
            )
            errors[name + "_" + k] = error
    for k in DETECTORS:
        cutoff = sorted(v[2][k] for v in data)[6760]
        require(abs(cutoff - model()["cut"][k] / S) < 1e-9, "cutoff mismatch")
    return errors


def assignment(p, s):
    x, z, q, conditional, sd, side = compute(p)
    sig = s["scores"]["signal"]
    ticks = p["request"]["resolution_ticks"]
    require(
        side == sig["side"] and max(abs(a - b) for a, b in zip(sd, sig["sd"], strict=True)) <= 1,
        "different dispersion",
    )
    rawerr = max(abs(ticks[k] / S - projected(p, k)[0]) for k in A)
    prob = max(abs(v - s["scores"]["risk"][k] / S) for k, v in q.items())
    prob = max(prob, *[abs(v - s["scores"]["direction"][k] / S) for k, v in conditional.items()])
    require(rawerr < 5e-10 and prob < 1e-9, "different forecast")
    flags = {k: v >= model()["cut"][k] / S - 0.5 / S for k, v in q.items()}
    require(flags == s["scores"]["flags"], "different flags")
    a, b = sorted(A, key=lambda k: -ticks[k])
    expected = dict(
        triage=a, measure="measure", calibrate="calibrate", flip_alert=b if flags["full"] else a
    )
    for key, k in (("selective", "full"), ("score_only", "score")):
        expected[key] = b if q[k] >= 0.1 and conditional[k] > 0.5 else a
    require(expected == s["actions"], "different intervention")
    return float(rawerr), float(prob)


def replay(r, rng):
    idx = [int(rng.integers(k)) for k in (2, 3, 3, 901, 4, 2, 51)]
    order = rng.permutation(4).tolist()
    require(idx == r["indices"] and order == r["order"], "changed scenario")
    i, j, k, h, m, side, u = idx
    n = (8192, 8960)[i]
    b = 12288 + 4096 * j
    t = 250 + (2 * side - 1) * (45 + u)
    mat = np.array(CFG["matrices"][m][1])[order]
    q = mat @ np.array([(900 - h) * (1000 - t), h * (1000 - t), 100 * (1000 - t), 1000 * t]) / 1e8

    def draw(main, cal):
        y = rng.multinomial(main, q).tolist()
        c = np.asarray([rng.multinomial(cal // 4, col / 100) for col in mat.T]).T.tolist()
        return y, c

    y, c = draw(n, 20480 - n)
    require(dict(y=y, cal=c) == r["counts"], "wrong baseline")
    for a, pair in enumerate(r["branches"]):
        y, c = draw(b, b * (8, 6, 5)[k] // 8)
        require(pair["increments"] == dict(measure=dict(y=y), calibrate=dict(cal=c)), "wrong pair")
        if j == k == 0:
            require(rng.multinomial(4096, q).tolist() == r["control"]["extra"][a]["y"], "bad extra")
    return F(t, 1000)


def classify(o, t):
    lo, hi = F(o["lower"]), F(o["upper"])
    verdict = "above" if lo > F(1, 4) else "at_or_below" if hi <= F(1, 4) else "inconclusive"
    ok = int(verdict == ("above" if t > F(1, 4) else "at_or_below"))
    require(
        ok == o["correct"] and verdict == o["decision"] and int(lo <= t <= hi) == o["covered"],
        "wrong decision",
    )
    return ok


def check(folder, fit_errors):
    rows, meta = read(folder)
    s = json.loads((folder / "summary.json").read_bytes())
    require(not meta["failures"], "failed proofs")
    rates = defaultdict(list)
    effects = defaultdict(list)
    errors = []
    losses = []
    offset = repeat = 0
    for idx, file in enumerate(sorted(folder.glob("*.jsonl.gz"))):
        rng = np.random.default_rng(np.random.SeedSequence(691420357, spawn_key=(idx,)))
        with gzip.open(file) as f:
            for line in f:
                r = json.loads(line)
                t = replay(r, rng)
                v = rows[offset]
                offset += 1
                require(
                    v["indices"] == r["indices"]
                    and v["actions"] == r["actions"]
                    and v["scores"] == r["scores"],
                    "unmatched rows",
                )
                pairs = [
                    {a: classify(o, t) for a, o in v[j].items()} for j in ("outcomes", "repeat")
                ]
                if not v["pending"]:
                    continue
                errors.append(assignment(r["plan"], v))
                if r["control"]:
                    errors.append(assignment(r["control"]["plan"], v["control"]))
                    extra = [classify(o, t) for o in v["control"]["measure"]]
                    effects["matched"].append(extra[0] - pairs[0]["measure"])
                y = {a: pairs[0][b] for a, b in v["actions"].items()}
                repeat += int(pairs[1][v["actions"]["triage"]] < max(pairs[1].values()))
                loss = int(y["triage"] < max(y.values()))
                flags = v["scores"]["flags"]
                alert = int(flags["full"])
                losses.append((loss - v["scores"]["risk"]["full"] / S) ** 2)
                for k, flag in flags.items():
                    if flag:
                        rates["precision_" + k].append(loss)
                    if loss:
                        rates["sensitivity_" + k].append(int(flag))
                        if k != "full":
                            effects["sensitivity_gain_" + k].append(alert - flag)
                    elif k in ("score", "raw"):
                        effects["false_positive_gain_" + k].append(alert - flag)
                if not alert:
                    rates["unflagged_loss"].append(loss)
                if y["measure"] != y["calibrate"]:
                    rates["exclusive_" + ("high" if alert else "low")].append(loss)
                for k in ARMS[1:]:
                    effects["gain_" + k].append(y["selective"] - y[k])
                effects["blind"].append(y["flip_alert"] - y["triage"])
    discrepancies = []
    for k, values in {**rates, **effects}.items():
        e = s["intervals"][k]
        n, w, lost = len(values), values.count(1), values.count(-1)
        require(e["n"] == n and e["estimate"] == sum(values) / n, "wrong estimate")
        if k in rates:
            lo = beta.ppf(0.05 / 104, w, n - w + 1) if w else 0.0
            hi = beta.isf(0.05 / 104, w + 1, n - w) if w < n else 1.0
        else:
            require((w, lost) == (e["wins"], e["losses"]), "paired count mismatch")
            lo, hi = beta_bounds(w, lost, n, 26)
        discrepancies.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])
    require(
        offset == 6000
        and repeat == s["repeat"]["losses"]
        and abs(np.mean(losses) - s["screen"]["full"]["brier"]) < 1e-14,
        "wrong totals",
    )
    require(
        len(discrepancies) == 52 and min(discrepancies) >= -1e-14 and max(discrepancies) < 3.01e-10,
        "invalid intervals",
    )
    result = dict(
        verified_subjects=offset,
        scored_plans=len(errors),
        fit_errors=fit_errors,
        intervals=26,
        max_outward_difference=float(max(discrepancies)),
        max_projection_error=max(v[0] for v in errors),
        max_score_error=max(v[1] for v in errors),
    )
    save(folder / "crosscheck.json", result)
    print(result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), refit(Path(sys.argv[2])))
