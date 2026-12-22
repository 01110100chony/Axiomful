"""Paired local optimization and acquisition study."""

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

from axiom.adaptive import _prefix, _projected_forecasts, _resolution
from axiom.certificate import infer, infer_with_witnesses
from axiom.lp import InferenceError
from axiom_portable.verify import TRIAGE_VERSIONS, RESOLUTION_VERSIONS, _verify, decide
from experiments.adaptive.simulate import calibration
from experiments.frequencies.simulate import population_at
from .design import ACTIONS, ALPHA, B, C, CFG, K, N, T, TARGET, THRESHOLD, inputs, labels


def stress(first):
    scale = 1 << CFG["fractional_bits_stress"]
    dual = [[[round(Fraction(*pair) * scale), scale] for pair in side] for side in first["dual"]]
    return dict(first, dual=dual)


def choose(counts):
    """Only the baseline is visible. Reuse identical projections for paired policies."""
    cert, limits, points = infer_with_witnesses(counts, TARGET, ALPHA / 2)
    first = _prefix(cert)
    coarse = stress(first)
    conditions = dict(native=(first, limits), stress=(coarse, _verify(coarse, prefix=True)))
    projections = {}
    if any(decide(*interval, T) == "inconclusive" for _, interval in conditions.values()):
        rates = dict.fromkeys(ACTIONS, ALPHA / 2)
        projections = _projected_forecasts(counts, TARGET, B, B // (4 * C), rates)
    choices = {}
    for name, (proof, interval) in conditions.items():
        args = proof, interval, THRESHOLD, B, C, B, ALPHA
        ctrl = _resolution(*args, RESOLUTION_VERSIONS[0], projections=projections)
        try:
            p = _resolution(*args, TRIAGE_VERSIONS[0], points=points, projections=projections)
            triage = dict(candidate=p["candidate"], request=p["request"])
        except InferenceError as e:
            triage = dict(error=str(e))
        choices[name] = dict(control=ctrl["request"], triage=triage)
    return dict(first=first, points=points, projections=projections, choices=choices)


def trial(rng, replica):
    index = int(rng.integers(10))
    R, x = population_at(index)
    q = R @ x
    y = rng.multinomial(N, q)
    cal = calibration(rng, K, R)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    try:
        baseline = choose(counts)
    except InferenceError as exc:
        baseline = dict(error=str(exc), counts=counts)
    increments = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, B // C, R).tolist()),
    )
    ends = {}
    if baseline.get("projections"):
        for action, inc in increments.items():
            end = dict(y=(y + inc.get("y", 0)).tolist(), cal=(cal + inc.get("cal", 0)).tolist())
            try:
                proof, _ = infer(end, TARGET, ALPHA / 2, precision=64)
                ends[action] = _prefix(proof)
            except InferenceError as exc:
                ends[action] = dict(error=str(exc))
    return dict(replica=replica, world=index, baseline=baseline, increments=increments, ends=ends)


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
