"""Verify the four score inputs and prove every scientific outcome from subject data."""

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
BASE = runpy.run_path(str(HERE.parent / "frequencies/audit.py"))
V = BASE["V"]
require, fields = V["require"], V["fields"]
CFG, ARMS, ACTIONS = D["CFG"], D["ARMS"], D["ACTIONS"]
T, B = D["T"], D["B"]
THETA_TARGET = D["TARGET"]
RATE = F(CFG["alpha"]) / 2


def prefix(proof, counts):
    if BASE["failed"](proof):
        fields(proof, "error")
        return None
    limits = V["_verify"](proof, counts, prefix=True)
    require(proof["target"] == THETA_TARGET and F(*proof["alpha"]) == RATE, "wrong analysis")
    return limits


def verify_score(item, table):
    if BASE["failed"](item):
        fields(item, "error action")
        require(item["action"] == "measure", "unexpected failure policy")
        return "measure", True
    fields(item, "forecasts ticks action")
    fields(item["forecasts"], "measure calibrate")
    scores = {}
    for action in ACTIONS:
        expected = V["project_counts"](table, action, B, B // 4)
        scores[action] = V["forecast_ticks"](
            table, item["forecasts"][action], action, THETA_TARGET, RATE, T, expected
        )
    # Fixed equal spend, equal protection and equal initial investment.
    action = "measure" if scores["measure"] >= scores["calibrate"] else "calibrate"
    require(
        item["action"] == action and V["digest"](scores) == V["digest"](item["ticks"]),
        "wrong scores or action",
    )
    return action, False


def verify_trial(row, i):
    fields(row, "replica world subject donor initial reference choices increments ends")
    require(type(row["replica"]) is int and row["replica"] == i, "wrong trial")
    world = row["world"]
    theta = D["world"](world)[3]
    a, d = row["subject"], row["donor"]
    for table in (a, d):
        require(
            V["dimensions"](table) == (4, 4)
            and sum(table["y"]) == D["N"]
            and all(sum(col) == D["K"] // 4 for col in zip(*table["cal"])),
            "incorrect baseline sizes",
        )
    first = prefix(row["initial"], a)
    pending = first is not None and V["decide"](*first, T) == "inconclusive"
    fields(row["increments"], "measure calibrate")
    # Both branches must extend the original subject. No donor data are pooled.
    ends = {action: BASE["extend"](a, action, row["increments"][action]) for action in ACTIONS}
    verified = int(first is not None)
    errors = 1 - verified
    projections = fallbacks = 0
    matched = False
    actions = {}
    failed = {}
    outcomes = {}
    wrong = 0
    if not pending:
        fields(row["choices"], "")
        fields(row["ends"], "")
        require(row["reference"] is None, "unexpected reference")
        key = "stop" if first is not None else "failed"
        outcomes[key] = BASE["classify"](first, theta)
        wrong = int(outcomes[key]["wrong"] or 0)
        actions = dict.fromkeys(ARMS, key)
    else:
        fields(row["choices"], "own main cal donor")
        fields(row["ends"], "measure calibrate")
        donor = prefix(row["reference"], d)
        verified += int(donor is not None)
        errors += int(donor is None)
        matched = donor is not None and V["decide"](*donor, T) == "inconclusive"
        for name in ARMS:
            # Deliberately reconstruct each source here, independently of sources().
            table = dict(
                y=(a if name in ("own", "main") else d)["y"],
                cal=(a if name in ("own", "cal") else d)["cal"],
            )
            actions[name], failed[name] = verify_score(row["choices"][name], table)
            if failed[name]:
                fallbacks += 1
                errors += 1
            else:
                projections += 2
        for action in ACTIONS:
            limits = prefix(row["ends"][action], ends[action])
            verified += int(limits is not None)
            errors += int(limits is None)
            outcomes[action] = BASE["classify"](limits, theta)
            wrong += int(outcomes[action]["wrong"] or 0)
    correct = [r["correct"] for r in outcomes.values()]
    result = {}
    for name in ARMS:
        action = actions[name]
        outcome = outcomes[action]
        missed = ""
        if pending and "" not in correct:
            missed = max(correct) - outcome["correct"]
        result[name] = dict(
            replica=i,
            world=world,
            arm=name,
            pending=int(pending),
            matched=int(matched),
            action=action,
            fallback=int(failed.get(name, False)),
            spend=B if pending else 0,
            foregone=missed,
            **outcome,
        )
    return result, dict(
        verified=verified + projections,
        projections=projections,
        failures=errors,
        fallbacks=fallbacks,
        wrong_proofs=wrong,
        pending=int(pending),
        matched=int(matched),
    )


def parse(line):
    require(0 < len(line) <= V["MAX_BYTES"], "bad record size")
    return json.loads(
        line,
        object_pairs_hook=V["unique"],
        parse_float=V["invalid_number"],
        parse_constant=V["invalid_number"],
    )


def audit_part(job):
    folder, label = job
    records = hashlib.sha256()
    data = io.StringIO(newline="")
    totals = {}
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["per_shard"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            records.update(line)
            results, stats = verify_trial(parse(line), i)
            for k, value in stats.items():
                totals[k] = totals.get(k, 0) + value
            if not i:
                writer = csv.DictWriter(data, fieldnames=list(results["own"]))
                writer.writeheader()
            writer.writerows(results.values())
        require(not f.read(1), "extra records")
    raw = data.getvalue().encode()
    (folder / (label + ".csv.gz")).write_bytes(gzip.compress(raw, mtime=0))
    print(label, "checked", flush=True)
    return label, dict(
        **totals, records_sha256=records.hexdigest(), csv_sha256=hashlib.sha256(raw).hexdigest()
    )


def single(folder, label, i):
    require(label in D["labels"]() and 0 <= i < CFG["per_shard"], "bad record index")
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for _ in range(i + 1):
            line = f.readline(V["MAX_BYTES"] + 1)
    results, stats = verify_trial(parse(line), i)
    print(
        json.dumps(
            dict(
                shard=label,
                replica=i,
                **stats,
                arms={
                    name: {key: r[key] for key in ("action", "decision", "correct", "fallback")}
                    for name, r in results.items()
                },
            ),
            indent=2,
        )
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--record", nargs=2, metavar=("SHARD", "INDEX"))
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
    if args.record:
        return single(args.folder, args.record[0], int(args.record[1]))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        reports = dict(pool.map(audit_part, [(args.folder, label) for label in labels]))
    report = dict(
        inputs=env["inputs"],
        cells=reports,
        trials=len(labels) * CFG["per_shard"],
        **{
            key: sum(r[key] for r in reports.values())
            for key in (
                "verified",
                "projections",
                "failures",
                "fallbacks",
                "wrong_proofs",
                "pending",
                "matched",
            )
        },
    )
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print({k: v for k, v in report.items() if k not in ("inputs", "cells")})


if __name__ == "__main__":
    main()
