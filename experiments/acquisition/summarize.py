"""Analyze verified per-replicate enclosures with paired Monte Carlo uncertainty."""

import csv
from fractions import Fraction
from functools import lru_cache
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
design = runpy.run_path(str(HERE / "design.py"))
CFG = design["CFG"]
check = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
require = check["require"]
FAMILY = sum(len(c["margins"]) for c in design["cells"]() if c["label"] == "broad") * len(
    CFG["primary"]
)


@lru_cache(maxsize=None)
def lower_cp(k, n, family):
    """Outward lower endpoint at tail 0.05/(4*family), using only integer tests."""
    rate = Fraction(CFG["family_error"]) / (4 * family)
    grid = check["GRID"]
    lo, hi = 0, grid
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if check["tail_ok"](k, n, mid, rate):
            lo = mid
        else:
            hi = mid
    return Fraction(lo, grid)


def difference_bounds(wins, losses, n, family):
    require(0 <= wins and 0 <= losses and wins + losses <= n and n > 0, "invalid discordances")
    low = lower_cp(wins, n, family) + lower_cp(n - losses, n, family) - 1
    high = 1 - lower_cp(n - wins, n, family) - lower_cp(losses, n, family)
    return low, high


def records(folder, cell, report):
    data = gzip.decompress((folder / (cell["name"] + ".csv.gz")).read_bytes())
    require(hashlib.sha256(data).hexdigest() == report["csv_sha256"], "unaudited records")
    rows = csv.DictReader(io.StringIO(data.decode("utf8")))
    groups = {arm: {} for arm in cell.get("sizes", CFG["arms"])}
    for i in range(cell.get("replicates", CFG["replicates"])):
        for arm in groups:
            row = next(rows)
            require(int(row["replica"]) == i and row["arm"] == arm, "pair mismatch")
            if not row["error"]:
                groups[arm][i] = tuple(
                    Fraction(row[k]) for k in ("lower", "upper", "inner_low", "inner_high")
                )
    require(next(rows, None) is None, "extra records")
    require(sum(map(len, groups.values())) == report["verified"], "bad denominator")
    return groups


def classify(group, t, v):
    outcomes = {}
    for i, (lo, hi, a, b) in group.items():
        action = check["decide"](lo, hi, t)
        wrong = action != "inconclusive" and (action == "above") != (v > t)
        outcomes[i] = dict(
            width=float(hi - lo),
            gap=float((a - lo) + (hi - b)),
            covered=int(lo <= v <= hi),
            wrong=int(wrong),
            inconclusive=int(action == "inconclusive"),
            both=int(a <= t < b),
            above=int(action == "above"),
            at_or_below=int(action == "at_or_below"),
        )
    return outcomes


def summary(group, requested=CFG["replicates"]):
    result = dict(verified=len(group), failures=requested - len(group))
    for k in ("covered", "wrong", "inconclusive", "both", "above", "at_or_below"):
        result[k] = sum(r[k] for r in group.values())
    for k in ("gap", "width"):
        result["mean_" + k] = fmean(r[k] for r in group.values()) if group else None
    result["max_gap"] = max((r["gap"] for r in group.values()), default=None)
    return result


def paired(a, b, family, requested=CFG["replicates"]):
    pairs = sorted(a.keys() & b.keys())
    n = len(pairs)
    diff = [a[i]["inconclusive"] - b[i]["inconclusive"] for i in pairs]
    width = [a[i]["width"] - b[i]["width"] for i in pairs]
    wins, losses = diff.count(1), diff.count(-1)
    clean = n == requested and not any(a[i]["wrong"] or b[i]["wrong"] for i in pairs)
    low, high = difference_bounds(wins, losses, n, family) if n else (None, None)
    limit = Fraction(CFG["min_gain"])

    def direction(cutoff):
        if not clean:
            return "suppressed"
        return "B" if low > cutoff else "A" if high < -cutoff else "unresolved"

    return dict(
        pairs=n,
        wins_B=wins,
        losses_B=losses,
        ties=n - wins - losses,
        gain=(wins - losses) / n if n else None,
        mcse=stdev(diff) / sqrt(n) if n > 1 else None,
        family=family,
        low=float(low) if n else None,
        high=float(high) if n else None,
        support=direction(0),
        practical=direction(limit),
        width_gain=fmean(width) if n else None,
        width_mcse=stdev(width) / sqrt(n) if n > 1 else None,
    )


def recommendation(results):
    pair = results["measure", "calibrate"]["practical"]
    if pair not in ("A", "B"):
        return "no_preference"
    winner = "measure" if pair == "A" else "calibrate"
    return winner if results["base", winner]["practical"] == "B" else "no_preference"


def write(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def analyze(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    require(audit["inputs"] == design["inputs"](), "protocol mismatch")
    summaries, contrasts, primary = [], [], []
    for cell in design["cells"]():
        groups = records(folder, cell, audit["cells"][cell["name"]])
        for d, t in design["thresholds"](cell).items():
            key = dict(
                design=cell["label"],
                side=cell["side"],
                truth=cell["truth"],
                threshold=float(t),
                margin=d,
                original=int(t == Fraction(cell["origin"])),
            )
            effects = {arm: classify(g, t, Fraction(cell["truth"])) for arm, g in groups.items()}
            for arm, g in effects.items():
                n, k = design["sizes"](cell, arm)
                summaries.append(dict(**key, arm=arm, main=n, calibration=k, **summary(g)))
            results = {}
            for pair in CFG["primary"] + CFG["secondary"]:
                a, b = pair
                is_primary = cell["label"] == "broad" and pair in CFG["primary"]
                stats = paired(effects[a], effects[b], FAMILY if is_primary else 1)
                contrasts.append(dict(**key, A=a, B=b, **stats))
                results[a, b] = stats
            if cell["label"] == "broad":
                primary.append(
                    dict(
                        **key,
                        **{
                            arm: summary(effects[arm])["inconclusive"]
                            for arm in ("base", "measure", "calibrate", "split")
                        },
                        **results["measure", "calibrate"],
                        recommendation=recommendation(results),
                    )
                )
    write(folder / "summary.csv", summaries)
    write(folder / "contrasts.csv", contrasts)
    write(folder / "primary.csv", primary)
    print(len(summaries), "arm summaries,", len(contrasts), "contrasts,", FAMILY, "primary")


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))
