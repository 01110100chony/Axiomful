"""Simulate both potential outcomes after locking all risk flags and actions."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import plan
from axiom.lp import InferenceError
from experiments.adaptive.simulate import calibration
from experiments.choice.simulate import terminal
from .design import ACTIONS, CFG, GRID, allocation, inputs, labels, population, scenario, size


def trial(rng, idx):
    indices = [int(rng.integers(len(a))) for a in GRID]
    order = rng.permutation(4).tolist()
    n, k, B, price, mix, _, matrix, theta = scenario(indices)
    r, q = [np.asarray(v, dtype=float) for v in population(matrix, theta, order, mix)[:2]]
    y = rng.multinomial(n, q)
    cal = calibration(rng, k, r)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    try:
        p = plan(
            counts,
            CFG["target"],
            CFG["threshold"],
            B,
            alpha=CFG["alpha"],
            policy="triage",
            region=CFG["region"],
            protection=CFG["protection"],
            calibration_cost=price,
        )
    except InferenceError as exc:
        p = dict(error=str(exc))
    scores, actions = allocation(p)
    control = None
    if B == 12288 and price == 1:
        other = plan(
            counts,
            3,
            CFG["threshold"],
            16384,
            policy="triage",
            region="cross",
            calibration_cost="4/3",
        )
        sc, ac = allocation(other)
        control = dict(plan=other, scores=sc, actions=ac, extra=[])
    branches = []
    for _ in range(CFG["pairs_per_subject"]):
        inc = dict(
            measure=dict(y=rng.multinomial(B, q).tolist()),
            calibrate=dict(cal=calibration(rng, size(B, price), r).tolist()),
        )
        ends = {}
        if actions["triage"] in ACTIONS:
            for action, block in inc.items():
                future = dict(
                    y=(y + block.get("y", 0)).tolist(), cal=(cal + block.get("cal", 0)).tolist()
                )
                ends[action] = terminal(p, future)
        if control is not None:
            extra = rng.multinomial(4096, q)
            end = (
                terminal(other, dict(counts, y=(y + inc["measure"]["y"] + extra).tolist()))
                if actions["triage"] in ACTIONS
                else None
            )
            control["extra"].append(dict(y=extra.tolist(), end=end))
        branches.append(dict(increments=inc, ends=ends))
    return dict(
        replica=idx,
        indices=indices,
        order=order,
        counts=counts,
        plan=p,
        scores=scores,
        actions=actions,
        branches=branches,
        control=control,
    )


def run(job):
    out, label, seed = job
    start = perf_counter()
    rng = np.random.Generator(np.random.PCG64(seed))
    with (
        (out / (label + ".jsonl.gz")).open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, compresslevel=5) as f,
    ):
        for i in range(CFG["per_shard"]):
            r = trial(rng, i)
            f.write((json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n").encode())
    elapsed = perf_counter() - start
    print(label, round(elapsed, 2), "s", flush=True)
    return label, dict(elapsed_s=elapsed, spawn_key=seed.spawn_key)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=5)
    args = p.parse_args()
    start = perf_counter()
    names = labels()
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(names))
    args.out.mkdir(parents=True, exist_ok=False)
    meta = dict(
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        platform=platform.platform(),
        workers=args.workers,
        inputs=inputs(),
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        meta["cells"] = dict(
            pool.map(run, [(args.out, s, t) for s, t in zip(names, seeds, strict=True)])
        )
    meta["elapsed_s"] = perf_counter() - start
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
