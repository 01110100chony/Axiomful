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

from experiments.adaptive.simulate import calibration
from experiments.choice.simulate import terminal
from .engine import predict, generator, future, evaluate
from experiments.futures.kernel import build
from .design import (
    ACTIONS,
    eligible,
    CFG,
    GRID,
    allocation,
    inputs,
    labels,
    population,
    scenario,
    size,
)


def trial(rng, idx, shard):
    indices = [int(rng.integers(len(a))) for a in GRID]
    order = rng.permutation(4).tolist()
    n, k, B, price, mix, _, matrix, theta = scenario(indices)
    r, q = [np.asarray(v, dtype=float) for v in population(matrix, theta, order, mix)[:2]]
    y = rng.multinomial(n, q)
    cal = calibration(rng, k, r)
    counts = dict(y=y.tolist(), cal=cal.tolist())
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
    record = predict(p, shard, idx)
    scores, actions = allocation(p, record, idx)
    inc = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, size(B, price), r).tolist()),
    )
    ends = {}
    if actions["triage"] in ACTIONS:
        for action, block in inc.items():
            combined = dict(
                y=(y + block.get("y", 0)).tolist(), cal=(cal + block.get("cal", 0)).tolist()
            )
            ends[action] = terminal(p, combined)
    branches = [dict(increments=inc, ends=ends)]
    external = None
    if eligible(p):
        z = np.broadcast_to(np.column_stack((q, r)), (CFG["external"], 4, 5))
        extra = future(p, z, generator(CFG["repeat_seed"], shard, idx))
        external = evaluate(p, extra, np.full(CFG["external"], float(theta)))[0]
    return dict(
        external=external,
        replica=idx,
        indices=indices,
        order=order,
        counts=counts,
        plan=p,
        scores=scores,
        actions=actions,
        branches=branches,
        internal=record,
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
            r = trial(rng, i, seed.spawn_key[0])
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
    build()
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
