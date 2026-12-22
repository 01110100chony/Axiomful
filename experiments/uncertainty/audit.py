"""Isolated verification of every baseline, score, potential block and endpoint."""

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
P = runpy.run_path(str(HERE.parent / "advantage/audit.py"))
V, BASE, STATS = P["V"], P["BASE"], P["STATS"]
require, fields, save = V["require"], V["fields"], P["A"]["save"]
CFG = D["CFG"]
require(
    D["T"] == BASE["T"]
    and D["ALPHA"] == BASE["ALPHA"]
    and CFG["target"] == 3
    and CFG["prices"] == [1, "4/3", "8/5"],
    "incompatible inherited parameters",
)


STATS = (*STATS, "companions", "companion_pending")


def inspect(p, c, price, budget):
    require(
        p["version"] == ("axiom/triage-1" if price == 1 else V["RATIO_TRIAGE"])
        and p["initial"]["target"] == 3
        and p["initial"].get("region", {}).get("mode") == "cross"
        and p["budget"] == p["calibration_cap"] == budget
        and budget in CFG["budgets"]
        and p["calibration_cost"] == price
        and price in CFG["prices"]
        and F(*p["alpha"]) == D["ALPHA"]
        and p["threshold"] == CFG["threshold"],
        "wrong plan design",
    )
    n = sum(c["y"])
    require(
        n in CFG["main"]
        and V["dimensions"](c) == (4, 4)
        and all(sum(col) == (CFG["total"] - n) // 4 for col in zip(*c["cal"])),
        "bad counts",
    )
    return V["verify_plan"](p, c)


def companion(r, pending, theta, stats):
    q = r["control"]
    if q is None:
        return None
    fields(q, "plan scores actions extra")
    ref = r["plan"]
    p = q["plan"]
    limits = inspect(p, r["counts"], "4/3", 16384)
    sc, ac = D["allocation"](p)
    require(
        (V["decide"](*limits, D["T"]) == "inconclusive") == pending
        and V["digest"](sc) == V["digest"](q["scores"])
        and V["digest"](ac) == V["digest"](q["actions"])
        and all(p[k] == ref[k] for k in ("initial", "points", "candidate"))
        and p["forecasts"].get("calibrate") == ref["forecasts"].get("calibrate"),
        "bad companion",
    )
    stats["companions"] = 1
    stats["companion_pending"] = int(pending)
    stats["verified"] += 1
    stats["projections"] += len(p["forecasts"])
    stats["attempts"] += int(p["request"]["numerical"]["attempted"])
    extra = []
    for pair, more in zip(r["branches"], V["vector"](q["extra"], 2, "extra"), strict=True):
        fields(more, "y end")
        a = P["extend"](r["counts"], "measure", pair["increments"]["measure"], 12288)
        c = P["extend"](a, "measure", dict(y=more["y"]), 4096)
        proof = more["end"]
        if not pending:
            require(proof is None, "unexpected endpoint")
            continue
        if BASE["failed"](proof):
            fields(proof, "error")
            stats["failures"] += 1
            bounds = None
        else:
            bounds = V["_verify"](proof, c, prefix=True, frozen=ref["initial"]["region"])
            require(
                proof["target"] == 3 and F(*proof["alpha"]) == F(1, 40), "bad companion endpoint"
            )
            stats["terminals"] += 1
        extra.append(BASE["classify"](bounds, theta))
    return dict(scores=sc, actions=ac, measure=extra)


def verify_trial(r, i):
    fields(r, "replica indices order counts plan scores actions branches control")
    require(type(r["replica"]) is int and r["replica"] == i, "wrong trial")
    n, k, B, price, mix, name, matrix, theta = D["scenario"](r["indices"])
    order = V["vector"](r["order"], 4, "order")
    require(
        sorted(V["integer"](j, 3, "row") for j in order) == list(range(4)), "invalid permutation"
    )
    D["population"](matrix, theta, order, mix)
    c = r["counts"]
    require(
        V["dimensions"](c) == (4, 4)
        and sum(c["y"]) == n
        and all(sum(col) == k // 4 for col in zip(*c["cal"])),
        "wrong baseline",
    )
    branches = V["vector"](r["branches"], 2, "independent pairs")
    stats = dict.fromkeys(STATS, 0)
    p = r["plan"]
    limits = None
    if BASE["failed"](p):
        fields(p, "error")
        stats["failures"] += 1
    else:
        limits = inspect(p, c, price, B)
        stats.update(
            verified=1,
            projections=len(p["forecasts"]),
            attempts=int(p["request"]["numerical"]["attempted"]),
        )
    scores, actions = D["allocation"](p)
    require(
        V["digest"](actions) == V["digest"](r["actions"])
        and V["digest"](scores) == V["digest"](r["scores"]),
        "invalid assignment",
    )
    pending = actions["triage"] in D["ACTIONS"]
    require(
        pending == (limits is not None and V["decide"](*limits, D["T"]) == "inconclusive"),
        "wrong gate",
    )
    stats["pending"] = int(pending)
    pairs = []
    for branch in branches:
        fields(branch, "increments ends")
        fields(branch["increments"], "measure calibrate")
        future = {
            a: P["extend"](
                c, a, branch["increments"][a], B if a == "measure" else D["size"](B, price)
            )
            for a in D["ACTIONS"]
        }
        fields(branch["ends"], "measure calibrate" if pending else "")
        outcomes = {}
        if pending:
            for action, proof in branch["ends"].items():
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
        pairs.append(outcomes)
    require(
        (r["control"] is not None) == (B == 12288 and price == 1), "missing or spurious companion"
    )
    paired = companion(r, pending, theta, stats)
    stats["verified"] += stats["projections"] + stats["terminals"] + stats["attempts"]
    return dict(
        repeat=pairs[1],
        control=paired,
        replica=i,
        indices=r["indices"],
        family=name,
        price=price,
        share=mix,
        budget=B,
        main=n,
        calibration=k,
        pending=pending,
        actions=actions,
        scores=scores,
        outcomes=pairs[0],
    ), stats


def audit_part(job):
    folder, label = job
    raw = hashlib.sha256()
    output = bytearray()
    totals = dict.fromkeys(STATS, 0)
    with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
        for i in range(CFG["per_shard"]):
            line = f.readline(V["MAX_BYTES"] + 1)
            raw.update(line)
            result, stats = verify_trial(P["parse"](line), i)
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


def read(folder):
    report = json.loads((folder / "audit.json").read_bytes())
    labels = D["labels"]()
    require(
        report["inputs"] == D["inputs"]() and set(report["cells"]) == set(labels),
        "audit inputs differ",
    )
    rows = []
    for name in labels:
        cell = report["cells"][name]
        with gzip.open(folder / (name + ".jsonl.gz"), "rb") as raw:
            require(
                hashlib.file_digest(raw, "sha256").hexdigest() == cell["records_sha256"],
                "raw record changed",
            )
        checked = gzip.decompress((folder / (name + ".verified.gz")).read_bytes())
        require(
            hashlib.sha256(checked).hexdigest() == cell["verified_sha256"],
            "verified record changed",
        )
        part = [json.loads(line) for line in checked.splitlines()]
        require([r["replica"] for r in part] == list(range(CFG["per_shard"])), "wrong stream")
        rows.extend(part)
    require(
        len(rows) == report["trials"]
        and sum(r["pending"] for r in rows) == report["pending"]
        and all(sum(c[k] for c in report["cells"].values()) == report[k] for k in STATS),
        "wrong totals",
    )
    return rows, report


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
        print(json.dumps(verify_trial(P["parse"](line), i)[0], indent=2))
        return
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        cells = dict(pool.map(audit_part, [(args.folder, s) for s in labels]))
    totals = dict(
        trials=len(labels) * CFG["per_shard"],
        **{k: sum(c[k] for c in cells.values()) for k in STATS},
    )
    save(args.folder / "audit.json", dict(inputs=env["inputs"], cells=cells, **totals))
    print(totals)


if __name__ == "__main__":
    main()
