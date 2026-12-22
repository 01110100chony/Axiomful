"""Conditional action map, simultaneous paired gains and held-out ranking performance."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import runpy
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "archive.py"))
D, CFG, require = A["D"], A["CFG"], A["require"]
U = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
ARMS = D["ARMS"] + ("learned",)
require(
    CFG["family"] == len(D["groups"]()) + len(D["PAIRS"])
    and CFG["family_error"] == U["CFG"]["family_error"],
    "incorrect comparison family",
)


def reward(r, arm):
    return r["outcomes"][r["actions"][arm]]["correct"] or 0


def effect(rows, first, second):
    if not rows:
        return None
    differences = Counter(reward(r, first) - reward(r, second) for r in rows)
    wins, losses, n = differences[1], differences[-1], len(rows)
    low, high = U["difference_bounds"](wins, losses, n, CFG["family"])
    return dict(
        n=n, wins=wins, losses=losses, estimate=(wins - losses) / n, low=str(low), high=str(high)
    )


def direction(e):
    if e and F(e["low"]) > 0:
        return "measure"
    if e and F(e["high"]) < 0:
        return "calibrate"
    return "unresolved"


def describe(rows):
    best = sum(max(o["correct"] or 0 for o in r["outcomes"].values()) for r in rows)
    arms = {}
    for arm in ARMS:
        selected = [r["outcomes"][r["actions"][arm]] for r in rows]
        valid = [o for o in selected if o["decision"] != "failed"]
        correct = sum(o["correct"] for o in valid)
        arms[arm] = dict(
            actions=dict(Counter(r["actions"][arm] for r in rows)),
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


def shifts(cells):
    # Differences between conditional effects inherit simultaneous coverage by projection.
    out = {}

    def compare(axis, a, b):
        x, y = cells[a]["effect"], cells[b]["effect"]
        if not x or not y:
            return
        out[f"{axis}:{a}-{b}"] = dict(
            first=a,
            second=b,
            estimate=x["estimate"] - y["estimate"],
            low=str(F(x["low"]) - F(y["high"])),
            high=str(F(x["high"]) - F(y["low"])),
        )

    for j, band in product(range(2), D["BANDS"]):
        compare("ratio", f"2_{j}_{band}", f"0_{j}_{band}")
    for i, band in product(range(3), D["BANDS"]):
        compare("budget", f"{i}_1_{band}", f"{i}_0_{band}")
    for i, j in product(range(3), range(2)):
        compare("contrast", f"{i}_{j}_high", f"{i}_{j}_low")
    return out


def transitions(rows):
    report = {}
    for a, b in product(D["ACTIONS"], repeat=2):
        data = [
            reward(r, "learned") - reward(r, "triage")
            for r in rows
            if r["actions"]["triage"] == a and r["actions"]["learned"] == b
        ]
        report[a + "_to_" + b] = dict(n=len(data), wins=data.count(1), losses=data.count(-1))
    return report


def summarize(rows, failures):
    eligible = [r for r in rows if r["pending"]]
    cells = {}
    for group in D["groups"]():
        size, budget, band = group.split("_")
        n, k = CFG["sizes"][int(size)]
        part = [r for r in eligible if r["baseline"]["group"] == group]
        e = effect(part, "measure", "calibrate")
        cells[group] = dict(
            main=n,
            calibration=k,
            budget=CFG["budgets"][int(budget)],
            contrast=band,
            effect=e,
            advantage=direction(e) if not failures else "unresolved",
            **describe(part),
        )
    require(sum(c["n"] for c in cells.values()) == len(eligible), "wrong number of pending cases")
    pairs = {a + "_vs_" + b: effect(eligible, a, b) for a, b in D["PAIRS"]}
    promote = not failures and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if key == "learned_vs_triage" else 0)
        for key, e in pairs.items()
        if key.startswith("learned_")
    )
    return dict(
        all=describe(rows),
        pending=describe(eligible),
        strata=cells,
        comparisons=pairs,
        moderators=shifts(cells),
        transitions=transitions(eligible),
        failures=failures,
        promote_learned=promote,
    )


def analyze(root):
    model = A["bound_model"](root / "validation", root / "development")
    rows, audit = A["read"](root / "validation", "validation", model)
    summary = summarize(rows, audit["failures"])
    summary["inputs"] = D["inputs"](model)
    splits = {}
    for name, _, _ in CFG["validation"]["responses"]:
        part = [r for r in rows if r["response"] == name]
        pending = [r for r in part if r["pending"]]
        splits[name] = dict(
            total=len(part),
            pending=describe(pending),
            strata=dict(Counter(r["baseline"]["group"] for r in pending)),
            transitions=transitions(pending),
        )
    A["save"](root / "summary.json", summary)
    A["save"](root / "responses.json", splits)
    print("Pending", summary["pending"]["n"], "promote", summary["promote_learned"])
    for key, e in [(g, c["effect"]) for g, c in summary["strata"].items()] + list(
        summary["comparisons"].items()
    ):
        if e:
            print(
                key,
                e["n"],
                e["wins"],
                e["losses"],
                *[round(100 * float(F(e[x])), 3) for x in ("estimate", "low", "high")],
            )


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))
