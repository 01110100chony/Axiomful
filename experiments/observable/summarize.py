"""Estimate observability and test the frozen policies on verified cases."""

from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import runpy
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
D, CFG, require = A["D"], A["CFG"], A["require"]
U = runpy.run_path(str(HERE.parent / "transition/summarize.py"))
reward, direction, bracket, changes = (U[k] for k in ("reward", "direction", "bracket", "changes"))
FAMILY = CFG["family"]
BANDS = ("low", "middle", "high")
require(
    FAMILY == 2 + len(D["PAIRS"]) + len(BANDS) and CFG["family_error"] == U["CFG"]["family_error"],
    "bad design",
)


def effect(rows, a, b):
    c = Counter(reward(r, a) - reward(r, b) for r in rows)
    return U["paired"](c[1], c[-1], len(rows), FAMILY)


def difference(a, b):
    if not a or not b:
        return None
    return dict(
        estimate=a["estimate"] - b["estimate"],
        low=str(F(a["low"]) - F(b["high"])),
        high=str(F(a["high"]) - F(b["low"])),
    )


def describe(rows):
    best = sum(max(o["correct"] or 0 for o in r["outcomes"].values()) for r in rows)
    arms = {}
    for a in D["ARMS"]:
        answers = [r["outcomes"][r["actions"][a]] for r in rows]
        valid = [o for o in answers if o["decision"] != "failed"]
        correct = sum(o["correct"] for o in valid)
        arms[a] = dict(
            actions=dict(Counter(r["actions"][a] for r in rows)),
            correct=correct,
            regret=best - correct,
            inconclusive=sum(o["decision"] == "inconclusive" for o in valid),
            wrong=sum(o["wrong"] for o in valid),
            failed=len(rows) - len(valid),
            covered=sum(o["covered"] for o in valid),
            mean_width=fmean(o["width"] for o in valid) if valid else None,
        )
    spend = sum(r["budget"] for r in rows if r["pending"])
    return dict(
        n=len(rows),
        best_realized=best,
        arms=arms,
        total_spend=spend,
        mean_spend=spend / len(rows) if rows else None,
    )


def metrics(r):
    if not r["truth"]:
        return None
    truth = r["truth"]
    d = r["scores"]["diagnostic"]
    e = {}
    for name in ("leakage", "shift"):
        t = F(truth[name])
        a, b = map(F, d[name + "_bounds"])
        e[name] = F(d[name]) - t
        e[name + "_width"] = float(b - a)
        e[name + "_covered"] = a <= t <= b
    t = F(truth["shift"])
    e.update(
        zero=-t,
        residual=F(d["residual"]) - t,
        sign=d["sign"],
        singular=d["masses"] is None,
        wrong_sign=d["sign"] == "positive" and t <= 0 or d["sign"] == "negative" and t >= 0,
    )
    return e


def estimation(data):
    valid = [e for e in data if e]
    if not valid:
        return dict(n=len(data), valid=0)
    result = dict(
        n=len(data),
        valid=len(valid),
        singular=sum(e["singular"] for e in valid),
        signs=dict(Counter(e["sign"] for e in valid)),
        wrong_sign=sum(e["wrong_sign"] for e in valid),
    )
    for name in ("shift", "zero", "residual", "leakage"):
        errors = [float(e[name]) for e in valid]
        result[name] = dict(
            bias=fmean(errors),
            mae=fmean(map(abs, errors)),
            rmse=fmean(x * x for x in errors) ** 0.5,
            accurate=sum(abs(e[name]) <= F(CFG["tolerance"]) for e in valid),
        )
        if name in ("leakage", "shift"):
            result[name].update(
                covered=sum(e[name + "_covered"] for e in valid),
                width=fmean(e[name + "_width"] for e in valid),
            )
    return result


def accuracy(data, other):
    tol = F(CFG["tolerance"])
    c = Counter(int(abs(e["shift"]) <= tol) - int(abs(e[other]) <= tol) if e else 0 for e in data)
    return U["paired"](c[1], c[-1], len(data), FAMILY)


def band(r):
    d = F(r["scores"]["diagnostic"]["shift"])
    b = F(CFG["band"])
    return "low" if d < -b else "high" if d > b else "middle"


def summarize(rows, failures):
    cases = [r for r in rows if r["pending"]]
    data = [metrics(r) for r in rows]
    estimates = {"all": estimation(data)}
    for label, cond in (
        ("pending", lambda r: r["pending"]),
        ("stopped", lambda r: not r["pending"]),
    ):
        estimates[label] = estimation([e for e, r in zip(data, rows) if cond(r)])
    for name, _ in CFG["matrices"]:
        estimates[name] = estimation([e for e, r in zip(data, rows) if r["family"] == name])
    bands = {}
    for key in BANDS:
        part = [r for r in cases if band(r) == key]
        gain = effect(part, "measure", "calibrate")
        bands[key] = dict(
            effect=gain,
            advantage=direction(gain) if not failures else "unresolved",
            by_main={str(n): describe([r for r in part if r["main"] == n]) for n in CFG["main"]},
            **describe(part),
        )
    require(sum(v["n"] for v in bands.values()) == len(cases), "missing cases")
    comparisons = {a + "_vs_" + b: effect(cases, a, b) for a, b in D["PAIRS"]}
    promote = not failures and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if k == "augmented_vs_triage" else 0)
        for k, e in comparisons.items()
        if k.startswith("augmented_")
    )
    prediction = {}
    if cases and not failures:
        for arm in ("base", "augmented"):
            values = [
                (r["scores"].get(arm, 0) / 10**15, reward(r, "measure") - reward(r, "calibrate"))
                for r in cases
            ]
            prediction[arm] = dict(
                mean=fmean(a for a, b in values),
                mse=fmean((a - b) ** 2 for a, b in values),
                outside=sum(abs(a) > 1 for a, b in values),
            )
    return dict(
        inputs=D["inputs"](),
        failures=failures,
        estimates=estimates,
        accuracy={k: accuracy(data, k) for k in ("zero", "residual")},
        all=describe(rows),
        pending=describe(cases),
        bands=bands,
        prediction=prediction,
        low_minus_high=difference(bands["low"]["effect"], bands["high"]["effect"]),
        policies=comparisons,
        changes={a: changes(cases, "augmented", a) for a in ("base", "triage")},
        promote_augmented=bool(promote),
    )


def main(folder):
    rows, report = A["read"](folder)
    s = summarize(rows, report["failures"])
    A["save"](folder / "summary.json", s)
    print("pending", s["pending"]["n"], "recommend", s["promote_augmented"])
    for k, e in {**s["accuracy"], **s["policies"], "low_minus_high": s["low_minus_high"]}.items():
        if e:
            print(k, *[round(100 * float(F(e[z])), 3) for z in ("estimate", "low", "high")])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
