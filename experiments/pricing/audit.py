"""Recheck matched counting experiments and every endpoint without numerical packages."""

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
V, BASE = P["V"], P["BASE"]
require, fields, save, digest = V["require"], V["fields"], P["A"]["save"], V["digest"]
CFG, PRICES, B = D["CFG"], D["PRICES"], D["B"]
STATS = ("verified", "failures", "pending", "plans", "projections", "attempts", "terminals")
T = F(CFG["threshold"])
require(T == BASE["T"] and F(CFG["alpha"]) == BASE["ALPHA"] and CFG["pairs"] == 2, "wrong design")


def inspect(p, counts):
    limits = V["verify_plan"](p, counts)
    require(
        p["version"] == V["RATIO_TRIAGE"]
        and p["calibration_cost"] in PRICES
        and p["budget"] == p["calibration_cap"] == B
        and p["initial"]["target"] == 3
        and p["initial"].get("region", {}).get("mode") == "cross"
        and p["threshold"] == CFG["threshold"]
        and F(*p["alpha"]) == F(CFG["alpha"])
        and p["request"]["prices"] == dict.fromkeys(D["ACTIONS"], B),
        "wrong plan",
    )
    n = sum(counts["y"])
    require(
        V["dimensions"](counts) == (4, 4)
        and n in CFG["main"]
        and all(sum(c) == (CFG["total"] - n) // 4 for c in zip(*counts["cal"])),
        "invalid baseline",
    )
    return limits, D["allocate"](p)


def verify_trial(r, i):
    fields(r, "replica indices order counts plans choices pairs")
    require(type(r["replica"]) is int and r["replica"] == i, "wrong trial")
    n, k, h, family, matrix, theta = D["scenario"](r["indices"])
    order = V["vector"](r["order"], 4, "order")
    require(sorted(V["integer"](j, 3, "row") for j in order) == list(range(4)), "invalid order")
    D["W"]["population"](matrix, theta, order, h)
    c = r["counts"]
    require(sum(c["y"]) == n, "wrong scenario")
    fields(r["plans"], " ".join(PRICES))
    ref = r["plans"][PRICES[0]]
    stats = dict.fromkeys(STATS, 0)
    choices = {}
    for price, p in r["plans"].items():
        limits, choices[price] = inspect(p, c)
        require(
            p["calibration_cost"] == price
            and all(digest(p[a]) == digest(ref[a]) for a in ("initial", "candidate", "points"))
            and p["forecasts"].get("measure") == ref["forecasts"].get("measure"),
            "unmatched prices",
        )
        stats["plans"] += 1
    require(digest(choices) == digest(r["choices"]), "changed assignment")
    pending = V["decide"](*limits, T) == "inconclusive"
    stats.update(
        pending=int(pending),
        attempts=int(ref["request"]["numerical"]["attempted"]),
        projections=4 * int(pending),
    )
    pairs = []
    for pair in V["vector"](r["pairs"], 2, "pairs"):
        fields(pair, "measure chunks ends")
        fields(pair["chunks"], " ".join(PRICES))
        future = {"measure": P["extend"](c, "measure", dict(y=pair["measure"]), B)}
        prev, size = c, 0
        for price in reversed(PRICES):
            new = D["blocks"](price)
            prev = P["extend"](prev, "calibrate", dict(cal=pair["chunks"][price]), new - size)
            future[price] = prev
            size = new
        fields(pair["ends"], " ".join(future) if pending else "")
        outcomes = {}
        if pending:
            for key, proof in pair["ends"].items():
                if BASE["failed"](proof):
                    stats["failures"] += 1
                    bounds = None
                else:
                    bounds = V["_verify"](
                        proof, future[key], prefix=True, frozen=ref["initial"]["region"]
                    )
                    require(
                        proof["target"] == 3 and F(*proof["alpha"]) == F(1, 40), "changed endpoint"
                    )
                    stats["terminals"] += 1
                outcomes[key] = BASE["classify"](bounds, theta)
        else:
            outcomes["stop"] = BASE["classify"](limits, theta)
        pairs.append(outcomes)
    stats["verified"] = 1 + stats["projections"] + stats["attempts"] + stats["terminals"]
    return dict(
        replica=i,
        indices=r["indices"],
        family=family,
        main=n,
        pending=pending,
        choices=choices,
        pairs=pairs,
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
