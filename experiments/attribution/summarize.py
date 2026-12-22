"""Paired exact comparisons and simultaneous factorial attribution."""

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
S = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
require, write = S["require"], S["write"]
CFG, ARMS = D["CFG"], D["ARMS"]
MARGIN = F(CFG["benefit"])
PAIRS = dict(
    total=("own", "donor"),
    main_last=("own", "cal"),
    cal_last=("own", "main"),
    main_first=("main", "donor"),
    cal_first=("cal", "donor"),
    difference=("main", "cal"),
)
FAMILY = len(PAIRS) + 1


def read(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(
        audit["inputs"] == D["inputs"]() and audit["cells"].keys() == set(D["labels"]()),
        "wrong design",
    )
    require(
        S["CFG"]["family_error"] == CFG["family_error"] and FAMILY == CFG["family"],
        "wrong error allocation",
    )
    units = []
    for label in D["labels"]():
        raw = gzip.decompress((folder / (label + ".csv.gz")).read_bytes())
        require(
            hashlib.sha256(raw).hexdigest() == audit["cells"][label]["csv_sha256"],
            "unaudited inputs",
        )
        reader = csv.DictReader(io.StringIO(raw.decode()))
        for i in range(CFG["per_shard"]):
            unit = {}
            for arm in ARMS:
                r = next(reader)
                require(int(r["replica"]) == i and r["arm"] == arm, "misaligned arms")
                for k in ("world", "pending", "matched", "spend", "fallback"):
                    r[k] = int(r[k])
                if r["decision"] != "failed":
                    for k in ("correct", "wrong", "covered"):
                        r[k] = int(r[k])
                    r["width"] = float(r["width"])
                unit[arm] = r
            require(
                len({(r["world"], r["pending"], r["matched"]) for r in unit.values()}) == 1,
                "eligibility changed",
            )
            units.append(unit)
        require(next(reader, None) is None, "extra data")
    require(
        len(units) == audit["trials"]
        and all(sum(r["own"][k] for r in units) == audit[k] for k in ("pending", "matched")),
        "audit denominators",
    )
    return units, audit


def describe(group, rows, arm):
    subset = [u[arm] for u in rows]
    valid = [r for r in subset if r["decision"] != "failed"]
    n = len(valid)
    correct = sum(r["correct"] for r in valid)
    missed = [int(r["foregone"]) for r in valid if r["foregone"] != ""]
    return dict(
        group=group,
        arm=arm,
        trials=len(rows),
        verified=n,
        failures=len(rows) - n,
        fallbacks=sum(r["fallback"] for r in subset),
        **{a: sum(r["action"] == a for r in valid) for a in ("stop", "measure", "calibrate")},
        correct=correct,
        rate=correct / n if n else None,
        **{
            d: sum(r["decision"] == d for r in valid)
            for d in ("above", "at_or_below", "inconclusive")
        },
        covered=sum(r["covered"] for r in valid),
        wrong=sum(r["wrong"] for r in valid),
        mean_width=fmean(r["width"] for r in valid) if n else None,
        mean_spend=fmean(r["spend"] for r in subset) if subset else None,
        total_spend=sum(r["spend"] for r in subset),
        counterfactual_pairs=len(missed),
        foregone=sum(missed) if missed else None,
    )


def se(values):
    return stdev(values) / sqrt(len(values)) if len(values) > 1 else None


def compare(rows, group, name, family):
    left, right = PAIRS[name]
    pairs = [
        (u[left], u[right])
        for u in rows
        if u[left]["decision"] != "failed" and u[right]["decision"] != "failed"
    ]
    delta = [a["correct"] - b["correct"] for a, b in pairs]
    wins, losses = delta.count(1), delta.count(-1)
    n = len(delta)
    bounds = S["difference_bounds"](wins, losses, n, family) if n else None
    rec = dict(
        group=group,
        effect=name,
        left=left,
        right=right,
        family=family,
        pairs=n,
        switches=sum(a["action"] != b["action"] for a, b in pairs),
        left_correct=sum(a["correct"] for a, b in pairs),
        right_correct=sum(b["correct"] for a, b in pairs),
        wins=wins,
        losses=losses,
        ties=n - wins - losses,
        gain=fmean(delta) if n else None,
        mcse=se(delta),
        low=float(bounds[0]) if bounds else None,
        high=float(bounds[1]) if bounds else None,
    )
    return rec, bounds


def components(y):
    main_first = y["main"] - y["donor"]
    main_last = y["own"] - y["cal"]
    cal_first = y["cal"] - y["donor"]
    cal_last = y["own"] - y["main"]
    return dict(
        main_average=F(main_first + main_last, 2),
        cal_average=F(cal_first + cal_last, 2),
        interaction=main_last - main_first,
    )


def enclosures(bounds):
    def combine(a, b, sign=1, scale=1):
        x, y = bounds[a], bounds[b]
        return tuple((x[i] + sign * y[i if sign == 1 else 1 - i]) / scale for i in (0, 1))

    def intersect(x, y):
        return max(x[0], y[0]), min(x[1], y[1])

    return dict(
        main_average=intersect(
            combine("main_first", "main_last", 1, 2), combine("total", "difference", 1, 2)
        ),
        cal_average=intersect(
            combine("cal_first", "cal_last", 1, 2), combine("total", "difference", -1, 2)
        ),
        interaction=intersect(
            combine("main_last", "main_first", -1), combine("cal_last", "cal_first", -1)
        ),
    )


def attribute(rows, bounds):
    per_unit = [
        components({k: r["correct"] for k, r in u.items()})
        for u in rows
        if all(r["decision"] != "failed" for r in u.values())
    ]
    limits = enclosures(bounds) if all(bounds.values()) else {}
    results = []
    for k in ("main_average", "cal_average", "interaction"):
        vals = [u[k] for u in per_unit]
        interval = limits.get(k)
        results.append(
            dict(
                effect=k,
                n=len(vals),
                gain=fmean(vals) if vals else None,
                mcse=se([float(v) for v in vals]),
                low=float(interval[0]) if interval else None,
                high=float(interval[1]) if interval else None,
            )
        )
    return results, limits


def verdict(interval):
    lo, hi = interval
    return dict(
        positive=lo > 0, practical=lo > MARGIN, harm=hi < 0, equivalent=-MARGIN < lo and hi < MARGIN
    )


def conclusions(bounds, valid):
    if not valid or len(bounds) != 10 or any(v is None or v[0] > v[1] for v in bounds.values()):
        return dict(status="suppressed")
    flags = {k: verdict(v) for k, v in bounds.items()}
    rank = (
        "main"
        if flags["difference"]["positive"]
        else "cal"
        if flags["difference"]["harm"]
        else "unresolved"
    )
    return dict(
        status="complete",
        larger_contribution=rank,
        tests=flags,
        dispensable={
            s: all(flags[s + "_" + k]["equivalent"] for k in ("first", "last"))
            for s in ("main", "cal")
        },
    )


def strata(pending):
    for code, response in enumerate(CFG["responses"]):
        name = response[0]
        group = [u for u in pending if u["own"]["world"] // 2 == code]
        yield name, group
        for side, suffix in enumerate(("below", "above")):
            yield name + "_" + suffix, [u for u in group if u["own"]["world"] % 2 == side]
    for side, suffix in enumerate(("below", "above")):
        yield suffix, [u for u in pending if u["own"]["world"] % 2 == side]


def summarize(folder):
    units, audit = read(folder)
    pending = [u for u in units if u["own"]["pending"]]
    matched = [u for u in pending if u["own"]["matched"]]
    summary = []
    for group, rows in [
        ("all", units),
        ("pending", pending),
        ("matched", matched),
        *strata(pending),
    ]:
        summary.extend(describe(group, rows, a) for a in ARMS)
    primary, bounds = [], {}
    for name in PAIRS:
        rec, bounds[name] = compare(pending, "pending", name, FAMILY)
        primary.append(rec)
    derived, intervals = attribute(pending, bounds)
    rec, bounds["replication"] = compare(matched, "matched", "total", FAMILY)
    primary.append(rec)
    bounds.update(intervals)
    extra = [
        compare(rows, group, name, 1)[0]
        for group, rows in [("all", units), *strata(pending)]
        for name in PAIRS
    ]
    overall = summary[: len(ARMS)]
    metrics = dict(
        trials=len(units),
        pending=len(pending),
        matched=len(matched),
        outcomes=sum(r["verified"] for r in overall),
        wrong=sum(r["wrong"] for r in overall),
        uncovered=sum(r["verified"] - r["covered"] for r in overall),
        failed=audit["failures"],
        fallbacks=audit["fallbacks"],
    )
    valid = not (
        audit["failures"]
        or audit["wrong_proofs"]
        or metrics["wrong"]
        or any(r["failures"] for r in overall)
        or any(not r["pairs"] for r in primary)
    )
    metrics.update(conclusions(bounds, valid))
    for name, records in dict(
        summary=summary, primary=primary, components=derived, exploratory=extra
    ).items():
        write(folder / (name + ".csv"), records)
    (folder / "criteria.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf8")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
