"""Independent confirmation of a precommitted asymmetric division of alpha."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import plan, finish
from axiom.lp import InferenceError
from .simulate import HERE, CFG, population, calibration, fit

CONFIG = json.loads((HERE / "weighted.json").read_bytes())


def attempt(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except InferenceError as e:
        return {"error": str(e)}


def complete(p, extras):
    if "error" in p or p["request"]["action"] == "stop":
        return p
    return finish(p, extras[p["request"]["action"]])[0]


def trial(rng, R, q, case, i):
    label, _, n, k, _, t, cost = case
    budget = CONFIG["budget"]
    y = rng.multinomial(n, q)
    cal = calibration(rng, k, R)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    plans = {
        mode: attempt(
            plan,
            counts,
            CONFIG["target"],
            t,
            budget,
            calibration_cost=cost,
            alpha=CONFIG["alpha"],
            protection=mode,
        )
        for mode in ("symmetric", "weighted")
    }
    inc = dict(
        measure={"y": rng.multinomial(budget, q).tolist()},
        calibrate={"cal": calibration(rng, budget // cost, R).tolist()},
    )
    row = dict(cell=label, replica=i, counts=counts, increments=inc)
    for name, p in plans.items():
        row[name] = attempt(complete, p, inc)
    for name, extra in inc.items():
        row[name] = fit(
            dict(y=(y + extra.get("y", 0)).tolist(), cal=(cal + extra.get("cal", 0)).tolist())
        )
    return row


def run(job):
    out, case, seed, start_i, stop_i = job
    label = case[0]
    R, x = population(dict(response=case[1], truth=case[4]))
    rng = np.random.default_rng(seed)
    with (
        (out / f"{label}.jsonl.gz").open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f,
    ):
        for i in range(start_i, stop_i):
            row = trial(rng, R, R @ x, case, i)
            f.write((json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode())
    print(label, "complete", flush=True)
    return label, seed.spawn_key


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=3)
    args = p.parse_args()
    start = perf_counter()
    if not all(CONFIG[k] == CFG[k] for k in ("budget", "target", "alpha")):
        raise ValueError("design mismatch")
    args.out.mkdir(parents=True, exist_ok=False)
    cases = CONFIG["cases"]
    seeds = np.random.SeedSequence(CONFIG["seed"]).spawn(len(cases))
    meta = dict(
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        platform=platform.platform(),
        workers=args.workers,
        inputs={
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("WEIGHTED.md", "weighted.json")
        },
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [
            (args.out, case, seed, 0, CONFIG["runs"])
            for case, seed in zip(cases, seeds, strict=True)
        ]
        meta["spawn_keys"] = dict(pool.map(run, jobs))
    meta["elapsed_s"] = perf_counter() - start
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
