"""Isolate the two streams in the resolution score with a paired factorial design."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import _prefix, _projected_forecasts
from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom_portable.verify import score_continuation, decide
from experiments.adaptive.simulate import calibration
from experiments.frequencies.simulate import population_at
from .design import ALPHA, B, C, CFG, K, N, T, TARGET, RATES, EACH, sources, inputs, labels


def prefix(counts):
    try:
        cert, limits = infer(counts, TARGET, ALPHA / 2, precision=64)
        return _prefix(cert), limits
    except InferenceError as exc:
        return {"error": str(exc)}, None


def score(counts):
    """No access to eligibility, subject outcomes, population or future data."""
    try:
        forecasts = _projected_forecasts(counts, TARGET, B, EACH, RATES)
        ticks, action = score_continuation(counts, TARGET, T, forecasts, RATES, B, EACH, C)
        return dict(forecasts=forecasts, ticks=ticks, action=action)
    except InferenceError as exc:
        return dict(error=str(exc), action="measure")


def trial(rng, replica):
    index = int(rng.integers(2 * len(CFG["responses"])))
    R, x = population_at(index)
    q = R @ x
    y = rng.multinomial(N, q)
    cal = calibration(rng, K, R)
    subject = dict(y=y.tolist(), cal=cal.tolist())
    donor = dict(y=rng.multinomial(N, q).tolist(), cal=calibration(rng, K, R).tolist())
    first, limits = prefix(subject)
    pending = limits is not None and decide(*limits, T) == "inconclusive"
    choices = {}
    reference = None
    if pending:
        choices = {name: score(table) for name, table in sources(subject, donor).items()}
        # Replication marker only. It cannot remove a subject or change any score.
        reference, _ = prefix(donor)
    increments = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, B // C, R).tolist()),
    )
    ends = {}
    if pending:
        for action, inc in increments.items():
            end = dict(y=(y + inc.get("y", 0)).tolist(), cal=(cal + inc.get("cal", 0)).tolist())
            ends[action], _ = prefix(end)
    return dict(
        replica=replica,
        world=index,
        subject=subject,
        donor=donor,
        initial=first,
        reference=reference,
        choices=choices,
        increments=increments,
        ends=ends,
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
