"""Paired comparisons conditional on the common acquisition decision."""

from collections import Counter
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import runpy
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
U = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
V = U["check"]
require = V["require"]
CFG, ARMS, SUITES = D["CFG"], D["ARMS"], D["SUITES"]
ACTIONS = D["ACTIONS"]
require(
    CFG["family"] == len(D["COMPARISONS"]) * len(SUITES)
    and CFG["family_error"] == U["CFG"]["family_error"],
    "changed family",
)


def records(folder, audit):
    labels = D["labels"]()
    require(
        audit["inputs"] == D["inputs"]() and set(labels) == audit["cells"].keys(), "wrong audit"
    )
    rows = []
    for label in labels:
        cell = audit["cells"][label]
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            require(
                hashlib.file_digest(f, "sha256").hexdigest() == cell["records_sha256"],
                "raw file changed",
            )
        raw = gzip.decompress((folder / (label + ".verified.gz")).read_bytes())
        require(hashlib.sha256(raw).hexdigest() == cell["verified_sha256"], "audit output changed")
        part = [json.loads(line) for line in raw.splitlines()]
        require(
            [r["replica"] for r in part] == list(range(CFG["per_shard"]))
            and all(r["suite"] == label.split("_")[0] for r in part),
            "wrong sample",
        )
        rows.extend(part)
    require(
        len(rows) == audit["trials"] and sum(r["pending"] for r in rows) == audit["pending"],
        "wrong denominator",
    )
    return rows


def answer(row, arm):
    return row["outcomes"][row["actions"][arm]]


def reward(row, arm):
    return answer(row, arm)["correct"] or 0


def contrast(rows, first, second):
    if not rows:
        return None
    diffs = [reward(r, first) - reward(r, second) for r in rows]
    wins, losses = diffs.count(1), diffs.count(-1)
    low, high = U["difference_bounds"](wins, losses, len(diffs), CFG["family"])
    return dict(
        n=len(rows),
        wins=wins,
        losses=losses,
        estimate=(wins - losses) / len(rows),
        low=str(low),
        high=str(high),
    )


def describe(rows):
    best = sum(max(o["correct"] or 0 for o in r["outcomes"].values()) for r in rows)
    result = {}
    for arm in ARMS:
        selected = [answer(r, arm) for r in rows]
        valid = [o for o in selected if o["decision"] != "failed"]
        correct = sum(o["correct"] for o in valid)
        result[arm] = dict(
            actions=dict(Counter(r["actions"][arm] for r in rows)),
            correct=correct,
            regret=best - correct,
            covered=sum(o["covered"] for o in valid),
            wrong=sum(o["wrong"] for o in valid),
            inconclusive=sum(o["decision"] == "inconclusive" for o in valid),
            failed=len(rows) - len(valid),
            mean_width=fmean(o["width"] for o in valid) if valid else None,
        )
    return dict(
        n=len(rows),
        best_realized=best,
        arms=result,
        mean_spend=D["B"] * sum(r["pending"] for r in rows) / len(rows) if rows else None,
    )


def calibration(rows, action):
    data = [
        (
            r["scores"][action] / V["PROB_SCALE"],
            int(r["outcomes"][action]["decision"] != "inconclusive"),
        )
        for r in rows
        if r["outcomes"][action]["decision"] != "failed"
    ]
    if not data:
        return None
    bins = []
    for j in range(5):
        chunk = [(p, v) for p, v in data if min(4, int(5 * p)) == j]
        if chunk:
            bins.append(
                dict(
                    bin=j,
                    n=len(chunk),
                    mean_prediction=fmean(p for p, _ in chunk),
                    fraction_decisive=fmean(v for _, v in chunk),
                )
            )
    return dict(
        mean_prediction=fmean(p for p, _ in data),
        fraction_decisive=fmean(v for _, v in data),
        brier=fmean((p - v) ** 2 for p, v in data),
        bins=bins,
    )


def suite_report(rows):
    eligible = [r for r in rows if r["pending"]]
    effects = {a + "_vs_" + b: contrast(eligible, a, b) for a, b in D["COMPARISONS"]}
    transitions = {}
    for a in ACTIONS:
        for b in ACTIONS:
            group = [
                r for r in eligible if r["actions"]["triage"] == a and r["actions"]["adjusted"] == b
            ]
            diffs = [reward(r, "adjusted") - reward(r, "triage") for r in group]
            transitions[a + "_to_" + b] = dict(
                n=len(group), wins=diffs.count(1), losses=diffs.count(-1)
            )
    return dict(
        all=describe(rows),
        pending=describe(eligible),
        effects=effects,
        transitions=transitions,
        same_cost=True,
        forecast={a: calibration(eligible, a) for a in ACTIONS},
    )


def summarize(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    rows = records(folder, audit)
    results = {s: suite_report([r for r in rows if r["suite"] == s]) for s in SUITES}
    splits = {}
    for s in SUITES:
        splits[s] = {}
        for j in sorted({r["world"] for r in rows if r["suite"] == s}):
            group = [r for r in rows if r["suite"] == s and r["world"] == j]
            name, theta = D["world"](s, j)
            splits[s][str(j)] = dict(
                name=name,
                theta=str(theta),
                total=len(group),
                **describe([r for r in group if r["pending"]]),
            )

    def passes(arm, control, limit=F(0)):
        return all(
            s["effects"][arm + "_vs_" + control] is not None
            and F(s["effects"][arm + "_vs_" + control]["low"]) > limit
            for s in results.values()
        )

    checks = {
        arm: not audit["failures"] and all(passes(arm, a) for a in ACTIONS)
        for arm in ("adjusted", "triage")
    }
    promote = checks["adjusted"] and passes("adjusted", "triage", F(CFG["minimum_gain"]))
    report = dict(suites=results, beats_both_controls=checks, promote_adjusted=promote)
    for name, data in (("summary", report), ("worlds", splits)):
        (folder / (name + ".json")).write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
    print(dict(beats_both_controls=checks, promote_adjusted=promote))
    for key, v in results.items():
        print(key, v["pending"], v["effects"])


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
