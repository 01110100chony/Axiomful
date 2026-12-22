"""Paired analysis of audited out-of-sample choices. Standard library only."""

from collections import Counter
import csv
from fractions import Fraction as F
import gzip
import hashlib
import io
import json
from pathlib import Path
import runpy
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
stats = runpy.run_path(str(HERE.parent / "acquisition/summarize.py"))
require = stats["require"]
PRIMARY = ("measure", "calibrate", "protected_balance")
FAMILY = len(PRIMARY) * len(CFG["primary"])


def load_groups(folder, report, name):
    data = gzip.decompress((folder / (name + ".csv.gz")).read_bytes())
    require(
        hashlib.sha256(data).hexdigest() == report["cells"][name]["csv_sha256"], "unaudited data"
    )
    rows = csv.DictReader(io.StringIO(data.decode("utf8")))
    groups = {p: {} for p in ["adaptive", *CFG["comparators"]]}
    for i in range(CFG["runs"]):
        for policy in groups:
            row = next(rows)
            require(row["policy"] == policy and int(row["replica"]) == i, "missing pair")
            if row["decision"] == "failed":
                continue
            groups[policy][i] = dict(
                action=row["action"],
                reason=row["reason"],
                spend=int(row["spend"]),
                covered=int(row["covered"]),
                wrong=int(row["wrong"]),
                width=float(row["width"]),
                inconclusive=int(row["decision"] == "inconclusive"),
                decision=row["decision"],
            )
    require(next(rows, None) is None, "extra rows")
    return groups


def summarize(g):
    counts = Counter(r["action"] for r in g.values())
    decisions = Counter(r["decision"] for r in g.values())
    return dict(
        verified=len(g),
        failures=CFG["runs"] - len(g),
        stop=counts["stop"],
        measure=counts["measure"],
        calibrate=counts["calibrate"],
        fallback=sum(r["reason"] in ("tie", "loose_witness") for r in g.values()),
        mean_cost=fmean(r["spend"] for r in g.values()) if g else None,
        mean_width=fmean(r["width"] for r in g.values()) if g else None,
        covered=sum(r["covered"] for r in g.values()),
        wrong=sum(r["wrong"] for r in g.values()),
        false_above=sum(r["wrong"] and r["decision"] == "above" for r in g.values()),
        false_below=sum(r["wrong"] and r["decision"] == "at_or_below" for r in g.values()),
        above=decisions["above"],
        at_or_below=decisions["at_or_below"],
        inconclusive=decisions["inconclusive"],
    )


def efficiency(groups):
    states = Counter()
    for i, r in groups["adaptive"].items():
        if r["action"] == "stop":
            continue
        alt = "protected_" + ("measure" if r["action"] == "calibrate" else "calibrate")
        if i in groups[alt]:
            states[r["inconclusive"], groups[alt][i]["inconclusive"]] += 1
    return dict(
        only_chosen=states[0, 1], only_other=states[1, 0], neither=states[1, 1], both=states[0, 0]
    )


def decision(primary):
    checks = {}
    for cell, better, worse in (
        ("broad", "calibrate", "measure"),
        ("reverse", "measure", "calibrate"),
    ):

        def clears(policy, cutoff):
            row = primary[cell, policy]
            if row["support"] == "suppressed":
                return False
            low, _ = stats["difference_bounds"](
                row["wins_B"], row["losses_B"], row["pairs"], FAMILY
            )
            return low > cutoff

        checks[cell] = dict(
            beats_worse=clears(worse, F(1, 20)),
            preserves_better=clears(better, F(-1, 20)),
            beats_protected_balance=clears("protected_balance", F(0)),
        )
    return dict(
        checks=checks,
        practical_replacement=all(
            v["beats_worse"] and v["preserves_better"] for v in checks.values()
        ),
        added_value=all(v["beats_protected_balance"] for v in checks.values()),
    )


def analyze(folder):
    report = json.loads((folder / "audit.json").read_bytes())
    require(
        report["inputs"]
        == {
            p: hashlib.sha256((HERE / p).read_bytes()).hexdigest()
            for p in ("protocol.json", "PROTOCOL.md")
        },
        "protocol mismatch",
    )
    summaries, comparisons, choices = [], [], []
    primary = {}
    for label, _, n, k, v, t, cost in CFG["cases"]:
        groups = load_groups(folder, report, label)
        key = dict(cell=label, n=n, k=k, truth=v, threshold=t, cost=cost)
        for name, g in groups.items():
            summaries.append(dict(**key, policy=name, **summarize(g)))
        choices.append(dict(**key, **summarize(groups["adaptive"]), **efficiency(groups)))
        for name in CFG["comparators"]:
            prespecified = label in CFG["primary"] and name in PRIMARY
            contrast = stats["paired"](
                groups[name], groups["adaptive"], FAMILY if prespecified else 1, CFG["runs"]
            )
            entry = dict(cell=label, A=name, B="adaptive", **contrast)
            comparisons.append(entry)
            if prespecified:
                primary[label, name] = entry
        for a in ("measure", "calibrate", "balance"):
            b = "protected_" + a
            comparisons.append(
                dict(cell=label, A=a, B=b, **stats["paired"](groups[a], groups[b], 1, CFG["runs"]))
            )
    for path, rows in (
        ("summary", summaries),
        ("contrasts", comparisons),
        ("choices", choices),
        ("primary", list(primary.values())),
    ):
        stats["write"](folder / (path + ".csv"), rows)
    result = decision(primary)
    (folder / "criteria.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result))


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))
