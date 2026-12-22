"""One independent unit per baseline, separate price contrasts and simultaneous bounds."""

from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import runpy
from statistics import fmean, stdev
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
D, require, CFG = A["D"], A["require"], A["CFG"]
paired = runpy.run_path(str(HERE.parent / "transition/summarize.py"))["paired"]
P, ARMS = D["PRICES"], D["ARMS"]
MAIN = ARMS[0]
K = CFG["family"]
require(K == len(P) * (len(ARMS) + 2) + len(list(combinations(P, 2))) == 33, "wrong family")


def choice(r, p, a):
    return r["choices"][p]["actions"][a]


def outcome(r, p, a, j=0):
    key = choice(r, p, a)
    return r["pairs"][j][(p if key == "calibrate" else key) if r["pending"] else "stop"]


def reward(r, p, a, j=0):
    return outcome(r, p, a, j)["correct"] or 0


def sign(r, p, j=0):
    return reward(r, p, "measure", j) - reward(r, p, "calibrate", j)


def diff(rows, p, a, b, other=None, j=0):
    return Counter(reward(r, p, a, j) - reward(r, other or p, b, j) for r in rows)


def effect(rows, p, a, b, other=None):
    v = diff(rows, p, a, b, other)
    return paired(v[1], v[-1], len(rows), K)


def rates(rows, p):
    result = {}
    for a in ARMS:
        o = [outcome(r, p, a) for r in rows]
        valid = [u for u in o if u["decision"] != "failed"]
        result[a] = dict(
            correct=sum(t["correct"] for t in valid),
            wrong=sum(t["wrong"] for t in valid),
            covered=sum(t["covered"] for t in valid),
            failed=len(o) - len(valid),
            inconclusive=sum(t["decision"] == "inconclusive" for t in valid),
            width=fmean(t["width"] for t in valid) if valid else None,
            actions=dict(Counter(choice(r, p, a) for r in rows)),
        )
    return result


def auc(pairs):
    bins = {}
    for q, y in pairs:
        bins.setdefault(q, [0, 0])[y] += 1
    scores = m = c = 0
    for q, (negative, positive) in sorted(bins.items()):
        scores += positive * (2 * c + negative)
        m += positive
        c += negative
    return scores / (2 * m * c) if m * c else None


def observed(rows, p, j=0):
    ex = [r for r in rows if sign(r, p, j)]
    return dict(
        n=len(rows),
        exclusive=len(ex),
        measure_only=sum(sign(r, p, j) > 0 for r in ex),
        hits={a: sum(reward(r, p, a, j) for r in ex) for a in ARMS},
    )


def forecasts(rows, p, j=0):
    ex = [r for r in rows if sign(r, p, j)]
    q = observed(rows, p, j)
    losses = {}
    preds = {}
    for a in ARMS[:-2]:
        pairs = [(r["choices"][p]["probabilities"][a] / 10**12, int(sign(r, p, j) > 0)) for r in ex]
        losses[a] = [(v - y) ** 2 for v, y in pairs]
        if pairs:
            bias = fmean(v - y for v, y in pairs)
            preds[a] = dict(
                mean=fmean(v for v, y in pairs), bias=bias, brier=fmean(losses[a]), auc=auc(pairs)
            )
    for a, t in preds.items():
        delta = [x - y for x, y in zip(losses[MAIN], losses[a], strict=True)]
        t.update(
            candidate_minus_brier=fmean(delta),
            paired_se=stdev(delta) / len(delta) ** 0.5 if len(delta) > 1 else None,
        )
    return dict(q, models=preds)


def compare(rows, p, a):
    selected = [r for r in rows if choice(r, p, MAIN) != choice(r, p, a)]
    counts = [diff(selected, p, MAIN, a, j=j) for j in (0, 1)]
    return dict(
        changes=len(selected),
        to_measure=sum(choice(r, p, MAIN) == "measure" for r in selected),
        pairs=[dict(wins=v[1], losses=v[-1], ties=v[0]) for v in counts],
    )


def price_summary(rows, pending, common, p):
    middle = [r for r in pending if r["choices"][p]["middle"]]
    ex = [r for r in middle if sign(r, p)]
    ops = {a: effect(pending, p, MAIN, a) for a in ARMS[1:]}
    cond = {a: effect(ex, p, MAIN, a) for a in ("price", "triage")}
    if ex:
        for key in ("wins", "losses"):
            require(ops["triage"][key] == cond["triage"][key], "gain outside middle")
    return dict(
        all=rates(rows, p),
        pending=observed(pending, p),
        repeat=observed(pending, p, 1),
        middle=forecasts(middle, p),
        middle_repeat=forecasts(middle, p, 1),
        common=forecasts(common, p),
        families={
            k: observed([r for r in pending if r["family"] == k], p) for k, m in CFG["matrices"]
        },
        switches={a: compare(pending, p, a) for a in ARMS[1:]},
        operational=ops,
        conditional=cond,
        measure_vs_calibrate=effect(pending, p, "measure", "calibrate"),
    )


def average(effects):
    if not all(effects):
        return None
    n = effects[0]["n"]
    require(all(e["n"] == n for e in effects), "different populations")
    return dict(
        n=n,
        estimate=sum(e["wins"] - e["losses"] for e in effects) / (len(effects) * n),
        **{k: str(sum(F(e[k]) for e in effects) / len(effects)) for k in ("low", "high")},
    )


def summarize(rows, failures):
    pending = [r for r in rows if r["pending"]]
    common = [r for r in pending if all(r["choices"][p]["middle"] for p in P)]
    prices = {p: price_summary(rows, pending, common, p) for p in P}
    across = {
        f"{a} vs {b}": effect(pending, a, "calibrate", "calibrate", b)
        for a, b in combinations(P, 2)
    }
    mix = {a: average([prices[p]["operational"][a] for p in P]) for a in ARMS[1:]}
    adopt = not failures and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if a == "triage" else 0) for a, e in mix.items()
    )
    paths = {
        a: dict(Counter("".join(choice(r, p, a)[0] for p in P) for r in pending)) for a in ARMS
    }
    return dict(
        inputs=D["inputs"](),
        n=len(rows),
        pending=len(pending),
        common_middle=len(common),
        spend_each_policy_at_each_price=D["B"] * len(pending),
        prices=prices,
        calibration_gain=across,
        mixture=mix,
        paths=paths,
        failures=failures,
        adopt=bool(adopt),
    )


def display(e):
    return [round(100 * float(F(e[k])), 4) for k in ("estimate", "low", "high")] if e else None


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows, audit = A["read"](folder)
    require(not audit["failures"], "failed proofs")
    s = summarize(rows, 0)
    A["save"](folder / "summary.json", s)
    print(s["n"], s["pending"], s["common_middle"], s["adopt"])
    for k, v in s["mixture"].items():
        print(k, display(v))
    for k, v in s["calibration_gain"].items():
        print(k, display(v))
