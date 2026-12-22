"""Audit proofs, recompute actions and reconstruct the paired outcomes under -I -S."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from fractions import Fraction as F
import gzip
import hashlib
import io
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
require = V["require"]
ACTIONS = ("measure", "calibrate")
POLICIES = ("adaptive", *CFG["comparators"])


def terminal(counts, inc, action, cost):
    y, cal = counts["y"], counts["cal"]
    budget = CFG["budget"]

    def add(old, block, size):
        V["vector"](block, 4, "increment")
        require(sum(V["integer"](k, budget, "increment") for k in block) == size, "increment total")
        return [a + b for a, b in zip(old, block, strict=True)]

    if action == "measure":
        V["fields"](inc, "y")
        return dict(y=add(y, inc["y"], budget), cal=cal)
    V["fields"](inc, "cal")
    for row in V["vector"](inc["cal"], 4, "cal"):
        V["vector"](row, 4, "cal row")
    cols = [
        add(a, list(b), budget // (4 * cost))
        for a, b in zip(zip(*cal), zip(*inc["cal"]), strict=True)
    ]
    return dict(y=y, cal=list(map(list, zip(*cols))))


def failed(obj):
    if type(obj) is dict and "error" in obj:
        V["fields"](obj, "error")
        require(type(obj["error"]) is str and obj["error"], "empty failure")
        return True
    return False


def verify_trial(row, case, i):
    label, _, n, k, truth, threshold, cost = case
    V["fields"](
        row,
        "cell replica counts plan base increments measure calibrate protected_measure protected_calibrate",
    )
    require(
        row["cell"] == label and type(row["replica"]) is int and row["replica"] == i,
        "wrong identity",
    )
    counts = row["counts"]
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == n
        and all(sum(col) == k // 4 for col in zip(*counts["cal"])),
        "incorrect starting design",
    )
    alpha = F(CFG["alpha"])
    V["fields"](row["increments"], "measure calibrate")
    ends = {a: terminal(counts, row["increments"][a], a, cost) for a in ACTIONS}
    limits = {}
    for name in ("base", "measure", "calibrate", "protected_measure", "protected_calibrate"):
        p = row[name]
        if failed(p):
            limits[name] = None
            continue
        prefix = name.startswith("protected_")
        external = counts if name == "base" else ends[name.removeprefix("protected_")]
        limits[name] = V["_verify"](p, external, prefix=prefix)
        require(
            p["target"] == CFG["target"]
            and F(*p["alpha"]) == alpha / (2 if prefix else 1)
            and p["design"] == ("two_prefix" if prefix else "fixed_multinomial"),
            "wrong proof parameters",
        )
    locked = row["plan"]
    active = None
    reason = "failed"
    if not failed(locked):
        initial = V["verify_plan"](locked, counts)
        require(
            locked["version"] == "axiom/plan-1"
            and locked["budget"] == CFG["budget"]
            and locked["calibration_cost"] == cost
            and locked["threshold"] == threshold
            and locked["initial"]["target"] == CFG["target"]
            and F(*locked["alpha"]) == alpha,
            "plan settings",
        )
        active = locked["request"]["action"]
        reason = locked["request"]["reason"]
        if active == "stop":
            for a in ACTIONS:
                limits["protected_" + a] = initial
        elif limits["protected_" + active] is not None:
            V["check_extension"](locked, ends[active])
    else:
        for a in ACTIONS:
            limits["protected_" + a] = None
    balance = "measure" if n <= cost * k else "calibrate"
    limits["balance"] = limits[balance]
    limits["protected_balance"] = limits["protected_" + balance]
    limits["adaptive"] = (
        None if active is None else (initial if active == "stop" else limits["protected_" + active])
    )
    t, v = F(threshold), F(truth)
    results = {}
    for name in POLICIES:
        bounds = limits[name]
        if name == "adaptive":
            action = active or "failed"
        elif name.startswith("protected_") and active in (None, "stop"):
            action = active or "failed"
        else:
            action = name.removeprefix("protected_")
            if action == "balance":
                action = balance
        spend = {
            "measure": CFG["budget"],
            "calibrate": 4 * cost * (CFG["budget"] // (4 * cost)),
        }.get(action, 0)
        rec = dict(
            replica=i,
            policy=name,
            action=action,
            reason=reason if name == "adaptive" else "",
            spend=spend,
            decision="failed",
            covered="",
            wrong="",
            width="",
            lower="",
            upper="",
        )
        if bounds is not None:
            lo, hi = bounds
            verdict = V["decide"](lo, hi, t)
            rec.update(
                lower=str(lo),
                upper=str(hi),
                width=float(hi - lo),
                covered=int(lo <= v <= hi),
                decision=verdict,
                wrong=int(verdict != "inconclusive" and (verdict == "above") != (v > t)),
            )
        results[name] = rec
    failures = sum(
        failed(row[key])
        for key in (
            "plan",
            "base",
            "measure",
            "calibrate",
            "protected_measure",
            "protected_calibrate",
        )
    )
    return results, failures


def audit_cell(job):
    folder, case = job
    label = case[0]
    data = io.StringIO(newline="")
    records = hashlib.sha256()
    errors = 0
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["runs"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            require(0 < len(line) <= V["MAX_BYTES"], "invalid record size")
            records.update(line)
            row = json.loads(
                line,
                object_pairs_hook=V["unique"],
                parse_constant=V["invalid_number"],
                parse_float=V["invalid_number"],
            )
            outcomes, failures = verify_trial(row, case, i)
            errors += failures
            if i == 0:
                writer = csv.DictWriter(data, fieldnames=list(outcomes["adaptive"]))
                writer.writeheader()
            writer.writerows(outcomes.values())
        require(not f.read(1), "extra rows")
    raw = data.getvalue().encode()
    (folder / (label + ".csv.gz")).write_bytes(gzip.compress(raw, mtime=0))
    print(label, "verified", flush=True)
    return label, dict(
        verified=6 * CFG["runs"] - errors,
        failures=errors,
        records_sha256=records.hexdigest(),
        csv_sha256=hashlib.sha256(raw).hexdigest(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    env = json.loads((args.folder / "environment.json").read_bytes())
    expected = {
        n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
        for n in ("protocol.json", "PROTOCOL.md")
    }
    require(env["inputs"] == expected, "protocol mismatch")
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        reports = dict(pool.map(audit_cell, [(args.folder, c) for c in CFG["cases"]]))
    report = dict(
        inputs=expected,
        cells=reports,
        verified=sum(c["verified"] for c in reports.values()),
        failures=sum(c["failures"] for c in reports.values()),
        trials=len(reports) * CFG["runs"],
    )
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(report["verified"], "proofs verified")


if __name__ == "__main__":
    main()
