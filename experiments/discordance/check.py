"""Independent stream, table, endpoint classification and interval checks."""

from collections import Counter, defaultdict
from fractions import Fraction as F
from bisect import bisect_right
import gzip
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta

from axiom_portable.verify import require
from experiments.observable.check import validate
from experiments.transition.check import beta_bounds
from .audit import read, save
from .design import CFG, OLD, ARMS, PAIRS, labels, inputs, model


def index(p):
    ticks = p["request"]["resolution_ticks"]
    mean = F(ticks["measure"] + ticks["calibrate"], 2 * 10**10)
    return bisect_right([4, 20, 40, 60, 80, 90], mean)


def historical(source):
    counts = defaultdict(Counter)
    for file in sorted(source.glob("*.jsonl.gz")):
        with (
            gzip.open(file) as raw,
            gzip.open(file.with_name(file.name.replace("jsonl", "verified"))) as audited,
        ):
            for a, b in zip(raw, audited, strict=True):
                s = json.loads(b)
                if s["pending"]:
                    p = json.loads(a)["plan"]
                    k = index(p)
                    z = s["outcomes"]["measure"]["correct"] - s["outcomes"]["calibrate"]["correct"]
                    counts[k][z] += 1
                    counts[k, s["main"], s["actions"]["triage"]][z] += 1
    for k, b in enumerate(model()["bins"]):
        require(
            (counts[k].total(), counts[k][1] + counts[k][-1]) == (b["n"], b["discordant"]),
            "different training frequency",
        )
        for key, v in b["groups"].items():
            n, a = key.split("_")
            g = counts[k, int(n), a]
            require((g[1], g[-1]) == (v["measure"], v["calibrate"]), "different training winner")
    return counts


def replay(r, rng):
    idx = [int(rng.integers(k)) for k in (2, 901, 4, 2, 7)]
    order = rng.permutation(4).tolist()
    require(r["indices"] == idx and r["order"] == order, "changed design draw")
    i, h, j, side, m = idx
    n = (8192, 8960)[i]
    mat = np.array(CFG["matrices"][j][1])[order]
    t = 250 + (2 * side - 1) * (30 + 15 * m)
    x = np.array([(900 - h) * (1000 - t), h * (1000 - t), 100 * (1000 - t), 1000 * t])
    q = (mat @ x) / 10**8

    def draw(num, k):
        y = rng.multinomial(num, q).tolist()
        cal = np.array([rng.multinomial(k // 4, c / 100) for c in mat.T]).T.tolist()
        return dict(y=y, cal=cal)

    require(draw(n, 20480 - n) == r["counts"], "changed baseline")
    for pair in r["branches"]:
        c = draw(16384, 16384)
        require(
            pair["increments"] == dict(measure=dict(y=c["y"]), calibrate=dict(cal=c["cal"])),
            "changed future block",
        )
    return F(t, 1000)


def assignment(r, counts):
    p = r["plan"]
    a = p["request"]["action"]
    if not r["branches"][0]["ends"]:
        require(set(r["actions"].values()) == {a} and not r["scores"], "altered stop")
        return None, 0
    prior = r["scores"]["prior"]
    prior_actions = OLD["allocation"](p)[1]
    err = validate(dict(r, ends=r["branches"][0]["ends"], scores=prior, actions=prior_actions))[0]
    n = sum(r["counts"]["y"])
    k = index(p)
    b = counts[k]
    g = counts[k, n, a]
    prob = F(1 + b.total() - b[0], 2 + b.total())
    win = F(g[1] + 1, g[1] + g[-1] + 2)
    choice = a if g[1] == g[-1] else "measure" if g[1] > g[-1] else "calibrate"
    high = 4 * prob >= 1
    risk = "high" if high else "low"
    expected = dict(
        triage=a,
        measure="measure",
        calibrate="calibrate",
        unrestricted=choice,
        gated=choice if high else a,
        augmented=prior_actions["augmented"],
    )
    f = r["scores"]["forecast"]
    require(
        expected == r["actions"]
        and k == f["bin"]
        and risk == f["risk"]
        and F(f["discordance"]) == prob
        and F(f["measure_given_discordance"]) == win
        and F(f["expected_gain"]) == prob * (win - (1 - win))
        and p["request"]["resolution_ticks"] == r["scores"]["ticks"],
        "changed selector",
    )
    return risk, err


def check(folder, source):
    rows, audit = read(folder)
    summary = json.loads((folder / "summary.json").read_bytes())
    require(
        summary["inputs"] == inputs() and not audit["failures"], "failed proof or changed protocol"
    )
    training = historical(source)
    groups = defaultdict(list)
    policy = defaultdict(list)
    accuracy = defaultdict(list)
    totals = Counter()
    max_error = 0
    offset = 0
    for i, label in enumerate(labels()):
        rng = np.random.default_rng(np.random.SeedSequence(CFG["seed"], spawn_key=(i,)))
        with gzip.open(folder / (label + ".jsonl.gz")) as raw:
            for j, line in enumerate(raw):
                r = json.loads(line)
                theta = replay(r, rng)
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
                risk, error = assignment(r, training)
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
                if risk:
                    x, y = [p["measure"] - p["calibrate"] for p in stats]
                    for k in ("all", risk):
                        groups[k].append((x, y))
                    for a, b in PAIRS:
                        policy[a + "_vs_" + b].append(scores[a] - scores[b])
                    if x:
                        for name in ("triage", "gated"):
                            accuracy[name].append(scores[name])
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
            lwr, upr = beta_bounds(k, losses, n, 17)
        else:
            require(k == e["events"], "changed events")
            tail = 0.05 / 68
            lwr = beta.ppf(tail, k, n - k + 1) if k else 0
            upr = beta.isf(tail, k + 1, n - k) if k < n else 1
        errors.extend([lwr - float(F(e["low"])), float(F(e["high"])) - upr])

    for name, xy in groups.items():
        g = summary["groups"][name]
        test([int(x != 0) for x, y in xy], g["rate"], False)
        test([x * y for x, y in xy], g["reproducible"], True)
        require(
            sum((x - y) ** 2 for x, y in xy) / (2 * len(xy)) == g["noise"],
            "wrong replicate variance",
        )
        if name != "all":
            test([x for x, y in xy], summary["effects"][name], True)
    for k, v in policy.items():
        test(v, summary["policy"][k], True)
    for k, v in accuracy.items():
        test(v, summary["accuracy"][k], False)
    for k, e in summary["high_minus_low"].items():
        hi, lo = [summary["groups"][tag][k] for tag in ("high", "low")]
        require(
            F(e["low"]) == F(hi["low"]) - F(lo["high"])
            and F(e["high"]) == F(hi["high"]) - F(lo["low"]),
            "wrong contrast",
        )
    require(
        offset == audit["trials"] == 7200
        and len(errors) == 34
        and min(errors) >= -1e-14
        and max(errors) < 3.01e-10
        and max_error < 5e-10
        and all(totals[a] == summary["all"]["arms"][a]["correct"] for a in ARMS),
        "independent verification failed",
    )
    result = dict(
        matched=offset,
        paired_repeats=len(groups["all"]),
        intervals=len(errors) // 2,
        max_outward_difference=max(errors),
        max_forecast_difference=max_error,
        correct=totals,
    )
    save(folder / "crosscheck.json", result)
    print(result)


if __name__ == "__main__":
    check(Path(sys.argv[1]), Path(sys.argv[2]))
