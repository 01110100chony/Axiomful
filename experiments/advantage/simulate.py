"""Paired fixed-cost potential paths. No fitted policy may see future data."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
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
from .design import ACTIONS, CFG, SPLITS, allocation, inputs, labels, scenario, validate_model


def population(matrix, theta, order):
    x = [(1 - theta) * F(a, 100) for a in CFG["nuisance_percent"]] + [theta]
    r = [[F(v, 100) for v in matrix[i]] for i in order]
    q = [sum(a * b for a, b in zip(row, x, strict=True)) for row in r]
    if any(sum(col) != 1 for col in zip(*r)) or sum(q) != 1 or min(x) <= 0:
        raise ValueError("invalid probabilities")
    return np.asarray(r, dtype=float), np.asarray(q, dtype=float)


def trial(rng, idx, split, model):
    if (split == "validation") != (model is not None):
        raise ValueError("wrong model for split")
    indices = [
        int(rng.integers(m))
        for m in (
            len(CFG["sizes"]),
            len(CFG["budgets"]),
            len(CFG[split]["responses"]),
            2,
            len(CFG["margin_factors_percent"]),
        )
    ]
    order = rng.permutation(4).tolist()
    n, k, b, _, matrix, theta = scenario(split, indices)
    r, q = population(matrix, theta, order)
    y = rng.multinomial(n, q)
    cal = calibration(rng, k, r)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    try:
        p = plan(
            counts,
            CFG["target"],
            CFG["threshold"],
            b,
            alpha=CFG["alpha"],
            policy="triage",
            region=CFG["region"],
            protection=CFG["protection"],
            calibration_cost=CFG["cost"],
        )
    except InferenceError as exc:
        p = dict(error=str(exc))
    baseline, actions = allocation(p, model)
    inc = dict(
        measure=dict(y=rng.multinomial(b, q).tolist()),
        calibrate=dict(cal=calibration(rng, b, r).tolist()),
    )
    ends = {}
    if actions["triage"] in ACTIONS:
        for action, block in inc.items():
            future = dict(
                y=(y + block.get("y", 0)).tolist(), cal=(cal + block.get("cal", 0)).tolist()
            )
            ends[action] = terminal(p, future)
    return dict(
        replica=idx,
        split=split,
        indices=indices,
        order=order,
        counts=counts,
        plan=p,
        baseline=baseline,
        actions=actions,
        increments=inc,
        ends=ends,
    )


def run(job):
    out, split, label, seed, model = job
    start = perf_counter()
    rng = np.random.Generator(np.random.PCG64(seed))
    with (
        (out / (label + ".jsonl.gz")).open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f,
    ):
        for i in range(CFG["per_shard"]):
            r = trial(rng, i, split, model)
            f.write((json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n").encode())
    elapsed = perf_counter() - start
    print(label, round(elapsed, 2), "s", flush=True)
    return label, dict(elapsed_s=elapsed, spawn_key=seed.spawn_key)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=SPLITS)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--model", type=Path)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    if (args.split == "validation") != (args.model is not None):
        p.error("supply a model for validation only")
    start = perf_counter()
    model = validate_model(json.loads(args.model.read_bytes())) if args.model else None
    names = labels(args.split)
    seeds = np.random.SeedSequence(CFG[args.split]["seed"]).spawn(len(names))
    args.out.mkdir(parents=True, exist_ok=False)
    if model is not None:
        (args.out / "model.json").write_bytes(args.model.read_bytes())
    meta = dict(
        python=platform.python_version(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        platform=platform.platform(),
        workers=args.workers,
        split=args.split,
        inputs=inputs(model),
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        meta["cells"] = dict(
            pool.map(
                run,
                [(args.out, args.split, s, t, model) for s, t in zip(names, seeds, strict=True)],
            )
        )
    meta["elapsed_s"] = perf_counter() - start
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
