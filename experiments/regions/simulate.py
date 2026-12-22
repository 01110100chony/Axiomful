"""Paired comparisons of three confidence regions under one triage policy."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import _prefix, plan
from axiom.certificate import _solve_sample
from axiom.model import Sample
from axiom.lp import InferenceError
from experiments.adaptive.simulate import calibration
from experiments.frequencies.simulate import population_at
from .design import ACTIONS, ALPHA, ARMS, B, C, CFG, K, N, TARGET, THRESHOLD, inputs, labels


def choose(counts, arm):
    try:
        return plan(
            counts,
            TARGET,
            THRESHOLD,
            B,
            policy="triage",
            alpha=ALPHA,
            calibration_cost=C,
            region=arm,
            focus_row=CFG["row"] if arm == "focus" else None,
        )
    except InferenceError as exc:
        return dict(error=str(exc))


def terminal(locked, ends):
    if "error" in locked or locked["request"]["action"] not in ACTIONS:
        return None
    sample = Sample.parse(ends[locked["request"]["action"]], TARGET, ALPHA / 2)
    try:
        proof, _, _ = _solve_sample(
            sample, 64, "fixed_multinomial", deepcopy(locked["initial"].get("region")), frozen=True
        )
        return _prefix(proof)
    except InferenceError as exc:
        return dict(error=str(exc))


def trial(rng, replica):
    index = int(rng.integers(10))
    swap = int(rng.integers(2))
    R, x = population_at(index)
    if swap:
        a, b = CFG["swap"]
        R = R.copy()
        R[[a, b]] = R[[b, a]]
    q = R @ x
    y = rng.multinomial(N, q)
    cal = calibration(rng, K, R)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    plans = {arm: choose(counts, arm) for arm in ARMS}
    inc = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, B // C, R).tolist()),
    )
    ends = {
        action: dict(y=(y + block.get("y", 0)).tolist(), cal=(cal + block.get("cal", 0)).tolist())
        for action, block in inc.items()
    }
    finals = {arm: terminal(p, ends) for arm, p in plans.items()}
    return dict(
        replica=replica,
        world=index,
        swap=swap,
        counts=counts,
        plans=plans,
        increments=inc,
        finals=finals,
    )


def run(job):
    out, label, seed = job
    start = perf_counter()
    rng = np.random.Generator(np.random.PCG64(seed))
    with (
        (out / (label + ".jsonl.gz")).open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f,
    ):
        for i in range(CFG["per_shard"]):
            f.write(
                (json.dumps(trial(rng, i), separators=(",", ":"), allow_nan=False) + "\n").encode()
            )
    elapsed = perf_counter() - start
    print(label, round(elapsed, 2), "s", flush=True)
    return label, dict(elapsed_s=elapsed, spawn_key=seed.spawn_key)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    start = perf_counter()
    args.out.mkdir(parents=True, exist_ok=False)
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(CFG["shards"])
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
            pool.map(
                run, [(args.out, label, seed) for label, seed in zip(labels(), seeds, strict=True)]
            )
        )
    meta["elapsed_s"] = perf_counter() - start
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
