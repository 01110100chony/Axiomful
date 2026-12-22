"""Paired out-of-sample evaluation of resolution forecasts."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import _resolution, _prefix
from axiom.certificate import infer, infer_with_witnesses
from axiom.lp import InferenceError
from axiom_portable.verify import allocation, branch_rates, rank_forecasts, RESOLUTION_VERSIONS
from experiments.acquisition.simulate import population
from experiments.adaptive.simulate import calibration

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())
ALPHA = F(CFG["alpha"])
B = CFG["budget"]
TARGET = CFG["target"]


def fit(counts, rate, prefix=False, held=False):
    try:
        cert, _ = infer(
            counts,
            TARGET,
            rate,
            precision=64,
            design="fresh_after_pilot" if held else "fixed_multinomial",
        )
        return _prefix(cert) if prefix else cert
    except InferenceError as e:
        return {"error": str(e)}


def pilot_choice(counts, t, c, h, balance):
    try:
        cert, lim, points = infer_with_witnesses(counts, TARGET, ALPHA / 2)
        first = _prefix(cert)
        action = allocation(first, lim, points, F(t), B // 16, c, h // 16)["action"]
        return dict(initial=first, points=points), balance if action == "stop" else action
    except InferenceError as e:
        return {"error": str(e)}, balance


def select(counts, t, c, h, version, rates, balance):
    try:
        cert, lim, points = infer_with_witnesses(counts, TARGET, min(rates.values()))
        first = _prefix(cert)
        control = allocation(first, lim, points, F(t), B, c, h)["action"]
        locked = _resolution(first, lim, t, B, c, h, ALPHA, version)
        req = locked["request"]
        pending = req["action"] != "stop"
        actions = dict(
            resolution=req["action"],
            sensitivity=control,
            protected_balance=balance if pending else "stop",
            probability_only=rank_forecasts(
                req["resolution_ticks"], req["prices"], rates, counts, c, False
            )
            if pending
            else "stop",
        )
        return dict(plan=locked, points=points, actions=actions)
    except InferenceError as e:
        return {"error": str(e)}


def trial(rng, R, q, case, i):
    label, _, n, k, _, t, c, h, mode = case
    balance = "measure" if n <= k * c else "calibrate"
    y0 = rng.multinomial(n // 16, q)
    r0 = calibration(rng, k // 16, R)
    first = dict(y=y0.tolist(), cal=r0.tolist())
    pilot, choice = pilot_choice(first, t, c, h, balance)
    yr = rng.multinomial(n - n // 16, q)
    rr = calibration(rng, k - k // 16, R)
    counts = dict(y=(y0 + yr).tolist(), cal=(r0 + rr).tolist())
    version = RESOLUTION_VERSIONS[int(mode == "weighted")]
    rates = branch_rates(counts, ALPHA, c, version)
    locked = select(counts, t, c, h, version, rates, balance)
    # All actions have been fixed. Draw both potential continuations even on failure.
    increments = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, 4 * (h // (4 * c)), R).tolist()),
    )
    fixed, protected = {}, {}
    for a, extra in increments.items():
        held = dict(y=(yr + extra.get("y", 0)).tolist(), cal=(rr + extra.get("cal", 0)).tolist())
        final = dict(y=(y0 + held["y"]).tolist(), cal=(r0 + held["cal"]).tolist())
        fixed[a] = fit(final, ALPHA)
        protected[a] = fit(final, rates[a], True)
        if choice == a:
            holdout = fit(held, ALPHA, held=True)
    return dict(
        cell=label,
        replica=i,
        pilot_counts=first,
        pilot=pilot,
        pilot_action=choice,
        counts=counts,
        locked=locked,
        increments=increments,
        fixed=fixed,
        protected=protected,
        heldout=holdout,
    )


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
