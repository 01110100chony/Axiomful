"""Assess screening, direction and intervention on separate, predeclared denominators."""

from collections import Counter
from fractions import Fraction as F
from pathlib import Path
import runpy
from statistics import fmean, stdev
import sys

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "audit.py"))
D, CFG, require = A["D"], A["CFG"], A["require"]
U = runpy.run_path(str(HERE.parent / "transition/summarize.py"))
K = CFG["family"]
DETECTORS, ARMS = D["DETECTORS"], D["ARMS"]
require(K == 26 and U["CFG"]["family_error"] == "0.05", "wrong family")


def probability(k, n):
    if not n:
        return None
    lo, hi = U["interval"](k, n, K)
    return dict(n=n, events=k, estimate=k / n, low=str(lo), high=str(hi))


def paired(values):
    v = Counter(values)
    require(set(v) <= {-1, 0, 1}, "bad paired difference")
    return U["paired"](v[1], v[-1], sum(v.values()), K)


def reward(r, k, which="outcomes"):
    return r[which][r["actions"][k]]["correct"] or 0


def delta(r, which="outcomes"):
    return (
        reward(r, "measure", which) + reward(r, "calibrate", which) - 2 * reward(r, "triage", which)
    )


def flag(r, k="full"):
    return int(r["scores"]["flags"][k])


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


def outcomes(rows, which="outcomes"):
    x = Counter(delta(r, which) for r in rows)
    return dict(
        n=len(rows),
        losses=x[1],
        wins=x[-1],
        ties=x[0],
        net={a: sum(reward(r, a, which) - reward(r, "triage", which) for r in rows) for a in ARMS},
    )


def screening(rows, k, which="outcomes"):
    high = [r for r in rows if flag(r, k)]
    low = [r for r in rows if not flag(r, k)]
    pairs = [(r["scores"]["risk"][k] / 10**12, int(delta(r, which) == 1)) for r in rows]
    info = dict(high=outcomes(high, which), low=outcomes(low, which), auc=auc(pairs))
    if k in ("gap", "reversal") or not pairs:
        return info
    losses = [(p - y) ** 2 for p, y in pairs]
    diff = [
        (r["scores"]["risk"]["full"] / 10**12 - y) ** 2 - loss
        for r, (_, y), loss in zip(rows, pairs, losses, strict=True)
    ]
    groups = [[] for _ in range(5)]
    for p, y in pairs:
        groups[sum(p >= b for b in (0.025, 0.05, 0.1, 0.2))].append((p, y))
    return dict(
        info,
        mean=fmean(p for p, y in pairs),
        brier=fmean(losses),
        full_minus_brier=fmean(diff),
        paired_se=stdev(diff) / len(diff) ** 0.5 if len(diff) > 1 else None,
        calibration=[
            dict(n=len(g), mean=fmean(p for p, y in g) if g else None, losses=sum(y for p, y in g))
            for g in groups
        ],
    )


def repeat_table(rows):
    m = [[0] * 3 for _ in range(3)]
    for r in rows:
        m[delta(r) + 1][delta(r, "repeat") + 1] += 1
    return m


def safety(rows, a):
    ans = [r["outcomes"][r["actions"][a]] for r in rows]
    valid = [v for v in ans if v["decision"] != "failed"]
    return dict(
        n=len(rows),
        actions=dict(Counter(r["actions"][a] for r in rows)),
        correct=sum(v["correct"] for v in valid),
        wrong=sum(v["wrong"] for v in valid),
        covered=sum(v["covered"] for v in valid),
        failed=len(ans) - len(valid),
        inconclusive=sum(v["decision"] == "inconclusive" for v in valid),
        width=fmean(v["width"] for v in valid) if valid else None,
    )


def switches(rows, a):
    diff = [r for r in rows if r["actions"][a] != r["actions"]["triage"]]
    return dict(
        first=outcomes(diff), second=outcomes(diff, "repeat"), transition=repeat_table(diff)
    )


