"""Replay all assignments and observed or paired potential proofs with isolated Python."""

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
CFG, ARMS, ACTIONS = D["CFG"], D["ARMS"], D["ACTIONS"]
T, B, C, ALPHA, TARGET = (D[key] for key in ("T", "B", "C", "ALPHA", "TARGET"))


def reference_plan(p):
    """Reconstruct the incumbent using only the baseline and the same projections."""
    r = p["request"].copy()
    if "adjustment" in r:
        action = r.pop("adjustment")["reference_action"]
        r.update(
            action=action,
            reason="resolution_per_cost",
            main_draws=B if action == "measure" else 0,
            per_state=B // 4 if action == "calibrate" else 0,
        )
    return dict(p, version="axiom/triage-1", request=r)


def verify_trial(row, i, suite):
    fields(row, "replica suite world order counts plan actions increments ends")
    require(
        type(row["replica"]) is int and row["replica"] == i and suite == row["suite"], "wrong trial"
    )
    theta = D["world"](suite, row["world"])[1]
    order = V["vector"](row["order"], 4, "order")
    require(sorted(V["integer"](j, 3, "order") for j in order) == list(range(4)), "bad order")
    require(suite == "transfer" or order in ([0, 1, 2, 3], [3, 1, 2, 0]), "wrong reference swap")
    counts = row["counts"]
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == D["N"]
        and all(sum(col) == D["K"] // 4 for col in zip(*counts["cal"])),
        "wrong initial sizes",
    )
    fields(row["increments"], "measure calibrate")
    future = {a: BASE["extend"](counts, a, row["increments"][a]) for a in ACTIONS}
    p = row["plan"]
    stats = dict(verified=0, failures=0, projections=0, terminals=0, attempts=0, pending=0)
    pending = False
    scores = {}
    initial = None
    if BASE["failed"](p):
        fields(p, "error")
        stats["failures"] += 1
        actions = dict.fromkeys(ARMS, "failed")
    else:
        require(
            p["version"] == "axiom/adjusted-1"
            and p["initial"]["target"] == TARGET
            and p["initial"].get("region", {}).get("mode") == "cross"
            and p["budget"] == p["calibration_cap"] == B
            and p["calibration_cost"] == C
            and F(*p["alpha"]) == ALPHA
            and p["threshold"] == D["THRESHOLD"],
            "wrong design",
        )
        initial = V["verify_plan"](p, counts)
        req = p["request"]
        pending = req["action"] in ACTIONS
        require(pending == (V["decide"](*initial, T) == "inconclusive"), "wrong eligibility")
        stats.update(
            verified=1,
            projections=len(p["forecasts"]),
            pending=int(pending),
            attempts=int(req["numerical"]["attempted"]),
        )
        if pending:
            old = reference_plan(p)
            require(V["verify_plan"](old, counts) == initial, "different initial enclosure")
            actions = dict(
                triage=old["request"]["action"],
                adjusted=req["action"],
                measure="measure",
                calibrate="calibrate",
            )
            scores = req["resolution_ticks"]
        else:
            actions = dict.fromkeys(ARMS, req["action"])
    require(V["digest"](actions) == V["digest"](row["actions"]), "changed allocations")
    fields(row["ends"], "measure calibrate" if pending else "")
    outcomes = {}
    if pending:
        region = p["initial"]["region"]
        for action, proof in row["ends"].items():
            if BASE["failed"](proof):
                fields(proof, "error")
                bounds = None
                stats["failures"] += 1
            else:
                bounds = V["_verify"](proof, future[action], prefix=True, frozen=region)
                require(
                    proof["target"] == TARGET and F(*proof["alpha"]) == ALPHA / 2,
                    "wrong terminal parameters",
                )
                stats["terminals"] += 1
            outcomes[action] = BASE["classify"](bounds, theta)
    else:
        outcomes[actions["adjusted"]] = BASE["classify"](initial, theta)
    stats["verified"] += stats["projections"] + stats["terminals"] + stats["attempts"]
    return dict(
        replica=i,
        suite=suite,
        world=row["world"],
        pending=pending,
        actions=actions,
        scores=scores,
        outcomes=outcomes,
    ), stats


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
            result, stats = verify_trial(parse(line), i, label.split("_")[0])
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
        print(json.dumps(verify_trial(parse(line), i, label.split("_")[0])[0], indent=2))
        return
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        cells = dict(pool.map(audit_part, [(args.folder, s) for s in labels]))
    summary = dict(
        trials=len(labels) * CFG["per_shard"],
        **{
            k: sum(part[k] for part in cells.values())
            for k in ("verified", "failures", "projections", "attempts", "terminals", "pending")
        },
    )
    report = dict(inputs=env["inputs"], cells=cells, **summary)
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(summary)


if __name__ == "__main__":
    main()
