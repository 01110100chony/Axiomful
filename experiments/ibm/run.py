"""Replay all fixed IBM experiments offline from packed per-shot data."""

import argparse
from collections import defaultdict
import csv
from fractions import Fraction as F
import hashlib
from pathlib import Path

from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom_portable import verify as v
from .archive import COLUMNS, DEVICES, OUT, compare, csv_bytes, decode, json_bytes, require
from .design import (
    MIXTURES,
    Snapshot,
    archive_interval,
    decimal,
    fisher,
    inversion,
    match,
    metrics,
    mix,
)

PROTOCOL = "aa8182d5585c7ee051bfc86f6cdd4c482f65fe67c156a80dc98f6c85452f3357"
DATA = "b89e50a47ae2826928d54ceaf030e684339e1968b9f487ae379de98baf144fa9"


def read_records():
    path = OUT / "shots.csv"
    require(hashlib.sha256(path.read_bytes()).hexdigest() == DATA, "shot digest")
    records = []
    with path.open(encoding="ascii", newline="") as f:
        rows = csv.DictReader(f)
        require(tuple(rows.fieldnames) == COLUMNS, "shot header")
        for row in rows:
            n = int(row["shots"])
            records.append(
                Snapshot(
                    row["path"],
                    row["basis"],
                    row["chain"],
                    decode(row["zero"], n),
                    decode(row["one"], n),
                )
            )
    require(len(records) == len({r.path for r in records}) == 352, "incomplete archive")
    for device, (_, count, total) in DEVICES.items():
        jobs = [r for r in records if r.backend == device]
        require(len(jobs) == count and 4 * sum(r.n for r in jobs) == total, device)
    return records


def binary(y, n, cal):
    a, b, m = cal
    counts = {"y": [y, n - y], "cal": [[a, b], [m - a, m - b]]}
    try:
        proof, bounds = infer(counts, 0, region="binary")
    except InferenceError as exc:
        if "infeasible binary projection" not in str(exc):
            raise
        return None, None
    require(proof["version"] == v.BINARY and v.verify(proof, counts) == bounds, "proof mismatch")
    return proof, bounds


def evaluate(job, cal_job, cal, arm, percent, y, k, family=0):
    n = job.n
    a, b, m = cal
    truth = F(percent, 100)
    proof, bounds = binary(y, n, cal)
    inv = inversion(y, n, cal)
    row = dict(
        path=job.path,
        backend=job.backend,
        basis=job.basis,
        calibration=cal_job.path,
        arm=arm,
        x_percent=percent,
        n=n,
        y=y,
        m=m,
        a=a,
        b=b,
        chosen_zero=k,
        raw_wrong=int((2 * y > n) != (percent > 50)),
        inverse="" if inv is None else str(inv),
        inverse_wrong="" if inv is None else int((2 * inv > 1) != (percent > 50)),
        shift="",
        fisher_p="",
        rejected="",
        sha256="" if proof is None else proof["sha256"],
    )
    if family:
        ref = a if percent == 100 else b
        p = fisher(ref, m, y, n)
        row.update(
            shift=str(F(y, n) - F(ref, m)), fisher_p=decimal(p), rejected=int(20 * family * p <= 1)
        )
    yield dict(row, method="binary", **metrics(bounds, truth))
    if arm == "randomized":
        for penalty in (5, 13):
            bounds = archive_interval(y, n, cal, penalty)
            yield dict(row, method=f"archive_{penalty}", sha256="", **metrics(bounds, truth))


def experiment(records):
    pairs = match(records)
    for job in records:
        normal, source = job.split(False)
        for percent, i in ((0, 1), (100, 0)):
            y = source[i].count("0")
            k = 0 if i else job.n
            yield from evaluate(job, job, normal, "pure", percent, y, k, 2 * len(records))
            if job.path in pairs:
                other = pairs[job.path]
                yield from evaluate(
                    job, other, other.split(False)[0], "transfer", percent, y, k, 2 * len(pairs)
                )
        selectors = job.selectors()
        for arm in ("ordered", "randomized"):
            cal, hold = job.split(arm == "randomized")
            for percent in MIXTURES:
                y, k = mix(hold, selectors, percent)
                yield from evaluate(job, job, cal, arm, percent, y, k)


