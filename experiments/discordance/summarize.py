"""Distinguish observed discordance and repeatable advantage in audited pairs."""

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
reward, changes = U["reward"], U["changes"]
FAMILY = CFG["family"]
require(
    FAMILY == len(D["PAIRS"]) + 10 and CFG["family_error"] == U["CFG"]["family_error"], "bad family"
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


def probability(k, n):
    require(0 <= k <= n, "bad count")
    if not n:
        return None
    lo, hi = U["interval"](k, n, FAMILY)
    return dict(events=k, n=n, estimate=k / n, low=str(lo), high=str(hi))


def scores(r, key="outcomes"):
    return tuple(int(r[key][a]["correct"] or 0) for a in D["ACTIONS"])


def sign(r, key="outcomes"):
    m, c = scores(r, key)
    return m - c


def observed(rows):
    matrix = [[0] * 3 for _ in range(3)]
    classes = Counter()
    decisions = Counter()
    repeat_changes = Counter()
    squared = 0
    for r in rows:
        m, c = scores(r)
        a, b = scores(r, "repeat")
        classes[("neither", "calibrate_only", "measure_only", "both")[2 * m + c]] += 1
        x, y = m - c, a - b
        matrix[x + 1][y + 1] += 1
        squared += (x - y) ** 2
        repeat_changes["measure"] += int(m != a)
        repeat_changes["calibrate"] += int(c != b)
        left, right = (r["outcomes"][k]["decision"] for k in D["ACTIONS"])
        decisions[f"{left}/{right}"] += 1
    n = len(rows)
    pos = matrix[0][0] + matrix[2][2]
    neg = matrix[0][2] + matrix[2][0]
    first = classes["measure_only"] + classes["calibrate_only"]
    second = sum(r[0] + r[2] for r in matrix)
    require(first + second == squared + 2 * (pos - neg), "invalid decomposition")
    return dict(
        n=n,
        classes=dict(classes),
        decisions=dict(decisions),
        different_decisions=sum(v for k, v in decisions.items() if len(set(k.split("/"))) > 1),
        transition=matrix,
        first=first,
        second=second,
        same_winner=pos,
        opposite=neg,
        repeat_tie=first - pos - neg,
        repeat_changes=dict(repeat_changes),
        mean_discordance=(first + second) / (2 * n) if n else None,
        squared_gap=(pos - neg) / n if n else None,
        noise=squared / (2 * n) if n else None,
        mean_gain=(classes["measure_only"] - classes["calibrate_only"]) / n if n else None,
    )


def group(rows):
    g = observed(rows)
    n = g["n"]
    return dict(
        g,
        rate=probability(g["first"], n),
        reproducible=U["paired"](g["same_winner"], g["opposite"], n, FAMILY),
    )


def forecast(r):
    return r["scores"]["forecast"]


def ranking(rows):
    by_score = {}
    brier = Counter()
    train = D["model"]()
    constant = F(train["discordant"], train["n"])
    expected = 0
    for r in rows:
        p = F(forecast(r)["discordance"])
        expected += p
        m, c = [F(r["scores"]["ticks"][a], 10**12) for a in D["ACTIONS"]]
        y = abs(sign(r))
        by_score.setdefault(p, [0, 0])[y] += 1
        for name, z in (("table", p), ("constant", constant), ("raw", m + c - 2 * m * c)):
            brier[name] += float((y - z) ** 2)
    total = positive = negative = 0
    for z in sorted(by_score):
        no, yes = by_score[z]
        total += yes * (2 * negative + no)
        positive += yes
        negative += no
    return dict(
        auc=total / (2 * positive * negative) if positive * negative else None,
        brier={k: v / len(rows) for k, v in brier.items()},
        mean_forecast=float(expected / len(rows)) if rows else None,
    )


def summarize(rows, failures):
    cases = [r for r in rows if r["pending"]]
    parts = {k: [r for r in cases if forecast(r)["risk"] == k] for k in ("low", "high")}
    groups = {k: group(g) for k, g in dict(parts, all=cases).items()}
    require(sum(map(len, parts.values())) == len(cases), "lost risk group")
    gaps = {k: difference(groups["high"][k], groups["low"][k]) for k in ("rate", "reproducible")}
    effects = {k: effect(g, "measure", "calibrate") for k, g in parts.items()}
    policy = {a + "_vs_" + b: effect(cases, a, b) for a, b in D["PAIRS"]}
    discordant = [r for r in cases if sign(r)]
    accuracy = {
        a: probability(sum(reward(r, a) for r in discordant), len(discordant))
        for a in ("triage", "gated")
    }
    promote = not failures and all(
        e and F(e["low"]) > (F(CFG["minimum_gain"]) if k == "gated_vs_triage" else 0)
        for k, e in policy.items()
        if k.startswith("gated_")
    )
    bins = []
    for k, hist in enumerate(D["model"]()["bins"]):
        sub = [r for r in cases if forecast(r)["bin"] == k]
        bins.append(dict(observed(sub), predicted=str(F(hist["discordant"] + 1, hist["n"] + 2))))
    return dict(
        inputs=D["inputs"](),
        failures=failures,
        all=describe(rows),
        pending=describe(cases),
        groups=groups,
        high_minus_low=gaps,
        effects=effects,
        policy=policy,
        accuracy=accuracy,
        bins=bins,
        ranking=ranking(cases),
        promote=bool(promote),
        switches={a: changes(cases, "gated", a) for a in D["ARMS"][1:]},
        strata={
            str(key): dict(
                overall=observed(part),
                high=observed([r for r in part if forecast(r)["risk"] == "high"]),
                low=observed([r for r in part if forecast(r)["risk"] == "low"]),
                policies=describe(part),
            )
            for field, keys in (("family", [v[0] for v in CFG["matrices"]]), ("main", CFG["main"]))
            for key in keys
            for part in [[r for r in cases if r[field] == key]]
        },
    )


def main(folder):
    rows, report = A["read"](folder)
    s = summarize(rows, report["failures"])
    A["save"](folder / "summary.json", s)
    print("pending", s["pending"]["n"], "adopt", s["promote"])
    for name, e in {**s["high_minus_low"], **s["policy"], **s["effects"]}.items():
        if e:
            print(name, *[round(100 * float(F(e[z])), 3) for z in ("estimate", "low", "high")])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
