"""Rebuild all plans and outcomes from paired records using only standard Python."""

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
CFG, ACTIONS, CONDITIONS = D["CFG"], D["ACTIONS"], D["CONDITIONS"]
T, B, C, ALPHA, TARGET = (D[key] for key in ("T", "B", "C", "ALPHA", "TARGET"))


def quantized(pair):
    scale = 2 ** CFG["fractional_bits_stress"]
    a, b = pair
    k, r = divmod(a * scale, b)
    return [k + int(2 * r > b or (2 * r == b and k % 2)), scale]


def rebuild(base, condition, policy):
    """Expand shared data into an ordinary public proof."""
    first = base["first"]
    if condition == "stress":
        first = dict(first, dual=[[quantized(p) for p in vec] for vec in first["dual"]])
    choice = base["choices"][condition]
    req = choice["control"] if policy == "resolution" else choice["triage"]["request"]
    p = dict(
        version=V["POLICIES"][policy][0],
        initial=first,
        alpha=list(ALPHA.as_integer_ratio()),
        threshold=D["THRESHOLD"],
        budget=B,
        calibration_cost=C,
        calibration_cap=B,
        forecasts=base["projections"] if req.get("action") in ACTIONS else {},
        request=req,
    )
    if policy == "triage":
        p.update(points=base["points"], candidate=choice["triage"]["candidate"])
    return p


def outcome(req, limits, ends, theta):
    action = req["action"]
    selected = ends[action] if action in ACTIONS else limits
    return dict(action=action, spend=req["spend"], **BASE["classify"](selected, theta))


def verify_trial(row, i):
    fields(row, "replica world baseline increments ends")
    require(type(row["replica"]) is int and row["replica"] == i, "wrong trial index")
    theta = D["world"](row["world"])[3]
    base = row["baseline"]
    failed = BASE["failed"](base)
    if failed:
        fields(base, "error counts")
        counts = base["counts"]
    else:
        fields(base, "first points projections choices")
        counts = base["first"]["counts"]
        require(base["first"]["target"] == TARGET, "unexpected target")
        fields(base["choices"], " ".join(CONDITIONS))
    require(
        V["dimensions"](counts) == (4, 4)
        and sum(counts["y"]) == D["N"]
        and all(sum(col) == D["K"] // 4 for col in zip(*counts["cal"])),
        "incorrect initial sizes",
    )
    fields(row["increments"], "measure calibrate")
    extended = {a: BASE["extend"](counts, a, row["increments"][a]) for a in ACTIONS}
    projected = not failed and bool(base["projections"])
    fields(row["ends"], "measure calibrate" if projected else "")
    ends = {}
    errors = int(failed)
    for action, proof in row["ends"].items():
        if BASE["failed"](proof):
            fields(proof, "error")
            ends[action] = None
            errors += 1
        else:
            ends[action] = V["_verify"](proof, extended[action], prefix=True)
            require(
                proof["target"] == TARGET and F(*proof["alpha"]) == ALPHA / 2,
                "wrong final analysis",
            )
    results = {}
    attempts = 0
    pending = False
    for condition in CONDITIONS:
        missing = dict(action="failed", spend=0, **BASE["classify"](None, theta))
        a = b = missing
        diag = None
        if not failed:
            item = base["choices"][condition]
            fields(item, "control triage")
            require(type(item["control"]) is dict, "invalid control")
            ctrl = rebuild(base, condition, "resolution")
            initial = V["verify_plan"](ctrl, counts)
            a = outcome(ctrl["request"], initial, ends, theta)
            pending |= a["action"] in ACTIONS
            if BASE["failed"](item["triage"]):
                fields(item["triage"], "error")
                errors += 1
            else:
                fields(item["triage"], "candidate request")
                require(type(item["triage"]["request"]) is dict, "invalid request")
                plan = rebuild(base, condition, "triage")
                limits = V["verify_plan"](plan, counts)
                b = outcome(plan["request"], limits, ends, theta)
                diag = plan["request"]["numerical"]
                attempts += int(diag["attempted"])
                require(
                    (b["action"] == "refine" and a["action"] in ACTIONS)
                    or b["action"] == a["action"],
                    "changed acquisition rule",
                )
                require(initial[0] <= limits[0] <= limits[1] <= initial[1], "widened interval")
        results[condition] = dict(control=a, triage=b, numerical=diag)
    require(pending == projected, "unused or absent projections")
    projected_count = 2 * int(projected)
    verified = (
        (0 if failed else 2)
        + projected_count
        + sum(x is not None for x in ends.values())
        + attempts
    )
    return dict(replica=i, world=row["world"], results=results), dict(
        verified=verified, failures=errors, projections=projected_count, attempts=attempts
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
            for k in ("verified", "failures", "projections", "attempts")
        },
    )
    report = dict(inputs=env["inputs"], cells=cells, **summary)
    (args.folder / "audit.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(summary)


if __name__ == "__main__":
    main()
