"""Paired inference, repeatability and diagnostic scores from the verified archive."""

from collections import Counter
from fractions import Fraction as F
from pathlib import Path
from statistics import fmean, stdev
import runpy
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
D, CFG, require = A["D"], A["CFG"], A["require"]
U = runpy.run_path(str(HERE.parent / "transition/summarize.py"))
ARMS = D["ARMS"]
MC = ("short", "long", "guarded")
K = CFG["family"]


def reward(r, arm, key="outcomes"):
    return r[key][r["actions"][arm]]["correct"] or 0


def delta(r, key="outcomes"):
    return sum(reward(r, a, key) for a in D["ACTIONS"]) - 2 * reward(r, "triage", key)


def switched(r, name):
    return r["actions"][name] != r["actions"]["triage"]


def counts(r, name, j=0):
    bank = r["scores"]["banks"][j]
    if not bank:
        return None
    cells = bank["short" if name == "short" else "long"]
    pos = 1 + D["ACTIONS"].index(r["actions"]["triage"])
    return cells[3 - pos], cells[pos]


def unstable(r, name):
    v = counts(r, name, 1)
    change = False if v is None else (D["guard"](*v) if name == "guarded" else v[0] > v[1])
    return change != switched(r, name)


def effect(rows, a, b):
    d = Counter(reward(r, a) - reward(r, b) for r in rows)
    return U["paired"](d[1], d[-1], len(rows), K)


def describe(rows):
    arms = {}
    for name in ARMS:
        ans = [r["outcomes"][r["actions"][name]] for r in rows]
        arms[name] = dict(
            correct=sum(o["correct"] or 0 for o in ans),
            wrong=sum(o["decision"] in ("above", "at_or_below") and not o["correct"] for o in ans),
            covered=sum(o["covered"] or 0 for o in ans),
            measure=sum(r["actions"][name] == "measure" for r in rows),
            switches=sum(switched(r, name) for r in rows),
            net_repeat=sum(reward(r, name, "repeat") - reward(r, "triage", "repeat") for r in rows),
        )
    return dict(
        n=len(rows),
        arms=arms,
        loss=sum(delta(r) == 1 for r in rows),
        win=sum(delta(r) == -1 for r in rows),
        both=sum(all(o["correct"] for o in r["outcomes"].values()) for r in rows if r["pending"]),
    )


def auc(pairs):
    hist = {}
    for q, y in pairs:
        hist.setdefault(q, [0, 0])[y] += 1
    n = a = twice = 0
    for q, (neg, pos) in sorted(hist.items()):
        twice += pos * (2 * n + neg)
        a += pos
        n += neg
    return twice / (2 * n * a) if n * a else None


def calibration(rows, key):
    if not rows:
        return {}
    truth = [int(delta(r, key) == 1) for r in rows]
    ans = {"observed": fmean(truth), "n": len(rows)}
    for name in ("raw", "short", "long"):
        if name == "raw":
            prob = [r["scores"]["raw"] / D["S"] for r in rows]
        else:
            prob = [counts(r, name)[0] / CFG["worlds" if name == "long" else "short"] for r in rows]
        err = [(q - y) ** 2 for q, y in zip(prob, truth, strict=True)]
        if name == "raw":
            ref = err
        change = [a - b for a, b in zip(err, ref, strict=True)]
        ans[name] = dict(
            mean=fmean(prob),
            brier=fmean(err),
            auc=auc(zip(prob, truth, strict=True)),
            paired_brier_change=fmean(change),
            se=stdev(change) / len(rows) ** 0.5 if len(rows) > 1 else None,
        )
    return ans


def summarize(rows, meta):
    pending = [r for r in rows if r["pending"]]
    gate = [r for r in pending if r["scores"]["banks"]]
    complete = [r for r in gate if r["scores"]["banks"][0]]
    primary = {a: effect(pending, "guarded", a) for a in ARMS[1:]}
    extra = {a: effect(pending, a, "triage") for a in MC[:2]}
    inside = {a: effect(gate, a, "triage") for a in MC}
    stability = {}
    for name in MC:
        n = len(gate)
        k = sum(unstable(r, name) for r in gate)
        changes = [r for r in gate if switched(r, name)]
        stability[name] = dict(
            disagree=k,
            n=n,
            interval=list(map(str, U["interval"](k, n, K))) if name != "guarded" else None,
            both_switch=sum(not unstable(r, name) for r in changes),
            switched=describe(changes),
        )
    require(len(primary) + len(extra) + len(inside) + 2 == K, "multiplicity mismatch")
    passed = not meta["failures"] and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if a == "triage" else 0)
        for a, e in primary.items()
    )
    strata = {
        field: {
            str(v): describe([r for r in gate if r[field] == v])
            for v in sorted({r[field] for r in gate}, key=str)
        }
        for field in ("price", "budget", "family")
    }
    return dict(
        family=K,
        tests_passed=passed,
        failures=meta["failures"],
        all_subjects=describe(rows),
        pending=describe(pending),
        gated=describe(gate),
        primary=primary,
        extra=extra,
        inside=inside,
        stability=stability,
        incomplete=[sum(r["scores"]["banks"][j] is None for r in gate) for j in range(2)],
        infeasible=[
            sum(r["scores"]["banks"][j]["infeasible"] for r in gate if r["scores"]["banks"][j])
            for j in range(2)
        ],
        prediction=calibration(complete, "outcomes"),
        repeat_prediction=calibration(complete, "repeat"),
        recurrence=[
            [sum(delta(r) == i and delta(r, "repeat") == j for r in gate) for j in (-1, 0, 1)]
            for i in (-1, 0, 1)
        ],
        strata=strata,
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = summarize(*A["read"](folder))
    A["save"](folder / "summary.json", result)
    print(result["primary"]["triage"], result["tests_passed"])
