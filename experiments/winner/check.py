"""Independent reproduction of inputs, features, fits, assignments and inferences."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as F
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import root
from scipy.special import expit
from scipy.stats import beta

from axiom_portable.verify import require
from experiments.choice.check import projected
from experiments.transition.check import beta_bounds, determinant
from .audit import read, save
from .design import ARMS, ACTIONS, CFG, OLD, labels, inputs, model


def alternative_features(p):
    ticks = p["request"]["resolution_ticks"]
    i, j = (ticks[k] for k in ACTIONS)
    if not 4 * 10**11 <= i + j < 18 * 10**11:
        return None
    c = p["initial"]["counts"]
    y, cal = c["y"], c["cal"]
    k = sum(map(sum, cal)) // 4
    priority = max(range(4), key=lambda r: abs(3 * cal[r][3] - sum(cal[r][:3])))
    row = cal[priority]
    det = determinant(cal)
    leak = F(0)
    if det:
        # Only ratios of the positive numerator determinants matter.
        nums = []
        for col in range(4):
            z = determinant([r[:col] + [a] + r[col + 1 :] for a, r in zip(y, cal, strict=True)])
            nums.append(max(z if det > 0 else -z, 0))
        leak = F(5 * sum(nums[h] * (3 * row[h] - sum(row[:3])) for h in range(3)), k * sum(nums))
    lo, hi = map(F, p["request"]["numerical"]["after"])
    x = F(3 * (i + j - 10**12), 2 * 10**12)
    gap = F(i - j, 2 * 10**11)
    normalized = F((i - j) * 10**12, (i + j) * 10**12 - 2 * i * j)
    n = int(sum(y) == 8960)
    loc = 1 - 2 * (F(1, 4) - lo) / (hi - lo)
    cont = F(8 * (3 * row[3] - sum(row[:3]) - 2 * k), 3 * k)
    return [
        round(10000 * v)
        for v in (
            1,
            x,
            gap,
            normalized,
            n,
            loc,
            20 * (hi - lo) - 3,
            cont,
            leak,
            x * gap,
            x * n,
            x * leak,
            loc * gap,
            loc * leak,
            cont * gap,
        )
    ]


def refit(source):
    features = []
    labels_y = []
    for name in ("observable", "discordance"):
        for file in sorted((source / name).glob("*.jsonl.gz")):
            with (
                gzip.open(file) as raw,
                gzip.open(file.with_name(file.name.replace("jsonl", "verified"))) as audited,
            ):
                for a, b in zip(raw, audited, strict=True):
                    s = json.loads(b)
                    if not s["pending"]:
                        continue
                    f = alternative_features(json.loads(a)["plan"])
                    if f:
                        features.append(f)
                        labels_y.append(
                            s["outcomes"]["measure"]["correct"]
                            - s["outcomes"]["calibrate"]["correct"]
                        )
    x = np.array(features) / 10000
    y = np.array(labels_y)
    require(
        len(y) == model()["middle"]
        and sum(y != 0) == model()["exclusive"]
        and sum(y == 1) == model()["measure_only"],
        "training changed",
    )
    penalty = np.diag([0] + [1] * 14)
    linear = np.linalg.lstsq(
        np.vstack([x, np.sqrt(48) * penalty]), np.r_[y, np.zeros(15)], rcond=None
    )[0]
    z = x[y != 0]
    target = (y[y != 0] + 1) / 2

    def gradient(w):
        return z.T @ (expit(z @ w) - target) + 12 * (penalty @ w)

    solution = root(gradient, np.zeros(15), method="lm", options=dict(ftol=1e-13, xtol=1e-13))
    require(solution.success and np.max(abs(gradient(solution.x))) < 1e-8, "independent fit failed")
    errors = {}
    for name, b in (("conditional", solution.x), ("direct", linear)):
        errors[name] = float(np.max(abs(b - np.asarray(model()["coefficients"][name]) / 10**9)))
        require(errors[name] < 5.1e-10, "different coefficients")
    return errors


def replay(r, rng):
    indices = [int(rng.integers(k)) for k in (2, 3, 901, 4, 2, 51)]
    order = rng.permutation(4).tolist()
    require(indices == r["indices"] and order == r["order"], "changed scenario")
    i, b, h, j, side, u = indices
    n = (8192, 8960)[i]
    price = 1 + int(b == 2)
    t = 250 + (2 * side - 1) * (45 + u)
    mat = np.array(CFG["matrices"][j][1])[order]
    x = np.array([(900 - h) * (1000 - t), h * (1000 - t), 100 * (1000 - t), 1000 * t])
    q = (mat @ x) / 10**8

    def draw(num, k):
        y = rng.multinomial(num, q).tolist()
        cal = np.array([rng.multinomial(k // 4, c / 100) for c in mat.T]).T.tolist()
        return dict(y=y, cal=cal)

    require(draw(n, 20480 - n) == r["counts"], "changed initial draws")
    for pair in r["branches"]:
        c = draw(16384, 16384 // price)
        require(
            pair["increments"] == dict(measure=dict(y=c["y"]), calibrate=dict(cal=c["cal"])),
            "wrong future sample",
        )
    return F(t, 1000), price


def assignment(r):
    p = r["plan"]
    a = p["request"]["action"]
    if not r["branches"][0]["ends"]:
        require(not r["scores"] and set(r["actions"].values()) == {a}, "changed stop")
        return False, 0
    ticks = p["request"]["resolution_ticks"]
    error = max(abs(projected(p, k)[0] - ticks[k] / 10**12) for k in ACTIONS)
    require(
        a == ("measure" if ticks["measure"] >= ticks["calibrate"] else "calibrate"),
        "changed triage",
    )
    n = sum(r["counts"]["y"])
    k = bisect_right([4, 20, 40, 60, 80, 90], F(sum(ticks.values()), 2 * 10**10))
    b = OLD["model"]()["bins"][k]
    g = b["groups"][f"{n}_{a}"]
    action = a
    if 4 * (b["discordant"] + 1) >= b["n"] + 2 and g["measure"] != g["calibrate"]:
        action = max(g, key=g.get)
    expected = dict(
        measure="measure",
        calibrate="calibrate",
        triage=a,
        table=action,
        conditional=a,
        direct=a,
        guarded=a,
    )
    f = alternative_features(p)
    s = r["scores"]
    require(s["middle"] == (f is not None) and s["ticks"] == ticks, "wrong range")
    if f is not None:
        require(s["features"] == f, "wrong predictors")
        for name, beta_row in model()["coefficients"].items():
            score = int(np.dot(np.asarray(f, dtype=object), np.asarray(beta_row, dtype=object)))
            require(s["linear"][name] == score, "changed linear score")
            if score:
                expected[name] = "measure" if score > 0 else "calibrate"
        q = float(expit(s["linear"]["conditional"] / 10**13))
        require(abs(q - s["measure_ticks"] / 1e12) < 5.01e-13, "changed conditional forecast")
        confident = q >= 0.65 or q <= 0.35
        require(confident == s["confident"], "confidence mismatch")
        if confident:
            expected["guarded"] = expected["conditional"]
    require(r["actions"] == expected, "changed policies")
    return f is not None, error


def check(folder, source):
    rows, audit = read(folder)
    summary = json.loads((folder / "summary.json").read_bytes())
    require(
        summary["inputs"] == inputs() and not audit["failures"], "failed proof or changed protocol"
    )
    fit_errors = refit(source)
    price_groups = {"1": [], "2": []}
    conditional = {k: [] for k in ("direct", "triage", "table", "measure", "calibrate")}
    operational = {k: [] for k in ARMS[1:]}
    accuracy = {k: [] for k in ARMS}
    repeated = Counter()
    repeated_n = 0
    middle_n = 0
    probabilities = []
    totals = Counter()
    max_error = 0
    offset = 0
    for i, label in enumerate(labels()):
        rng = np.random.default_rng(np.random.SeedSequence(CFG["seed"], spawn_key=(i,)))
        with gzip.open(folder / (label + ".jsonl.gz")) as raw:
            for j, line in enumerate(raw):
                r = json.loads(line)
                theta, price = replay(r, rng)
                s = rows[offset]
                offset += 1
                require(
                    r["replica"] == s["replica"] == j
                    and r["actions"] == s["actions"]
                    and r["scores"] == s["scores"]
                    and s["pending"] == bool(r["branches"][0]["ends"])
                    and s["indices"] == r["indices"],
                    "unmatched record",
                )
                middle, error = assignment(r)
                require(s["price"] == price == r["plan"]["calibration_cost"], "bad price")
                max_error = max(max_error, error)
                stats = []
                for key in ("outcomes", "repeat"):
                    pair = {}
                    for a, o in s[key].items():
                        low, high = F(o["lower"]), F(o["upper"])
                        decision = (
                            "above"
                            if low > F(1, 4)
                            else "at_or_below"
                            if high <= F(1, 4)
                            else "inconclusive"
                        )
                        ok = int(decision == ("above" if theta > F(1, 4) else "at_or_below"))
                        require(
                            o["decision"] == decision
                            and ok == o["correct"]
                            and int(low <= theta <= high) == o["covered"],
                            "changed endpoint",
                        )
                        pair[a] = ok
                    stats.append(pair)
                scores = {name: stats[0][r["actions"][name]] for name in ARMS}
                totals.update(scores)

                if s["pending"]:
                    for key in operational:
                        operational[key].append(scores["conditional"] - scores[key])
                if middle:
                    middle_n += 1
                    if stats[1]["measure"] != stats[1]["calibrate"]:
                        repeated_n += 1
                        for key in ARMS:
                            repeated[key] += stats[1][r["actions"][key]]
                    if stats[0]["measure"] != stats[0]["calibrate"]:
                        probabilities.append(
                            (scores["measure"] - s["scores"]["measure_ticks"] / 10**12) ** 2
                        )
                        for key in ARMS:
                            accuracy[key].append(scores[key])
                        for key in conditional:
                            conditional[key].append(scores["conditional"] - scores[key])
                        price_groups[str(price)].append(scores["conditional"] - scores["triage"])
    errors = []

    def test(values, e, signed):
        n = len(values)
        if not n:
            require(e is None, "claim on empty cell")
            return
        k = values.count(1)
        require(e["n"] == n and e["estimate"] == sum(values) / n, "changed aggregate")
        if signed:
            losses = values.count(-1)
            require((k, losses) == (e["wins"], e["losses"]), "changed pair counts")
            lwr, upr = beta_bounds(k, losses, n, 20)
        else:
            require(k == e["events"], "changed events")
            tail = 0.05 / 80
            lwr = beta.ppf(tail, k, n - k + 1) if k else 0
            upr = beta.isf(tail, k + 1, n - k) if k < n else 1
        errors.extend([lwr - float(F(e["low"])), float(F(e["high"])) - upr])

    for group, values in (
        ("accuracy", accuracy),
        ("conditional", conditional),
        ("operational", operational),
        ("price", price_groups),
    ):
        for name, data in values.items():
            test(data, summary[group][name], group != "accuracy")
    target = summary["middle"]
    require(
        middle_n == target["n"]
        and len(probabilities) == target["first"]
        and repeated_n == target["second"]
        and dict(repeated) == target["repeat_hits"]
        and abs(np.mean(probabilities) - target["predictions"]["brier"]["conditional"]) < 1e-13,
        "wrong repeat counts or probability errors",
    )
    require(
        offset == audit["trials"] == 9000
        and len(errors) == 40
        and min(errors) >= -1e-14
        and max(errors) < 3.01e-10
        and max_error < 5e-10
        and all(totals[a] == summary["all"]["arms"][a]["correct"] for a in ARMS),
        "independent verification failed",
    )
    result = dict(
        matched=offset,
        middle=middle_n,
        exclusive=len(probabilities),
        intervals=len(errors) // 2,
        fit_errors=fit_errors,
        max_outward_difference=max(errors),
        max_forecast_difference=max_error,
        correct=totals,
    )
    save(folder / "crosscheck.json", result)
    print(result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
