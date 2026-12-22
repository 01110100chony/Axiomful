"""Map supported signs on the sampled grid without fitting a crossing."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import runpy
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
D, CFG, require = A["D"], A["CFG"], A["require"]
U = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
FAMILY = CFG["family"]
require(
    FAMILY == len(CFG["main"]) * len(D["PANELS"]) + len(D["PAIRS"])
    and CFG["family_error"] == U["CFG"]["family_error"],
    "bad family",
)
require(CFG["main"] == sorted(set(CFG["main"])), "unordered grid")


def interval(k, n, family=FAMILY):
    if n == 0:
        return F(0), F(1)
    lower = U["lower_cp"]
    return lower(k, n, family), 1 - lower(n - k, n, family)


def paired(wins, losses, n, family=FAMILY):
    require(0 <= wins and 0 <= losses and wins + losses <= n, "impossible pair")
    if not n:
        return None
    d = wins + losses
    p = interval(d, n, family)
    q = interval(wins, d, family)
    corners = [a * (2 * b - 1) for a, b in product(p, q)]
    return dict(
        n=n,
        wins=wins,
        losses=losses,
        estimate=(wins - losses) / n,
        low=str(min(corners)),
        high=str(max(corners)),
        discordance=list(map(str, p)),
        conditional_win=list(map(str, q)),
    )


def reward(r, arm):
    return r["outcomes"][r["actions"][arm]]["correct"] or 0


def effect(rows, a, b):
    differences = Counter(reward(r, a) - reward(r, b) for r in rows)
    return paired(differences[1], differences[-1], len(rows))


def direction(e):
    if e and F(e["low"]) > 0:
        return "measure"
    if e and F(e["high"]) < 0:
        return "calibrate"
    return "unresolved"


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
    spend = D["B"] * sum(r["pending"] for r in rows)
    return dict(
        n=len(rows),
        best_realized=best,
        arms=arms,
        total_spend=spend,
        mean_spend=spend / len(rows) if rows else None,
    )


def bracket(groups):
    m = [g["ratio"] for g in groups if g["advantage"] == "measure"]
    c = [g["ratio"] for g in groups if g["advantage"] == "calibrate"]
    left = m[-1] if m else None
    right = c[0] if c else None
    status = "missing_side" if not (m and c) else "reversal" if F(left) >= F(right) else "ordered"
    return dict(
        status=status,
        last_measure=left,
        first_calibrate=right,
        unresolved=[g["ratio"] for g in groups if g["advantage"] == "unresolved"],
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
        effect=e,
        advantage=direction(e) if not failures else "unresolved",
        **describe(pending),
    )


def changes(rows, a, b):
    result = {}
    for x, y in product(D["ACTIONS"], repeat=2):
        part = [
            reward(r, a) - reward(r, b)
            for r in rows
            if r["actions"][b] == x and r["actions"][a] == y
        ]
        result[x + "_to_" + y] = dict(n=len(part), wins=part.count(1), losses=part.count(-1))
    return result


def summarize(rows, failures):
    cases = [r for r in rows if r["pending"]]
    panels = {}
    for which in D["PANELS"]:
        panel = [r for r in rows if which == "pooled" or r["geometry"] == which]
        groups = [group([r for r in panel if r["main"] == n], n, failures) for n in CFG["main"]]
        require(sum(g["total"] for g in groups) == len(panel), "lost design")
        panels[which] = dict(groups=groups, bracket=bracket(groups))
    require(
        sum(g["n"] for g in panels["pooled"]["groups"])
        == len(cases)
        == sum(g["n"] for k in CFG["geometries"] for g in panels[k]["groups"]),
        "lost cases",
    )
    shifts = {}
    for x, y in zip(panels["tilted"]["groups"], panels["flat"]["groups"], strict=True):
        a, b = x["effect"], y["effect"]
        shifts[x["ratio"]] = (
            dict(
                estimate=a["estimate"] - b["estimate"],
                low=str(F(a["low"]) - F(b["high"])),
                high=str(F(a["high"]) - F(b["low"])),
            )
            if a and b
            else None
        )
    comparisons = {a + "_vs_" + b: effect(cases, a, b) for a, b in D["PAIRS"]}
    promote = not failures and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if k == "full_vs_triage" else 0)
        for k, e in comparisons.items()
        if k.startswith("full_")
    )
    return dict(
        inputs=D["inputs"](),
        all=describe(rows),
        pending=describe(cases),
        panels=panels,
        tilted_minus_flat=shifts,
        comparisons=comparisons,
        changes_from={a: changes(cases, "full", a) for a in ("triage", "row")},
        singular=sum(r["scores"]["determinant"] == 0 for r in cases),
        failures=failures,
        promote_full=promote,
    )


def main(folder):
    rows, report = A["read"](folder)
    s = summarize(rows, report["failures"])
    A["save"](folder / "summary.json", s)
    detail = {}
    for name, _, _ in CFG["matrices"]:
        for geometry in CFG["geometries"]:
            part = [r for r in rows if r["family"] == name and r["geometry"] == geometry]
            detail[name + "_" + geometry] = dict(
                total=len(part), pending=describe([r for r in part if r["pending"]])
            )
    A["save"](folder / "families.json", detail)
    print("pending", s["pending"]["n"], "recommend", s["promote_full"])
    for key, panel in s["panels"].items():
        print(key, panel["bracket"])
    for key, e in s["comparisons"].items():
        if e:
            print(
                key,
                e["wins"],
                e["losses"],
                *[round(100 * float(F(e[x])), 3) for x in ("estimate", "low", "high")],
            )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
