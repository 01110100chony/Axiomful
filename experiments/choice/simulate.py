"""Simulate paired potential outcomes after fixing four acquisition choices."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
import json
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.adaptive import _prefix, plan
from axiom.certificate import _solve_sample
from axiom.lp import InferenceError
from axiom.model import Sample
from experiments.frequencies.simulate import population_at
from experiments.adaptive.simulate import calibration
from .design import ACTIONS, ALPHA, ARMS, B, C, CFG, K, N, TARGET, THRESHOLD, inputs, labels, world


def population(suite, index, order):
    if suite == "reference":
        R, x = population_at(index)
    else:
        theta = world(suite, index)[1]
        spec = CFG["transfer"][index // 2][2]
        if len(spec) == 2:
            u, v = np.array(spec) / 100
            R = np.empty((4, 4))
            R[3, :] = [u, u, u, v]
            R[:3, :3] = (1 - u) * (np.eye(3) * 0.85 + 0.05)
            R[:3, 3] = (1 - v) / 3
        else:
            R = np.array(spec) / 100
        x = np.array([*[float((1 - theta) * w / 100) for w in (45, 35, 20)], float(theta)])
    return R[order], x


def choose(counts):
    try:
        p = plan(
            counts,
            TARGET,
            THRESHOLD,
            B,
            alpha=ALPHA,
            calibration_cost=C,
            policy="adjusted",
            region="cross",
        )
    except InferenceError as exc:
        return dict(error=str(exc)), dict.fromkeys(ARMS, "failed")
    r = p["request"]
    if r["action"] not in ACTIONS:
        return p, dict.fromkeys(ARMS, r["action"])
    return p, dict(
        triage=r["adjustment"]["reference_action"],
        adjusted=r["action"],
        measure="measure",
        calibrate="calibrate",
    )


def terminal(p, counts):
    try:
        s = Sample.parse(counts, TARGET, ALPHA / 2)
        proof, _, _ = _solve_sample(s, 64, "fixed_multinomial", p["initial"]["region"], frozen=True)
        return _prefix(proof)
    except InferenceError as exc:
        return dict(error=str(exc))


def trial(rng, replica, suite):
    if suite == "reference":
        index = int(rng.integers(10))
        order = [3, 1, 2, 0] if rng.integers(2) else [0, 1, 2, 3]
    else:
        index = int(rng.integers(2 * len(CFG["transfer"])))
        order = rng.permutation(4).tolist()
    R, x = population(suite, index, order)
    q = R @ x
    y = rng.multinomial(N, q)
    cal = calibration(rng, K, R)
    counts = dict(y=y.tolist(), cal=cal.tolist())
    p, actions = choose(counts)
    inc = dict(
        measure=dict(y=rng.multinomial(B, q).tolist()),
        calibrate=dict(cal=calibration(rng, B // C, R).tolist()),
    )
    ends = {}
    if actions["adjusted"] in ACTIONS:
        for action, block in inc.items():
            future = dict(
                y=(y + block.get("y", 0)).tolist(), cal=(cal + block.get("cal", 0)).tolist()
            )
            ends[action] = terminal(p, future)
    return dict(
        replica=replica,
        suite=suite,
        world=index,
        order=order,
        counts=counts,
        plan=p,
        actions=actions,
        increments=inc,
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
                (
                    json.dumps(
                        trial(rng, i, label.split("_")[0]), separators=(",", ":"), allow_nan=False
                    )
                    + "\n"
                ).encode()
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
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(labels()))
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