def summarize(rows, failures):
    pending = [r for r in rows if r["pending"]]
    losses = [r for r in pending if delta(r) == 1]
    other = [r for r in pending if delta(r) != 1]
    high = [r for r in pending if flag(r)]
    low = [r for r in pending if not flag(r)]
    matched = [r for r in pending if r["control"] is not None]
    intervals = {}
    for k in DETECTORS:
        hits = sum(flag(r, k) for r in losses)
        intervals["precision_" + k] = probability(hits, sum(flag(r, k) for r in pending))
        intervals["sensitivity_" + k] = probability(hits, len(losses))
        if k != "full":
            intervals["sensitivity_gain_" + k] = paired(flag(r) - flag(r, k) for r in losses)
        if k in ("score", "raw"):
            intervals["false_positive_gain_" + k] = paired(flag(r) - flag(r, k) for r in other)
    intervals["unflagged_loss"] = probability(sum(delta(r) == 1 for r in low), len(low))
    for k, part in (("high", high), ("low", low)):
        intervals["exclusive_" + k] = probability(
            sum(delta(r) == 1 for r in part), sum(delta(r) != 0 for r in part)
        )
    for a in ARMS[1:]:
        intervals["gain_" + a] = paired(reward(r, "selective") - reward(r, a) for r in pending)
    intervals["blind"] = paired(delta(r) * flag(r) for r in pending)
    intervals["matched"] = paired(
        r["control"]["measure"][0]["correct"] - reward(r, "measure") for r in matched
    )
    require(len(intervals) == K, "incomplete family")

    def get(k, side="low"):
        return F(intervals[k][side]) if intervals[k] else F(-1 if side == "low" else 1)

    screening_pass = get("precision_full") > get("unflagged_loss", "high")
    added = get("sensitivity_gain_score") > 0 and get("false_positive_gain_score", "high") < F(
        1, 100
    )
    model = D["model"]()
    enough = F(model["switches"]["selective"], model["n"]) >= F(CFG["minimum_switch_fraction"])
    adopt = enough and all(
        get("gain_" + a) > (F(CFG["minimum_gain"]) if a == "triage" else 0) for a in ARMS[1:]
    )
    groups = {}
    for key, values in (
        ("budget", CFG["budgets"]),
        ("price", CFG["prices"]),
        ("family", [k for k, m in CFG["matrices"]]),
    ):
        for v in values:
            part = [r for r in pending if r[key] == v]
            groups[key + "_" + str(v)] = dict(
                all=outcomes(part),
                high=outcomes([r for r in part if flag(r)]),
                repeat=outcomes(part, "repeat"),
                full_auc=screening(part, "full")["auc"],
            )

    def companion(j):
        which = ("outcomes", "repeat")[j]
        return dict(
            n=len(matched),
            small=sum(reward(r, "measure", which) for r in matched),
            large=sum(r["control"]["measure"][j]["correct"] for r in matched),
            calibrate=sum(reward(r, "calibrate", which) for r in matched),
            changed=sum(
                r["control"]["actions"]["triage"] != r["actions"]["triage"] for r in matched
            ),
            alerts_changed=sum(r["control"]["scores"]["flags"]["full"] != flag(r) for r in matched),
        )

    return dict(
        inputs=D["inputs"](),
        failures=failures,
        n=len(rows),
        spend=sum(r["budget"] for r in pending),
        first=outcomes(pending),
        repeat=outcomes(pending, "repeat"),
        intervals=intervals,
        screening=screening_pass and not failures,
        incremental=added and not failures,
        adopt=adopt and not failures,
        screen={k: screening(pending, k) for k in DETECTORS},
        screen_repeat={k: screening(pending, k, "repeat") for k in DETECTORS},
        transition=dict(all=repeat_table(pending), high=repeat_table(high), low=repeat_table(low)),
        safety={a: safety(rows, a) for a in ARMS},
        switches={a: switches(pending, a) for a in ARMS[1:] if a != "triage"}
        | {"selective": switches(pending, "selective")},
        neutral=sum(r["scores"]["signal"]["neutral"] for r in pending),
        strata=groups,
        matched=[companion(j) for j in range(2)],
    )


def show(e):
    return [round(float(F(e[k])) * 100, 4) for k in ("estimate", "low", "high")] if e else None


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows, audit = A["read"](folder)
    require(not audit["failures"], "failed proof")
    s = summarize(rows, 0)
    A["save"](folder / "summary.json", s)
    print(s["first"], s["screening"], s["incremental"], s["adopt"])
    for k, v in s["intervals"].items():
        print(k, show(v))
