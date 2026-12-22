"""Recompute protected choices and paired outcomes with isolated standard Python."""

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
D = runpy.run_path(str(HERE / "design.py"))
V = runpy.run_path(str(HERE.parents[1] / "standalone/verify.py"))
require, fields = V["require"], V["fields"]
CFG = D["CFG"]
B, C, ALPHA, T = D["B"], D["C"], D["ALPHA"], D["T"]
ACTIONS = D["ACTIONS"]


def failed(obj):
    if type(obj) is dict and "error" in obj:
        require(type(obj["error"]) is str and obj["error"], "empty diagnostic")
        return True
    return False


def baseline(data):
    if failed(data):
        fields(data, "error counts")
        counts = data["counts"]
        limits, actions, proofs = None, {}, 0
    else:
        fields(data, "plan points contrast sensitivity")
        p = data["plan"]
        limits = V["verify_plan"](p)
        require(
            p["version"] == "axiom/resolution-1"
            and p["budget"] == p["calibration_cap"] == B
            and p["calibration_cost"] == C
            and p["threshold"] == CFG["threshold"]
            and F(*p["alpha"]) == ALPHA
            and p["initial"]["target"] == D["TARGET"],
            "wrong design",
        )
        first = p["initial"]
        counts = first["counts"]
        contrast = V["contrast_request"](first, limits, T, B, C)
        sensitivity = V["allocation"](first, limits, data["points"], T, B, C)
        for name, req in (("contrast", contrast), ("sensitivity", sensitivity)):
            require(V["digest"](req) == V["digest"](data[name]), "different " + name + " request")
        actions = dict(
            resolution=p["request"]["action"],
            contrast=contrast["action"],
            sensitivity=sensitivity["action"],
        )
        require(len({a == "stop" for a in actions.values()}) == 1, "inconsistent stop")
        proofs = 1 + len(p["forecasts"])
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == D["N"]
        and all(sum(col) == D["K"] // 4 for col in zip(*counts["cal"])),
        "wrong baseline",
    )
    return counts, limits, actions, proofs


def extend(counts, action, inc):
    def add(old, extra, size):
        V["vector"](extra, 4, "increment")
        require(
            sum(V["integer"](k, B, "increment") for k in extra) == size, "wrong increment total"
        )
        return [x + y for x, y in zip(old, extra, strict=True)]

    if action == "measure":
        fields(inc, "y")
        return dict(y=add(counts["y"], inc["y"], B), cal=counts["cal"])
    fields(inc, "cal")
    for row in V["vector"](inc["cal"], 4, "cal"):
        V["vector"](row, 4, "cal row")
    cols = [
        add(old, list(extra), B // (4 * C))
        for old, extra in zip(zip(*counts["cal"]), zip(*inc["cal"]), strict=True)
    ]
    return dict(y=counts["y"], cal=list(map(list, zip(*cols))))


def classify(limits, theta):
    if limits is None:
        return dict(
            decision="failed", lower="", upper="", covered="", wrong="", correct="", width=""
        )
    lo, hi = limits
    decision = V["decide"](lo, hi, T)
    correct = decision == ("above" if theta > T else "at_or_below")
    return dict(
        decision=decision,
        lower=str(lo),
        upper=str(hi),
        covered=int(lo <= theta <= hi),
        wrong=int(not correct and decision != "inconclusive"),
        correct=int(correct),
        width=float(hi - lo),
    )


def verify_trial(row, i):
    fields(row, "replica world subject donor increments fixed protected")
    require(type(row["replica"]) is int and row["replica"] == i, "replica mismatch")
    world = row["world"]
    _, _, _, theta = D["world"](world)
    counts, initial, actions, n = baseline(row["subject"])
    _, _, donor, m = baseline(row["donor"])
    verified = n + m
    errors = int(n == 0) + int(m == 0)
    projections = max(0, n - 1) + max(0, m - 1)
    for name in ("increments", "fixed", "protected"):
        fields(row[name], "measure calibrate")
    finals = {}
    for a in ACTIONS:
        end = extend(counts, a, row["increments"][a])
        if actions.get("resolution") == a:
            V["check_extension"](row["subject"]["plan"], end)
        for name in ("fixed", "protected"):
            p = row[name][a]
            if failed(p):
                fields(p, "error")
                errors += 1
                finals[name, a] = None
                continue
            prefix = name == "protected"
            finals[name, a] = V["_verify"](p, end, prefix=prefix)
            require(
                p["target"] == D["TARGET"]
                and F(*p["alpha"]) == (ALPHA / 2 if prefix else ALPHA)
                and p["design"] == ("two_prefix" if prefix else "fixed_multinomial"),
                "wrong terminal analysis",
            )
            verified += 1
    stopped = actions.get("resolution") == "stop"
    values = [classify(finals["protected", a], theta)["correct"] for a in ACTIONS]
    results = {}
    for name in D["POLICIES"]:
        if name.startswith("fixed_"):
            a = name.removeprefix("fixed_")
            lim = finals["fixed", a]
        else:
            a = actions.get(name, name.removeprefix("protected_"))
            if not actions:
                a = "failed"
            elif stopped:
                a = "stop"
            lim = finals["protected", a] if a in ACTIONS else initial
        info = classify(lim, theta)
        missed = ""
        if a in ACTIONS and not name.startswith("fixed_") and "" not in values:
            missed = max(values) - info["correct"]
        results[name] = dict(
            replica=i,
            world=world,
            policy=name,
            action=a,
            donor_action=donor.get(name, ""),
            spend=B if a in ACTIONS else 0,
            foregone=missed,
            **info,
        )
    return results, verified, projections, errors


def audit_part(job):
    folder, label = job
    records = hashlib.sha256()
    data = io.StringIO(newline="")
    verified = projections = failures = 0
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["per_shard"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            require(0 < len(line) <= V["MAX_BYTES"], "bad record size")
            records.update(line)
            row = json.loads(
                line,
                object_pairs_hook=V["unique"],
                parse_float=V["invalid_number"],
                parse_constant=V["invalid_number"],
            )
            results, n, m, e = verify_trial(row, i)
            verified += n
            projections += m
            failures += e
            if not i:
                writer = csv.DictWriter(data, fieldnames=list(results["resolution"]))
                writer.writeheader()
            writer.writerows(results.values())
        require(not f.read(1), "extra records")
    raw = data.getvalue().encode()
    (folder / (label + ".csv.gz")).write_bytes(gzip.compress(raw, mtime=0))
    print(label, "checked", flush=True)
    return label, dict(
        verified=verified,
        projections=projections,
        failures=failures,
        records_sha256=records.hexdigest(),
        csv_sha256=hashlib.sha256(raw).hexdigest(),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    env = json.loads((args.folder / "environment.json").read_bytes())
    labels = D["labels"]()
    require(
        env["inputs"] == D["inputs"]()
        and set(labels) == env["cells"].keys()
        and all(env["cells"][label]["spawn_key"] == [j] for j, label in enumerate(labels)),
        "design mismatch",
    )
    require(
        {p.name.removesuffix(".jsonl.gz") for p in args.folder.glob("*.jsonl.gz")} == set(labels),
        "wrong streams",
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        reports = dict(pool.map(audit_part, [(args.folder, label) for label in labels]))
    report = dict(
        inputs=env["inputs"],
        cells=reports,
        trials=len(labels) * CFG["per_shard"],
        **{
            key: sum(r[key] for r in reports.values())
            for key in ("verified", "projections", "failures")
        },
    )
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print({k: v for k, v in report.items() if k not in ("inputs", "cells")})


if __name__ == "__main__":
    main()
