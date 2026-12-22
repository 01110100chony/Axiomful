"""Verify the design, forecasts, assignments, increments and both endpoints without a solver."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import runpy

A = runpy.run_path(str(Path(__file__).with_name("archive.py")))
D, V, BASE, CFG = A["D"], A["V"], A["BASE"], A["CFG"]
require, fields = V["require"], V["fields"]
STATS = ("verified", "failures", "pending", "projections", "attempts", "terminals")


def extend(counts, action, inc, b):
    def add(old, new, total):
        V["vector"](new, 4, "block")
        require(sum(V["integer"](k, total, "block") for k in new) == total, "wrong block size")
        return [x + y for x, y in zip(old, new, strict=True)]

    if action == "measure":
        fields(inc, "y")
        return dict(counts, y=add(counts["y"], inc["y"], b))
    fields(inc, "cal")
    for row in V["vector"](inc["cal"], 4, "cal"):
        V["vector"](row, 4, "cal row")
    columns = [
        add(x, list(y), b // 4) for x, y in zip(zip(*counts["cal"]), zip(*inc["cal"]), strict=True)
    ]
    return dict(counts, cal=list(map(list, zip(*columns))))


def verify_trial(r, i, split, model):
    fields(r, "replica split indices order counts plan baseline actions increments ends")
    require(
        r["split"] == split
        and type(r["replica"]) is int
        and r["replica"] == i
        and (split == "validation") == (model is not None),
        "wrong trial",
    )
    n, k, b, name, _, theta = D["scenario"](split, r["indices"])
    order = V["vector"](r["order"], 4, "order")
    require(
        sorted(V["integer"](j, 3, "row") for j in order) == list(range(4)), "invalid permutation"
    )
    c = r["counts"]
    require(
        V["dimensions"](c) == (4, 4)
        and sum(c["y"]) == n
        and all(sum(col) == k // 4 for col in zip(*c["cal"])),
        "wrong baseline",
    )
    fields(r["increments"], "measure calibrate")
    future = {a: extend(c, a, r["increments"][a], b) for a in D["ACTIONS"]}
    stats = dict.fromkeys(STATS, 0)
    p = r["plan"]
    limits = None
    if BASE["failed"](p):
        fields(p, "error")
        stats["failures"] += 1
    else:
        require(
            p["version"] == "axiom/triage-1"
            and p["initial"]["target"] == CFG["target"]
            and p["initial"].get("region", {}).get("mode") == CFG["region"]
            and p["budget"] == p["calibration_cap"] == b
            and p["calibration_cost"] == CFG["cost"]
            and F(*p["alpha"]) == D["ALPHA"]
            and p["threshold"] == CFG["threshold"],
            "wrong plan design",
        )
        limits = V["verify_plan"](p, c)
        stats.update(
            verified=1,
            projections=len(p["forecasts"]),
            attempts=int(p["request"]["numerical"]["attempted"]),
        )
    x, actions = D["allocation"](p, model)
    require(
        V["digest"](actions) == V["digest"](r["actions"])
        and V["digest"](x) == V["digest"](r["baseline"]),
        "invalid assignment",
    )
    pending = actions["triage"] in D["ACTIONS"]
    require(
        pending == (limits is not None and V["decide"](*limits, D["T"]) == "inconclusive"),
        "wrong shared gate",
    )
    stats["pending"] = int(pending)
    fields(r["ends"], "measure calibrate" if pending else "")
    outcomes = {}
    if pending:
        for action, proof in r["ends"].items():
            if BASE["failed"](proof):
                fields(proof, "error")
                stats["failures"] += 1
                bounds = None
            else:
                bounds = V["_verify"](
                    proof, future[action], prefix=True, frozen=p["initial"]["region"]
                )
                require(
                    proof["target"] == CFG["target"] and F(*proof["alpha"]) == D["ALPHA"] / 2,
                    "wrong endpoint design",
                )
                stats["terminals"] += 1
            outcomes[action] = BASE["classify"](bounds, theta)
    else:
        outcomes[actions["triage"]] = BASE["classify"](limits, theta)
    stats["verified"] += stats["projections"] + stats["terminals"] + stats["attempts"]
    return dict(
        replica=i,
        split=split,
        response=name,
        indices=r["indices"],
        budget=b,
        pending=pending,
        actions=actions,
        baseline=x,
        outcomes=outcomes,
    ), stats


def parse(line):
    require(0 < len(line) <= V["MAX_BYTES"], "wrong size")
    return json.loads(
        line,
        object_pairs_hook=V["unique"],
        parse_float=V["invalid_number"],
        parse_constant=V["invalid_number"],
    )


def audit_part(job):
    folder, split, label, model = job
    raw = hashlib.sha256()
    output = bytearray()
    totals = dict.fromkeys(STATS, 0)
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["per_shard"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            raw.update(line)
            result, stats = verify_trial(parse(line), i, split, model)
            for key in totals:
                totals[key] += stats[key]
            output.extend(
                (json.dumps(result, separators=(",", ":"), allow_nan=False) + "\n").encode()
            )
        require(not f.read(1), "extra subjects")
    (folder / (label + ".verified.gz")).write_bytes(gzip.compress(bytes(output), mtime=0))
    return label, dict(
        **totals, records_sha256=raw.hexdigest(), verified_sha256=hashlib.sha256(output).hexdigest()
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--development", type=Path)
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--record", nargs=2, metavar=("SHARD", "INDEX"))
    args = p.parse_args()
    env = json.loads((args.folder / "environment.json").read_bytes())
    split = env["split"]
    require(
        (split == "validation") == (args.development is not None),
        "supply --development only when auditing validation",
    )
    model = A["bound_model"](args.folder, args.development) if args.development else None
    labels = D["labels"](split)
    require(
        env["inputs"] == D["inputs"](model)
        and set(env["cells"]) == set(labels)
        and all(env["cells"][s]["spawn_key"] == [i] for i, s in enumerate(labels)),
        "design mismatch",
    )
    require(
        {p.name.removesuffix(".jsonl.gz") for p in args.folder.glob("*.jsonl.gz")} == set(labels),
        "wrong streams",
    )
    if args.record:
        label, i = args.record[0], int(args.record[1])
        require(label in labels and 0 <= i < CFG["per_shard"], "invalid index")
        with gzip.open(args.folder / (label + ".jsonl.gz"), "rb") as f:
            for _ in range(i + 1):
                line = f.readline(V["MAX_BYTES"] + 1)
        print(json.dumps(verify_trial(parse(line), i, split, model)[0], indent=2))
        return
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        cells = dict(pool.map(audit_part, [(args.folder, split, s, model) for s in labels]))
    totals = dict(
        trials=len(labels) * CFG["per_shard"],
        **{k: sum(c[k] for c in cells.values()) for k in STATS},
    )
    A["save"](
        args.folder / "audit.json", dict(split=split, inputs=env["inputs"], cells=cells, **totals)
    )
    print(split, totals)


if __name__ == "__main__":
    main()
