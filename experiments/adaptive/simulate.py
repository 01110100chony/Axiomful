"""Paired out-of-sample evaluation of the single-block policy."""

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

from axiom.adaptive import plan, finish, _prefix
from axiom.certificate import infer
from axiom.lp import InferenceError
from experiments.acquisition.simulate import population

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())


def fit(counts, protected=False):
    try:
        proof, _ = infer(
            counts, CFG["target"], "0.025" if protected else CFG["alpha"], precision=64
        )
        return _prefix(proof) if protected else proof
    except InferenceError as e:
        return {"error": str(e)}


def prepare(counts, threshold, cost):
    try:
        return plan(
            counts,
            CFG["target"],
            threshold,
            CFG["budget"],
            calibration_cost=cost,
            alpha=CFG["alpha"],
        )
    except InferenceError as e:
        return {"error": str(e)}


def calibration(rng, k, R):
    return np.column_stack([rng.multinomial(k // 4, p) for p in R.T])


def trial(rng, R, q, case, i):
    label, _, n, k, _, t, cost = case
    budget = CFG["budget"]
    y = rng.multinomial(n, q)
    cal = calibration(rng, k, R)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    locked = prepare(counts, t, cost)
    # Both potential blocks are drawn only after the action has been fixed.
    increments = dict(
        measure={"y": rng.multinomial(budget, q).tolist()},
        calibrate={"cal": calibration(rng, budget // cost, R).tolist()},
    )
    action = locked.get("request", {}).get("action")
    row = dict(
        cell=label, replica=i, counts=counts, plan=locked, base=fit(counts), increments=increments
    )
    for name, extra in increments.items():
        final = dict(y=(y + extra.get("y", 0)).tolist(), cal=(cal + extra.get("cal", 0)).tolist())
        row[name] = fit(final)
        if action == name:
            try:
                result, _ = finish(locked, extra)
                protected = result["final"]
            except InferenceError as e:
                protected = {"error": str(e)}
        else:
            protected = fit(final, True)
        row["protected_" + name] = protected
    return row


def run(job):
    out, case, seed = job
    label = case[0]
    start = perf_counter()
    R, x = population(dict(response=case[1], truth=case[4]))
    rng = np.random.Generator(np.random.PCG64(seed))
    with (
        (out / f"{label}.jsonl.gz").open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f,
    ):
        for i in range(CFG["runs"]):
            data = trial(rng, R, R @ x, case, i)
            f.write((json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n").encode())
    duration = perf_counter() - start
    print(label, round(duration, 2), "s", flush=True)
    return label, dict(elapsed_s=duration, spawn_key=seed.spawn_key)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    start = perf_counter()
    args.out.mkdir(parents=True, exist_ok=False)
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(CFG["cases"]))
    meta = dict(
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        platform=platform.platform(),
        workers=args.workers,
        inputs={
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("PROTOCOL.md", "protocol.json")
        },
    )
    jobs = [(args.out, c, s) for c, s in zip(CFG["cases"], seeds, strict=True)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        meta["cells"] = dict(pool.map(run, jobs))
    meta["elapsed_s"] = perf_counter() - start
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
