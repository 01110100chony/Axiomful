"""Sample independent populations and paired potential outcomes with a matched donor."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import _prefix, _resolution
from axiom.certificate import infer, infer_with_witnesses
from axiom.lp import InferenceError
from axiom_portable.verify import allocation, contrast_request, RESOLUTION_VERSIONS
from experiments.acquisition.simulate import population
from experiments.adaptive.simulate import calibration
from .design import ALPHA, B, C, CFG, K, N, T, TARGET, inputs, labels, world


def population_at(index):
    name, u, v, theta = world(index)
    if u is None:
        return population(dict(response=name, truth=str(theta)))
    R = np.empty((4, 4))
    R[3, :] = [float(u)] * 3 + [float(v)]
    R[:3, :3] = (np.eye(3) * 0.85 + 0.05) * (1 - float(u))
    R[:3, 3] = (1 - float(v)) / 3
    rest = 1 - theta
    x = np.array([rest / 2, rest / 3, rest / 6, theta], dtype=float)
    return R, x


def choose(counts):
    """One baseline only. Reuse the same protected proof for every policy."""
    try:
        cert, lim, points = infer_with_witnesses(counts, TARGET, ALPHA / 2)
        initial = _prefix(cert)
        plan = _resolution(initial, lim, CFG["threshold"], B, C, B, ALPHA, RESOLUTION_VERSIONS[0])
        contrast = contrast_request(initial, lim, T, B, C)
        sensitivity = allocation(initial, lim, points, T, B, C)
        return dict(plan=plan, points=points, contrast=contrast, sensitivity=sensitivity)
    except InferenceError as e:
        return dict(error=str(e), counts=counts)


def fit(counts, protected):
    try:
        cert, _ = infer(counts, TARGET, ALPHA / 2 if protected else ALPHA, precision=64)
        return _prefix(cert) if protected else cert
    except InferenceError as e:
        return dict(error=str(e))


def trial(rng, replica):
    index = int(rng.integers(2 * len(CFG["responses"])))
    R, x = population_at(index)
    q = R @ x
    y = rng.multinomial(N, q)
    cal = calibration(rng, K, R)
    a = choose(dict(y=y.tolist(), cal=cal.tolist()))
    donor = choose(dict(y=rng.multinomial(N, q).tolist(), cal=calibration(rng, K, R).tolist()))
    # Both requests are fixed before either extension is drawn.
    increments = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, B // C, R).tolist()),
    )
    fixed, protected = {}, {}
    for action, inc in increments.items():
        counts = dict(y=(y + inc.get("y", 0)).tolist(), cal=(cal + inc.get("cal", 0)).tolist())
        fixed[action] = fit(counts, False)
        protected[action] = fit(counts, True)
    return dict(
        replica=replica,
        world=index,
        subject=a,
        donor=donor,
        increments=increments,
        fixed=fixed,
        protected=protected,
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
