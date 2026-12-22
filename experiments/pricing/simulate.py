"""Matched price trajectories with precommitted choices and nested calibration samples."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter
from fractions import Fraction as F
import numpy as np
import scipy
from axiom.adaptive import plan, _projected_forecasts
from axiom_portable.verify import triage_request
from experiments.adaptive.simulate import calibration
from experiments.choice.simulate import terminal
from .design import CFG, B, GRID, W, PRICES, ACTIONS, allocate, inputs, labels, scenario, blocks


def plans(counts):
    p = plan(
        counts, 3, CFG["threshold"], B, policy="triage", region="cross", calibration_cost=PRICES[0]
    )
    out = {PRICES[0]: p}
    numerical = dict(p["request"]["numerical"])
    limits = tuple(map(F, numerical.pop("after")))
    numerical.pop("attempted")
    for price in PRICES[1:]:
        x = dict(p, calibration_cost=price)
        if p["forecasts"]:
            extra = _projected_forecasts(
                counts, 3, B, blocks(price) // 4, {"calibrate": F(1, 40)}, p["initial"]["region"]
            )
            x["forecasts"] = dict(p["forecasts"], **extra)
        x["request"] = triage_request(x, limits, numerical)
        out[price] = x
    return out


def trial(rng, idx):
    indices = [int(rng.integers(len(g))) for g in GRID]
    order = rng.permutation(4).tolist()
    n, k, h, _, matrix, theta = scenario(indices)
    R, q = [np.asarray(z, dtype=float) for z in W["population"](matrix, theta, order, h)[:2]]
    y = rng.multinomial(n, q)
    cal = calibration(rng, k, R)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    options = plans(counts)
    choices = {p: allocate(plan) for p, plan in options.items()}
    ref = options[PRICES[0]]
    pending = ref["request"]["action"] in ACTIONS
    pairs = []
    for _ in range(CFG["pairs"]):
        m = rng.multinomial(B, q)
        extra = np.zeros_like(cal)
        chunks = {}
        ends = {}
        if pending:
            ends["measure"] = terminal(ref, dict(counts, y=(y + m).tolist()))
        for p in reversed(PRICES):
            block = calibration(rng, blocks(p) - int(extra.sum()), R)
            chunks[p] = block.tolist()
            extra += block
            if pending:
                ends[p] = terminal(ref, dict(counts, cal=(cal + extra).tolist()))
        pairs.append(dict(measure=m.tolist(), chunks=chunks, ends=ends))
    return dict(
        replica=idx,
        indices=indices,
        order=order,
        counts=counts,
        plans=options,
        choices=choices,
        pairs=pairs,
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
