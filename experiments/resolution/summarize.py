"""Reconstruct prespecified contrasts and descriptive calibration from audited rows."""

import csv
from fractions import Fraction as F
import gzip
import hashlib
import io
import json
from math import sqrt
from pathlib import Path
import runpy
from statistics import fmean, stdev
import sys

HERE = Path(__file__).resolve().parent
AUDIT = runpy.run_path(str(HERE / "audit.py"))
CFG = AUDIT["CFG"]
S = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
require = AUDIT["require"]
write = S["write"]
ACTIONS = AUDIT["ACTIONS"]
POLICIES = AUDIT["POLICIES"]
SCALE = AUDIT["V"]["PROB_SCALE"]
B = CFG["budget"]
N = CFG["runs"]
FIXED = dict(cost4="measure", original="calibrate", reverse="measure")


def se(xs):
    return stdev(xs) / sqrt(len(xs)) if len(xs) > 1 else None


def read(folder, label, report):
    raw = gzip.decompress((folder / (label + ".csv.gz")).read_bytes())
    require(hashlib.sha256(raw).hexdigest() == report["csv_sha256"], "unaudited outcomes")
    reader = csv.DictReader(io.StringIO(raw.decode()))
    groups = {name: {} for name in POLICIES}
    for i in range(N):
        for name in POLICIES:
            r = next(reader)
            require(int(r["replica"]) == i and r["policy"] == name, "wrong pairing")
            if r["decision"] != "failed":
                r.update(
                    width=float(r["width"]),
                    wrong=int(r["wrong"]),
                    covered=int(r["covered"]),
                    inconclusive=int(r["decision"] == "inconclusive"),
                    spend=int(r["spend"]),
                )
                groups[name][i] = r
    require(next(reader, None) is None, "unpaired outcomes")
    return groups


def correct(r):
    return 1 - r["wrong"] - r["inconclusive"]


def efficiency(rows):
    costs = [r["spend"] for r in rows]
    if not sum(costs):
        return None, []
    y = [correct(r) for r in rows]
    rate = sum(y) / sum(costs)
    mean_cost = fmean(costs)
    return B * rate, [B * (v - rate * c) / mean_cost for v, c in zip(y, costs, strict=True)]


def describe(label, name, group):
    rows = list(group.values())
    active = [r for r in rows if r["spend"]]
    rate, influence = efficiency(active)
    measurable = [int(r["foregone"]) for r in rows if r["foregone"] != ""]
    return dict(
        cell=label,
        policy=name,
        verified=len(rows),
        failures=N - len(rows),
        **{k: sum(r[k] for r in rows) for k in ("inconclusive", "wrong", "covered")},
        **{a: sum(r["action"] == a for r in rows) for a in (*ACTIONS, "stop")},
        above=sum(r["decision"] == "above" for r in rows),
        at_or_below=sum(r["decision"] == "at_or_below" for r in rows),
        pilot_decisive=sum(r["fallback"] == "decisive" for r in rows),
        pilot_failed=sum(r["fallback"] == "error" for r in rows),
        mean_width=fmean(r["width"] for r in rows) if rows else None,
        mean_spend=fmean(r["spend"] for r in rows) if rows else None,
        continued_correct=sum(map(correct, active)),
        continued_spend=sum(r["spend"] for r in active),
        correct_per_budget=rate,
        efficiency_mcse=se(influence),
        counterfactual_pairs=len(measurable),
        foregone=sum(measurable) if measurable else None,
    )


def compare_efficiency(label, groups):
    a, b = groups["probability_only"], groups["resolution"]
    ids = [i for i in sorted(a.keys() & b.keys()) if a[i]["spend"] and b[i]["spend"]]
    old, u = efficiency([a[i] for i in ids])
    new, v = efficiency([b[i] for i in ids])
    return dict(
        cell=label,
        continued_pairs=len(ids),
        changed=sum(a[i]["action"] != b[i]["action"] for i in ids),
        probability_only=old,
        resolution=new,
        delta=new - old if ids else None,
        paired_delta_mcse=se([y - x for x, y in zip(u, v, strict=True)]),
        correct_delta=sum(correct(b[i]) - correct(a[i]) for i in ids),
        spend_delta=sum(b[i]["spend"] - a[i]["spend"] for i in ids),
    )