def describe(rows, *, interval_only=False):
    widths = [F(r["high"]) - F(r["low"]) for r in rows if r["low"] != ""]
    refused = len(rows) - len(widths)
    inconclusive = sum(r["verdict"] == "inconclusive" for r in rows)
    issued = len(widths) - inconclusive
    wrong = sum(r["wrong"] for r in rows)
    common = dict(
        cases=len(rows),
        covered=sum(r["covered"] for r in rows),
        mean_width=decimal(sum(widths, F()) / len(widths)) if widths else None,
        issued=issued,
        refused=refused,
        inconclusive=inconclusive,
        wrong=wrong,
        wrong_given_issued=decimal(F(wrong, issued)) if issued else None,
    )
    if interval_only:
        return common
    tested = [r for r in rows if r["shift"] != ""]
    return dict(
        **common,
        raw_wrong=sum(r["raw_wrong"] for r in rows),
        inverse_wrong=sum(r["inverse_wrong"] or 0 for r in rows),
        inverse_abstained=sum(r["inverse"] == "" for r in rows),
        rejections=sum(r["rejected"] for r in tested) if tested else None,
        max_absolute_shift=decimal(max(abs(F(r["shift"])) for r in tested)) if tested else None,
    )


def paired(rows):
    lookup = {(r["path"], r["x_percent"], r["arm"]): r for r in rows if r["method"] == "binary"}
    results = {}
    for old, new in (("pure", "transfer"), ("ordered", "randomized")):
        matched = [(lookup[j, x, old], r) for (j, x, a), r in lookup.items() if a == new]
        results[new] = dict(
            reference=old,
            matched=len(matched),
            initial_covered=sum(a["covered"] for a, b in matched),
            lost=sum(a["covered"] > b["covered"] for a, b in matched),
            gained=sum(a["covered"] < b["covered"] for a, b in matched),
        )
    results["transfer"]["unmatched_snapshots"] = (
        sum(k[-1] == "pure" for k in lookup) // 2 - results["transfer"]["matched"] // 2
    )
    return results


def table(rows):
    return csv_bytes([rows[0].keys(), *(row.values() for row in rows)])


def report(rows):
    groups = defaultdict(list)
    for item in rows:
        for stratum in ("all", item["backend"], item["basis"]):
            for x in ("all", str(item["x_percent"])):
                groups[item["arm"], item["method"], stratum, x].append(item)
    breakdown = [
        dict(arm=a, method=m, stratum=s, x_percent=x, **describe(g))
        for (a, m, s, x), g in sorted(groups.items())
    ]
    totals = {f"{a}/{m}": describe(g) for (a, m, s, x), g in groups.items() if s == x == "all"}
    return dict(
        paired=paired(rows),
        results=totals,
        protocol_sha256=PROTOCOL,
        shots_sha256=DATA,
        hardware_shots=3779584,
        scope="Command labels only. Constructed mixtures. No hardware risk certification.",
    ), breakdown


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    require(
        hashlib.sha256(Path(__file__).with_name("PROTOCOL.md").read_bytes()).hexdigest()
        == PROTOCOL,
        "protocol digest",
    )
    records = read_records()
    rows = list(experiment(records))
    summary, breakdown = report(rows)
    # Deterministic example chosen by path, before ranking any outcome.
    r = next(r for r in rows if r["arm"] == "pure" and r["x_percent"] == 100)
    proof, _ = binary(r["y"], r["n"], (r["a"], r["b"], r["m"]))
    require(proof is not None, "first example infeasible")
    compare(
        {
            "cases.csv": table(rows),
            "breakdown.csv": table(breakdown),
            "summary.json": json_bytes(summary),
            "certificate.json": json_bytes(proof),
            "counts.json": json_bytes(proof["counts"]),
        },
        args.write,
    )
    print(summary["paired"])


if __name__ == "__main__":
    main()
