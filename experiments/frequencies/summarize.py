"""Simultaneous decision-rate gains and independent-donor contrasts, without SciPy."""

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
D = runpy.run_path(str(HERE / "design.py"))
STATS = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
CFG = D["CFG"]
write, require = STATS["write"], STATS["require"]
MARGIN = F(CFG["benefit"])
FAMILY = 11


def read(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(
        audit["inputs"] == D["inputs"]() and audit["cells"].keys() == set(D["labels"]()),
        "design changed",
    )
    require(CFG["family_error"] == STATS["CFG"]["family_error"], "wrong family error")
    rows = []
    for label in D["labels"]():
        raw = gzip.decompress((folder / (label + ".csv.gz")).read_bytes())
        require(
            hashlib.sha256(raw).hexdigest() == audit["cells"][label]["csv_sha256"],
            "unaudited outcomes",
        )
        reader = csv.DictReader(io.StringIO(raw.decode()))
        for i in range(CFG["per_shard"]):
            trial = {}
            for key in D["POLICIES"]:
                r = next(reader)
                require(r["policy"] == key and int(r["replica"]) == i, "unpaired record")
                r["world"] = int(r["world"])
                r["spend"] = int(r["spend"])
                if r["decision"] != "failed":
                    for field in ("correct", "covered", "wrong"):
                        r[field] = int(r[field])
                    r["width"] = float(r["width"])
                trial[key] = r
            require(len({r["world"] for r in trial.values()}) == 1, "population changed")
            rows.append(trial)
        require(next(reader, None) is None, "extra outcomes")
    require(len(rows) == audit["trials"], "trial count")
    return rows, audit


def groups(rows):
    yield "mixture", rows
    for code in range(len(CFG["responses"])):
        name = CFG["responses"][code][0]
        pop = [r for r in rows if r["resolution"]["world"] // 2 == code]
        yield name, pop
        for j, side in enumerate(("below", "above")):
            yield name + "_" + side, [r for r in pop if r["resolution"]["world"] % 2 == j]
    for j, side in enumerate(("below", "above")):
        yield side, [r for r in rows if r["resolution"]["world"] % 2 == j]


def describe(group, rows, key):
    valid = [r[key] for r in rows if r[key]["decision"] != "failed"]
    n = len(valid)
    missed = [int(r["foregone"]) for r in valid if r["foregone"] != ""]
    decisions = sum(r["correct"] for r in valid)
    return dict(
        group=group,
        policy=key,
        trials=len(rows),
        verified=n,
        failures=len(rows) - n,
        **{a: sum(r["action"] == a for r in valid) for a in ("stop", *D["ACTIONS"])},
        correct=decisions,
        rate=decisions / n if n else None,
        **{
            d: sum(r["decision"] == d for r in valid)
            for d in ("above", "at_or_below", "inconclusive")
        },
        wrong=sum(r["wrong"] for r in valid),
        covered=sum(r["covered"] for r in valid),
        mean_width=fmean(r["width"] for r in valid) if n else None,
        mean_spend=fmean(r["spend"] for r in valid) if n else None,
        opportunities=len(missed),
        foregone=sum(missed) if missed else None,
    )


def compare(group, rows, candidate, control, family):
    pairs = []
    for trial in rows:
        a = trial[candidate]
        if control == "donor":
            if a["action"] not in D["ACTIONS"] or a["donor_action"] not in D["ACTIONS"]:
                continue
            b = trial["protected_" + a["donor_action"]]
        else:
            b = trial[control]
        if a["decision"] != "failed" and b["decision"] != "failed":
            pairs.append((a, b))
    n = len(pairs)
    diff = [a["correct"] - b["correct"] for a, b in pairs]
    wins, losses = diff.count(1), diff.count(-1)
    low, high = STATS["difference_bounds"](wins, losses, n, family) if n else (None, None)
    result = dict(
        group=group,
        candidate=candidate,
        control=control,
        family=family,
        pairs=n,
        different_actions=sum(a["action"] != b["action"] for a, b in pairs),
        native_correct=sum(a["correct"] for a, b in pairs),
        control_correct=sum(b["correct"] for a, b in pairs),
        wins=wins,
        losses=losses,
        ties=n - wins - losses,
        gain=fmean(diff) if n else None,
        mcse=stdev(diff) / sqrt(n) if n > 1 else None,
        low=float(low) if n else None,
        high=float(high) if n else None,
    )
    return result, (low, high)


def gates(bounds, clean):
    if not clean or any(lo is None for lo, hi in bounds.values()):
        return dict(qualified=False, status="suppressed")
    verdict = dict(status="complete")
    for candidate in CFG["candidates"]:
        for kind in ("protected", "fixed"):
            worst = min(bounds[candidate, kind + "_" + a][0] for a in D["ACTIONS"])
            verdict[candidate + "_" + kind] = dict(
                both_positive=worst > 0, both_practical=worst > MARGIN, minimum_lower=float(worst)
            )
        lo, hi = bounds[candidate, "donor"]
        verdict[candidate + "_within"] = dict(
            benefit=lo > 0, harm=hi < 0, equivalent=-MARGIN < lo and hi < MARGIN
        )
    verdict["resolution_extra_cost_justified"] = bounds["resolution", "contrast"][0] > MARGIN
    return verdict


def summarize(folder):
    rows, audit = read(folder)
    primary, secondary, stats = [], [], []
    bounds = {}
    for group, subset in groups(rows):
        stats.extend(describe(group, subset, k) for k in D["POLICIES"])
        for candidate in CFG["candidates"]:
            for control in (*CFG["controls"], "donor", "sensitivity", "contrast"):
                if control == candidate:
                    continue
                confirm = group == "mixture" and control != "sensitivity"
                result, limits = compare(
                    group, subset, candidate, control, FAMILY if confirm else 1
                )
                if confirm:
                    primary.append(result)
                    bounds[candidate, control] = limits
                else:
                    secondary.append(result)
    require(len(bounds) == len(primary) == FAMILY, "incomplete primary family")
    overall = [s for s in stats if s["group"] == "mixture"]
    result = dict(
        trials=len(rows),
        outcomes=sum(r["verified"] for r in overall),
        failed=audit["failures"],
        wrong=sum(r["wrong"] for r in overall),
        uncovered=sum(r["verified"] - r["covered"] for r in overall),
    )
    clean = not (result["failed"] or result["wrong"] or any(r["failures"] for r in overall))
    result.update(gates(bounds, clean))
    write(folder / "summary.csv", stats)
    write(folder / "primary.csv", primary)
    write(folder / "exploratory.csv", secondary)
    (folder / "criteria.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
