"""Replay three complete adaptive paths per paired subject, without numerical libraries."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
BASE = runpy.run_path(str(HERE.parent / "frequencies/audit.py"))
V = BASE["V"]
require, fields = V["require"], V["fields"]
CFG, ACTIONS, ARMS = D["CFG"], D["ACTIONS"], D["ARMS"]
T, B, C, ALPHA, TARGET = (D[key] for key in ("T", "B", "C", "ALPHA", "TARGET"))


def verify_trial(row, i):
    fields(row, "replica world swap counts plans increments finals")
    require(type(row["replica"]) is int and row["replica"] == i, "unexpected trial index")
    theta = D["world"](row["world"])[3]
    V["integer"](row["swap"], 1, "permutation")
    counts = row["counts"]
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == D["N"]
        and all(sum(col) == D["K"] // 4 for col in zip(*counts["cal"])),
        "incorrect baseline sizes",
    )
    fields(row["increments"], "measure calibrate")
    ends = {a: BASE["extend"](counts, a, row["increments"][a]) for a in ACTIONS}
    for name in ("plans", "finals"):
        fields(row[name], " ".join(ARMS))
    results = {}
    stats = dict(verified=0, failures=0, attempts=0, projections=0, terminals=0)
    for arm in ARMS:
        p = row["plans"][arm]
        final = row["finals"][arm]
        if BASE["failed"](p):
            fields(p, "error")
            require(final is None, "unexpected extension")
            stats["failures"] += 1
            results[arm] = dict(
                action="failed", spend=0, rows=None, **BASE["classify"](None, theta)
            )
            continue
        require(
            p["version"] == "axiom/triage-1"
            and p["initial"]["target"] == TARGET
            and p["budget"] == p["calibration_cap"] == B
            and p["calibration_cost"] == C
            and p["threshold"] == D["THRESHOLD"]
            and F(*p["alpha"]) == ALPHA,
            "wrong design",
        )
        region = p["initial"].get("region")
        expected = V["region_definition"](
            counts, TARGET, arm, CFG["row"] if arm == "focus" else None
        )
        require(V["digest"](region) == V["digest"](expected), "wrong arm")
        req = p["request"]
        action = req["action"]
        if action in ACTIONS and not BASE["failed"](final):
            envelope = dict(
                version="axiom/adaptive-1", plan=p, plan_sha256=V["digest"](p), final=final
            )
            bounds = V["verify_adaptive"](
                envelope, ends[action], p, counts, row["increments"][action]
            )
            stats["terminals"] += 1
        else:
            bounds = V["verify_plan"](p, counts)
            if action in ACTIONS:
                fields(final, "error")
                stats["failures"] += 1
                bounds = None
            else:
                require(final is None, "unexpected terminal proof")
        stats["projections"] += len(p["forecasts"])
        stats["attempts"] += int(req["numerical"]["attempted"])
        stats["verified"] += 1
        results[arm] = dict(
            action=action,
            spend=req["spend"],
            rows=region["rows"] if region else None,
            **BASE["classify"](bounds, theta),
        )
    stats["verified"] += stats["projections"] + stats["terminals"] + stats["attempts"]
    return dict(replica=i, world=row["world"], swap=row["swap"], results=results), stats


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
    output = bytearray()
    totals = {}
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["per_shard"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            records.update(line)
            result, stats = verify_trial(parse(line), i)
            for k, v in stats.items():
                totals[k] = totals.get(k, 0) + v
            output.extend(
                (json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n").encode()
            )
        require(not f.read(1), "extra trials")
    (folder / (label + ".verified.gz")).write_bytes(gzip.compress(bytes(output), mtime=0))
    print(label, "checked", flush=True)
    return label, dict(
        **totals,
        records_sha256=records.hexdigest(),
        verified_sha256=hashlib.sha256(output).hexdigest(),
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
        and all(env["cells"][s]["spawn_key"] == [j] for j, s in enumerate(labels)),
        "design mismatch",
    )
    require(
        {p.name.removesuffix(".jsonl.gz") for p in args.folder.glob("*.jsonl.gz")} == set(labels),
        "wrong streams",
    )
    if args.record:
        label, i = args.record[0], int(args.record[1])
        require(label in labels and 0 <= i < CFG["per_shard"], "invalid record")
        with gzip.open(args.folder / (label + ".jsonl.gz"), "rb") as f:
            for _ in range(i + 1):
                line = f.readline(V["MAX_BYTES"] + 1)
        print(json.dumps(verify_trial(parse(line), i)[0], indent=2))
        return
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        cells = dict(pool.map(audit_part, [(args.folder, s) for s in labels]))
    summary = dict(
        trials=len(labels) * CFG["per_shard"],
        **{
            k: sum(part[k] for part in cells.values())
            for k in ("verified", "failures", "projections", "attempts", "terminals")
        },
    )
    report = dict(inputs=env["inputs"], cells=cells, **summary)
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(summary)


if __name__ == "__main__":
    main()
