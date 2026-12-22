"""Generate nested, paired fixed designs. Launch with python -m experiments.acquisition.simulate."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.certificate import infer_with_witnesses
from axiom.lp import InferenceError
from .design import CFG, cells, inputs, sizes


def population(cell):
    if cell["response"] == "leitura_11":
        R = np.kron([[0.98, 0.07], [0.02, 0.93]], [[0.97, 0.11], [0.03, 0.89]])
        middle = ["0.03", "0.02"]
    else:
        sigma = float(cell["response"].split("_")[1])
        bins = np.arange(4)
        weights = np.exp(-0.5 * ((bins[:, None] - bins) / sigma) ** 2)
        R = weights / weights.sum(0)
        middle = ["0.30", "0.15"]
    rest = list(map(Fraction, [*middle, cell["truth"]]))
    x = np.array([float(p) for p in [1 - sum(rest), *rest]])
    return R, x


def draws(rng, R, q, plans):
    """Return prefixes of shared streams, indexed by final size."""
    main, cal = {}, {}
    y = np.zeros(len(q), dtype=np.int64)
    matrix = np.zeros_like(R, dtype=np.int64)
    for n in sorted({n for n, k in plans}):
        y += rng.multinomial(n - int(y.sum()), q)
        main[n] = y.tolist()
    for k in sorted({k for n, k in plans}):
        if k % R.shape[1]:
            raise ValueError("calibration must be uniform")
        step = (k - int(matrix.sum())) // R.shape[1]
        for j, p in enumerate(R.T):
            matrix[:, j] += rng.multinomial(step, p)
        cal[k] = matrix.tolist()
    return main, cal


def record(counts):
    try:
        cert, limits, points = infer_with_witnesses(counts, CFG["target"], CFG["alpha"])
    except InferenceError as e:
        return {"error": str(e), "counts": counts}
    return dict(proof=cert, limits=list(map(str, limits)), points=points)


def simulate(job):
    out, cell, seed = job
    started = perf_counter()
    rng = np.random.Generator(np.random.PCG64(seed))
    R, x = population(cell)
    plans = {arm: sizes(cell, arm) for arm in CFG["arms"]}
    elapsed = dict.fromkeys(plans, 0.0)
    path = out / (cell["name"] + ".jsonl.gz")
    with path.open("xb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f:
        for i in range(CFG["replicates"]):
            y, cal = draws(rng, R, R @ x, plans.values())
            for arm, (n, k) in plans.items():
                start = perf_counter()
                result = record(dict(y=y[n], cal=cal[k]))
                elapsed[arm] += perf_counter() - start
                row = dict(cell=cell["name"], replica=i, arm=arm, **result)
                f.write((json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n").encode())
    print(cell["name"], round(perf_counter() - started, 2), "s", flush=True)
    return cell["name"], dict(
        infer_s=elapsed, condition_2=float(np.linalg.cond(R)), spawn_key=seed.spawn_key
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    start = perf_counter()
    args.out.mkdir(parents=True, exist_ok=False)
    designs = list(cells())
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(designs))
    meta = dict(
        inputs=inputs(),
        python=platform.python_version(),
        platform=platform.platform(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        workers=args.workers,
    )
    jobs = [(args.out, c, s) for c, s in zip(designs, seeds, strict=True)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        meta["cells"] = dict(pool.map(simulate, jobs))
    meta["elapsed_s"] = perf_counter() - start
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
