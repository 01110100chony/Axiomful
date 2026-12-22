"""Map supported signs on the sampled grid without fitting a crossing."""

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
MIX = list(CFG["mixtures"])
CENTER = 8192
require(
    FAMILY == len(MIX) * (len(CFG["main"]) * len(CFG["budgets"]) + 1) + len(D["PAIRS"])
    and CFG["family_error"] == U["CFG"]["family_error"]
    and CFG["main"] == sorted(set(CFG["main"]))
    and CENTER in CFG["main"],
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


def group(rows, n, failures):
    k = CFG["total"] - n
    pending = [r for r in rows if r["pending"]]
    e = effect(pending, "measure", "calibrate")
    return dict(
        main=n,
        calibration=k,
        ratio=str(F(n, k)),
        total=len(rows),
        unconditional=describe(rows),
        effect=e,
        advantage=direction(e) if not failures else "unresolved",
        **describe(pending),
    )


def summarize(rows, failures):
    cases = [r for r in rows if r["pending"]]
    panels = {}
    center = {}
    for mix in MIX:
        sub = [r for r in rows if r["mixture"] == mix]
        center[mix] = group([r for r in sub if r["main"] == CENTER], CENTER, failures)
        for b in CFG["budgets"]:
            groups = [
                group([r for r in sub if r["main"] == n and r["budget"] == b], n, failures)
                for n in CFG["main"]
            ]
            panels[f"{mix}_{b}"] = dict(groups=groups, bracket=bracket(groups))
    groups = [g for panel in panels.values() for g in panel["groups"]]
    require(
        sum(g["n"] for g in groups) == len(cases) and sum(g["total"] for g in groups) == len(rows),
        "incomplete grid",
    )
    shifts = {}
    for b in CFG["budgets"]:
        for i, n in enumerate(CFG["main"]):
            effects = {m: panels[f"{m}_{b}"]["groups"][i]["effect"] for m in MIX}
            shifts[f"{n}_{b}"] = {
                f"{a}_minus_{c}": difference(effects[a], effects[c])
                for a, c in (("low", "high"), ("low", "equal"), ("equal", "high"))
            }
    comparisons = {a + "_vs_" + b: effect(cases, a, b) for a, b in D["PAIRS"]}
    promote = not failures and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if k == "weighted_vs_triage" else 0)
        for k, e in comparisons.items()
        if k.startswith("weighted_")
    )
    return dict(
        inputs=D["inputs"](),
        all=describe(rows),
        pending=describe(cases),
        primary=difference(center["low"]["effect"], center["high"]["effect"]),
        center=center,
        panels=panels,
        shifts=shifts,
        comparisons=comparisons,
        changes_from={a: changes(cases, "weighted", a) for a in D["ARMS"][1:]},
        singular=sum(r["scores"]["determinant"] == 0 for r in cases),
        failures=failures,
        promote_weighted=bool(promote),
    )


def main(folder):
    rows, report = A["read"](folder)
    s = summarize(rows, report["failures"])
    A["save"](folder / "summary.json", s)
    detail = {}
    for name, _ in CFG["matrices"]:
        for mix in MIX:
            part = [r for r in rows if r["family"] == name and r["mixture"] == mix]
            detail[name + "_" + mix] = dict(
                all=describe(part), pending=describe([r for r in part if r["pending"]])
            )
    A["save"](folder / "families.json", detail)
    print("pending", s["pending"]["n"], "recommend", s["promote_weighted"])
    for key, e in dict(primary=s["primary"], **s["comparisons"]).items():
        if e:
            print(key, *[round(100 * float(F(e[x])), 3) for x in ("estimate", "low", "high")])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