def calibration(label, rows, action):
    data = [
        (int(r[action + "_ticks"]), int(r[action + "_resolved"]))
        for r in rows
        if r[action + "_resolved"] != ""
    ]
    total = sum(y for _, y in data)

    def metric(sample):
        n = len(sample)
        if not n:
            return dict(
                n=0,
                forecast=None,
                observed=None,
                observed_mcse=None,
                bias=None,
                bias_mcse=None,
                brier=None,
                brier_mcse=None,
            )
        y = [v for _, v in sample]
        residual = [k / SCALE - v for k, v in sample]
        loss = [e**2 for e in residual]
        return dict(
            n=n,
            forecast=fmean(k / SCALE for k, _ in sample),
            observed=fmean(y),
            observed_mcse=se(y),
            bias=fmean(residual),
            bias_mcse=se(residual),
            brier=fmean(loss),
            brier_mcse=se(loss),
        )

    stats = metric(data)
    ref = (
        fmean(((total - y) / (len(data) - 1) - y) ** 2 for _, y in data) if len(data) > 1 else None
    )
    result = dict(
        cell=label,
        action=action,
        **stats,
        loo_brier=ref,
        brier_minus_loo=stats["brier"] - ref if ref is not None else None,
    )
    bins = [
        dict(
            cell=label,
            action=action,
            lower=j / 10,
            upper=(j + 1) / 10,
            **metric([(k, y) for k, y in data if min(9, 10 * k // SCALE) == j]),
        )
        for j in range(10)
    ]
    return result, bins


def contrast(label, comp, groups, errors):
    primary = label in CFG["primary"] and comp in ("sensitivity", FIXED[label])
    family = 6 if primary else 1
    stats = S["paired"](groups[comp], groups["resolution"], family, N)
    limit = F(1 if label == "cost4" and comp == "sensitivity" else -1, 20) if primary else None
    passed = None
    if primary:
        valid = not errors and stats["support"] != "suppressed"
        passed = (
            valid
            and S["difference_bounds"](stats["wins_B"], stats["losses_B"], N, family)[0] > limit
        )
    return dict(
        cell=label,
        comparator=comp,
        candidate="resolution",
        primary=primary,
        **stats,
        required_lower=float(limit) if primary else None,
        passed=passed,
    )


def main(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    for file, digest in audit["inputs"].items():
        require(
            hashlib.sha256((HERE / file).read_bytes()).hexdigest() == digest, "protocol mismatch"
        )
    require(
        set(CFG["primary"]) == FIXED.keys() and S["CFG"]["family_error"] == "0.05", "wrong family"
    )
    summary, contrasts, forecasts, bins, ratios = [], [], [], [], []
    for case in CFG["cases"]:
        label = case[0]
        report = audit["cells"][label]
        groups = read(folder, label, report)
        for name, group in groups.items():
            summary.append(describe(label, name, group))
            if name != "resolution":
                contrasts.append(contrast(label, name, groups, report["failures"]))
        if case[7] < B:
            ratios.append(compare_efficiency(label, groups))
        for a in ACTIONS:
            row, detail = calibration(label, groups["resolution"].values(), a)
            forecasts.append(row)
            bins.extend(detail)
    primary = [r for r in contrasts if r["primary"]]
    require(len(primary) == 6, "wrong primary count")
    result = dict(
        criteria=len(primary),
        passed=sum(r["passed"] for r in primary),
        qualified=all(r["passed"] for r in primary) and not audit["failures"],
        wrong=sum(r["wrong"] for r in summary),
        uncovered=sum(r["verified"] - r["covered"] for r in summary),
        policy_failures=sum(r["failures"] for r in summary),
        policy_outcomes=sum(r["verified"] for r in summary),
    )
    for name, rows in dict(
        summary=summary, contrasts=contrasts, forecasts=forecasts, bins=bins, efficiency=ratios
    ).items():
        write(folder / (name + ".csv"), rows)
    (folder / "criteria.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(result)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
