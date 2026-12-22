"""Descriptive diagnostics of class imbalance, confidence and policy switches."""

from collections import Counter
from pathlib import Path
import runpy
from statistics import fmean
import sys

U = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
A, D = U["A"], U["D"]


def auc(part):
    """Ties contribute half a pair."""
    ranks = {}
    below = positive = twice = 0
    for r in part:
        ranks.setdefault(r["scores"]["measure_ticks"], [0, 0])[int(U["sign"](r) > 0)] += 1
    for score in sorted(ranks):
        c, m = ranks[score]
        twice += m * (2 * below + c)
        below += c
        positive += m
    return twice / (2 * positive * below) if positive * below else None


def confusion(part, a):
    m = [r for r in part if U["sign"](r) > 0]
    c = [r for r in part if U["sign"](r) < 0]
    rm = sum(r["actions"][a] == "measure" for r in m) / len(m) if m else None
    rc = sum(r["actions"][a] == "calibrate" for r in c) / len(c) if c else None
    return dict(
        recall_measure=rm, recall_calibrate=rc, balanced_accuracy=(rm + rc) / 2 if m and c else None
    )


def switched(part, control):
    changes = [r for r in part if r["actions"]["conditional"] != r["actions"][control]]

    def count(key):
        v = Counter(
            r[key][r["actions"]["conditional"]]["correct"]
            - r[key][r["actions"][control]]["correct"]
            for r in changes
        )
        return dict(wins=v[1], losses=v[-1], ties=v[0])

    return dict(n=len(changes), first=count("outcomes"), repeat=count("repeat"))


def error_components(predictions, labels):
    """Empirical mean-level error and residual spread. No model is refitted."""
    residuals = [q - y for q, y in zip(predictions, labels, strict=True)]
    if not residuals:
        return None
    bias = fmean(residuals)
    centered = fmean((r - bias) ** 2 for r in residuals)
    return dict(mean=fmean(predictions), bias=bias, centered=centered, brier=bias**2 + centered)


def probability_errors(cases):
    raw, fitted, labels = [], [], []
    for r in cases:
        m, c = (r["scores"]["ticks"][a] for a in D["ACTIONS"])
        raw.append(m * (10**12 - c) / (10**12 * (m + c) - 2 * m * c))
        fitted.append(float(U["qhat"](r)))
        labels.append(int(U["sign"](r) > 0))
    return dict(conditional=error_components(fitted, labels), raw=error_components(raw, labels))


def describe(part):
    cases = [r for r in part if U["sign"](r)]
    n = len(cases)
    hit = sum(U["reward"](r, "conditional") for r in cases)
    p = sum(U["sign"](r) > 0 for r in cases)
    return dict(
        n=len(part),
        discordant=n,
        measure_only=p,
        calibrate_only=n - p,
        conditional_hits=hit,
        majority_hindsight=max(p, n - p),
        auc=auc(cases),
        probability_errors=probability_errors(cases),
        confusion={a: confusion(cases, a) for a in D["ARMS"]},
        switches={k: switched(part, k) for k in ("direct", "guarded", "triage", "table")},
    )


def analyze(rows):
    mid = [r for r in rows if r["pending"] and r["scores"]["middle"]]
    results = dict(all=describe(mid))
    for field, values in (("price", (1, 2)), ("family", [k for k, m in D["CFG"]["matrices"]])):
        for value in values:
            results[f"{field}_{value}"] = describe([s for s in mid if s[field] == value])
    for key in ("measure", "calibrate"):
        results["predict_" + key] = describe([s for s in mid if s["actions"]["conditional"] == key])
    return results


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows, audit = A["read"](root)
    A["require"](not audit["failures"], "failed proof")
    results = analyze(rows)
    A["save"](root / "diagnostics.json", results)
    for k, v in results.items():
        print(k, v["n"], v["discordant"], v["conditional_hits"], v["auc"])
