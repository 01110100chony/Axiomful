"""Independent confirmation at three preselected ratios. See CONFIRMATION.md."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import platform
import runpy
from time import perf_counter

HERE = Path(__file__).resolve().parent
U = runpy.run_path(str(HERE / "summarize.py"))
A, D, require, CFG = U["A"], U["D"], U["require"], U["CFG"]
C = json.loads((HERE / "confirmation.json").read_bytes())
require(
    C["family"] == len(C["size_indices"]) == len(set(C["size_indices"]))
    and C["seed"] != CFG["seed"]
    and C["family_error"] == CFG["family_error"],
    "invalid confirmation",
)


def inputs():
    return dict(
        D["inputs"](),
        **{
            k: hashlib.sha256((HERE / k).read_bytes()).hexdigest()
            for k in ("confirmation.json", "CONFIRMATION.md")
        },
    )


def labels():
    return {f"size_{i}_{j:02d}": i for i in C["size_indices"] for j in range(C["shards_per_size"])}


def simulate(folder, workers):
    from .simulate import run, np, scipy

    names = labels()
    start = perf_counter()
    seeds = np.random.SeedSequence(C["seed"]).spawn(len(names))
    folder.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cells = dict(
            pool.map(run, [(folder, s, t, names[s]) for s, t in zip(names, seeds, strict=True)])
        )
    A["save"](
        folder / "environment.json",
        dict(
            python=platform.python_version(),
            numpy=np.__version__,
            scipy=scipy.__version__,
            workers=workers,
            inputs=inputs(),
            cells=cells,
            elapsed_s=perf_counter() - start,
        ),
    )


def verify_job(job):
    return A["audit_part"](job)


def analyze(folder, workers):
    names = labels()
    meta = json.loads((folder / "environment.json").read_bytes())
    require(
        meta["inputs"] == inputs()
        and set(names) == set(meta["cells"])
        and all(meta["cells"][s]["spawn_key"] == [i] for i, s in enumerate(names)),
        "wrong confirmation design",
    )
    require(
        {f.name.removesuffix(".jsonl.gz") for f in folder.glob("*.jsonl.gz")} == set(names),
        "wrong shards",
    )
    with ProcessPoolExecutor(max_workers=workers) as pool:
        cells = dict(pool.map(verify_job, [(folder, s) for s in names]))
    totals = {key: sum(v[key] for v in cells.values()) for key in A["STATS"]}
    groups = {i: [] for i in C["size_indices"]}
    for s, i in names.items():
        data = gzip.decompress((folder / (s + ".verified.gz")).read_bytes())
        require(hashlib.sha256(data).hexdigest() == cells[s]["verified_sha256"], "changed audit")
        for row in map(json.loads, data.splitlines()):
            require(row["indices"][0] == i, "different size")
            groups[i].append(row)
    output = {}
    for i, rows in groups.items():
        n = CFG["main"][i]
        require(len(rows) == C["shards_per_size"] * CFG["per_shard"], "missing trials")
        pending = [r for r in rows if r["pending"]]
        delta = [U["reward"](r, "measure") - U["reward"](r, "calibrate") for r in pending]
        e = U["paired"](delta.count(1), delta.count(-1), len(delta), C["family"])
        output[str(F(n, CFG["total"] - n))] = dict(
            total=len(rows),
            effect=e,
            advantage=U["direction"](e) if not totals["failures"] else "unresolved",
            pending=U["describe"](pending),
            all=U["describe"](rows),
        )
    audit = dict(inputs=inputs(), cells=cells, trials=sum(map(len, groups.values())), **totals)
    A["save"](folder / "audit.json", audit)
    A["save"](
        folder / "summary.json",
        dict(inputs=inputs(), groups=output, supported=output["7/9"]["advantage"] == "calibrate"),
    )
    print(totals)
    for key, g in output.items():
        print(key, g["advantage"], g["effect"])


def check(folder):
    import numpy as np
    from .check import replay, baseline, beta_bounds
    from .diagnostics import trace

    names = labels()
    seeds = np.random.SeedSequence(C["seed"]).spawn(len(names))
    audit = json.loads((folder / "audit.json").read_bytes())
    summary = json.loads((folder / "summary.json").read_bytes())
    require(
        audit["inputs"] == summary["inputs"] == inputs() and not audit["failures"],
        "wrong confirmation",
    )
    diffs = {k: [] for k in summary["groups"]}
    count = 0
    misses = []
    max_error = 0
    for name, seed in zip(names, seeds, strict=True):
        rng = np.random.Generator(np.random.PCG64(seed))
        raw = gzip.decompress((folder / (name + ".jsonl.gz")).read_bytes())
        verified = gzip.decompress((folder / (name + ".verified.gz")).read_bytes())
        for data, key in [(raw, "records_sha256"), (verified, "verified_sha256")]:
            require(
                hashlib.sha256(data).hexdigest() == audit["cells"][name][key], "archive changed"
            )
        for r, s in zip(
            map(json.loads, raw.splitlines()), map(json.loads, verified.splitlines()), strict=True
        ):
            _, _, theta, _, _ = replay(rng, r, size_index=names[name])
            max_error = max(max_error, baseline(r))
            require(
                s["replica"] == r["replica"]
                and s["pending"] == bool(r["ends"])
                and s["actions"] == r["actions"],
                "wrong pair",
            )
            count += 1
            hits = []
            for a in ("measure", "calibrate") if s["pending"] else (s["actions"]["triage"],):
                o = s["outcomes"][a]
                lo, hi = F(o["lower"]), F(o["upper"])
                hits.append(
                    int(lo > F(1, 4) and theta > F(1, 4) or hi <= F(1, 4) and theta <= F(1, 4))
                )
                require(
                    hits[-1] == o["correct"] and (lo <= theta <= hi) == o["covered"], "wrong reward"
                )
                if not o["covered"]:
                    misses.append(trace(folder, s["replica"], s, a, shard_label=name))
            if not s["pending"]:
                continue
            n = sum(r["counts"]["y"])
            diffs[str(F(n, 20480 - n))].append(hits[0] - hits[1])
    errors = []
    for key, d in diffs.items():
        e = summary["groups"][key]["effect"]
        w, lost, n = d.count(1), d.count(-1), len(d)
        if not n:
            require(e is None, "empty claim")
            continue
        require(
            (e["wins"], e["losses"], e["n"], e["estimate"]) == (w, lost, n, (w - lost) / n),
            "different contrast",
        )
        lo, hi = beta_bounds(w, lost, n, 3)
        errors.extend([lo - float(F(e["low"])), float(F(e["high"])) - hi])
    require(
        count == audit["trials"]
        and max_error < 5e-10
        and min(errors) >= -1e-14
        and max(errors) < 3.01e-10,
        "cross-check failed",
    )
    result = dict(
        matched=count,
        intervals=len(errors) // 2,
        max_outward_difference=max(errors),
        max_forecast_difference=max_error,
        missed_paths=misses,
    )
    A["save"](folder / "crosscheck.json", result)
    print(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("simulate", "audit", "check"))
    parser.add_argument("folder", type=Path)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.mode == "simulate":
        simulate(args.folder, args.workers)
    elif args.mode == "audit":
        analyze(args.folder, args.workers)
    else:
        check(args.folder)
