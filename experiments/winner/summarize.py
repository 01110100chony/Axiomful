"""Predeclared conditional and operational contrasts from audited cases."""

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
    FAMILY == len(D["ARMS"]) + len(D["CONTROLS"]) + len(D["ARMS"]) - 1 + 2
    and CFG["family_error"] == U["CFG"]["family_error"],
    "bad family",
)


def effect(rows, a, b):
    c = Counter(reward(r, a) - reward(r, b) for r in rows)
    return U["paired"](c[1], c[-1], len(rows), FAMILY)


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


def qhat(r):
    return F(r["scores"]["measure_ticks"], 10**12)


def calibration(rows):
    """Only discordant cases can label the conditional prediction."""
    train = D["model"]()
    const = F(train["measure_only"], train["exclusive"])
    errors = {k: [] for k in ("conditional", "constant", "raw", "table")}
    buckets = [[] for _ in range(5)]
    for r in rows:
        q = qhat(r)
        y = int(sign(r) == 1)
        m, c = [F(r["scores"]["ticks"][a], 10**12) for a in D["ACTIONS"]]
        predictions = dict(
            conditional=q,
            constant=const,
            raw=m * (1 - c) / (m + c - 2 * m * c),
            table=F(r["scores"]["table"]["measure_given_discordance"]),
        )
        for k, p in predictions.items():
            errors[k].append(float((y - p) ** 2))
        buckets[min(4, int(5 * q))].append((float(q), y))
    return dict(
        brier={k: fmean(v) if v else None for k, v in errors.items()},
        reliability=[
            dict(
                n=len(g),
                mean_prediction=fmean(x for x, y in g) if g else None,
                measure_wins=sum(y for x, y in g),
            )
            for g in buckets
        ],
    )


def overview(middle):
    actual = [r for r in middle if sign(r)]
    second = [r for r in middle if sign(r, "repeat")]
    recurring = [r for r in actual if sign(r, "repeat")]

    def hits(rows, key):
        return {a: sum(r[key][r["actions"][a]]["correct"] or 0 for r in rows) for a in D["ARMS"]}

    return dict(
        **observed(middle),
        hits=hits(actual, "outcomes"),
        repeat_hits=hits(second, "repeat"),
        repeated_exclusive=len(recurring),
        first_on_repeated=hits(recurring, "outcomes"),
        second_on_repeated=hits(recurring, "repeat"),
        predictions=calibration(actual),
        correct_all=hits(middle, "outcomes"),
        actions={a: dict(Counter(r["actions"][a] for r in middle)) for a in D["ARMS"]},
    )


def summarize(rows, failures):
    pending = [r for r in rows if r["pending"]]
    middle = [r for r in pending if r["scores"]["middle"]]
    exclusive = [r for r in middle if sign(r)]
    accuracy = {
        a: probability(sum(reward(r, a) for r in exclusive), len(exclusive)) for a in D["ARMS"]
    }
    conditional = {k: effect(exclusive, "conditional", k) for k in D["CONTROLS"]}
    operational = {k: effect(pending, "conditional", k) for k in D["ARMS"][1:]}
    price = {
        str(k): effect([r for r in exclusive if r["price"] == k], "conditional", "triage")
        for k in (1, 2)
    }
    # Outside the middle the two new models defer, and ties have zero gain.
    for key in ("direct", "triage"):
        if conditional[key]:
            for count in ("wins", "losses"):
                require(
                    conditional[key][count] == operational[key][count], "gain outside the target"
                )
    adopt = not failures and all(
        e and F(e["low"]) > threshold
        for e, threshold in [
            (conditional["direct"], 0),
            (operational["triage"], F(CFG["minimum_gain"])),
            *[(operational[k], 0) for k in ("table", "measure", "calibrate")],
        ]
    )
    strata = {}
    for field, values in (
        ("price", [1, 2]),
        ("family", [k for k, m in CFG["matrices"]]),
        ("main", CFG["main"]),
    ):
        for value in values:
            part = [r for r in pending if r[field] == value]
            strata[f"{field}_{value}"] = dict(
                pending=describe(part), middle=overview([r for r in part if r["scores"]["middle"]])
            )
    confidence = {
        key: overview([r for r in middle if r["scores"]["confident"] == b])
        for key, b in (("high", True), ("low", False))
    }
    change = {a: changes(pending, "conditional", a) for a in D["ARMS"][1:]}
    return dict(
        inputs=D["inputs"](),
        failures=failures,
        all=describe(rows),
        pending=describe(pending),
        middle=overview(middle),
        accuracy=accuracy,
        conditional=conditional,
        operational=operational,
        price=price,
        confidence=confidence,
        switches=change,
        strata=strata,
        all_pending_pairs=observed(pending),
        promote=bool(adopt),
    )


def main(folder):
    rows, report = A["read"](folder)
    s = summarize(rows, report["failures"])
    A["save"](folder / "summary.json", s)
    print(
        "pending",
        s["pending"]["n"],
        "middle",
        s["middle"]["n"],
        "discordant",
        s["middle"]["first"],
        "adopt",
        s["promote"],
    )
    for key in ("accuracy", "conditional", "operational", "price"):
        for name, e in s[key].items():
            if e:
                print(
                    key,
                    name,
                    *[round(100 * float(F(e[z])), 3) for z in ("estimate", "low", "high")],
                )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
