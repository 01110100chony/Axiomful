"""Run the frozen synthetic experiment from the repository root."""

import argparse
import csv
import gzip
import hashlib
import json
import os
from concurrent.futures import ProcessPoolExecutor
from fractions import Fraction
from pathlib import Path
import platform
from time import perf_counter

import numpy as np
import scipy

from axiom.certificate import infer
from axiom.lp import InferenceError
from axiom_portable.verify import decide
from policies import plan

HERE = Path(__file__).resolve().parent


def response(case):
    if case == "leitura_11":
        return np.kron([[0.98, 0.07], [0.02, 0.93]], [[0.97, 0.11], [0.03, 0.89]])
    sigma = float(case.split("_")[1])
    z = np.arange(4)
    R = np.exp(-0.5 * ((z[:, None] - z) / sigma) ** 2)
    return R / R.sum(0)


def truth_vector(case, truth):
    middle = [".03", ".02"] if case == "leitura_11" else [".30", ".15"]
    rest = [Fraction(x) for x in [*middle, truth]]
    return np.array([float(v) for v in [1 - sum(rest), *rest]])


def trial(rng, R, x, cfg, case, truth, threshold, replica):
    y = rng.multinomial(cfg["shots"], R @ x)
    pilot = np.column_stack([rng.multinomial(cfg["pilot_per_column"], p) for p in R.T])
    plans, chosen, times, errors = plan(
        pilot, y, cfg["budget"], cfg["exploration"], cfg["smoothing"], cfg["target"], cfg["alpha"]
    )
    draws = [
        rng.choice(len(p), size=max(k[j] for k in plans.values()), p=p) for j, p in enumerate(R.T)
    ]
    for name in cfg["policies"]:
        row = dict(
            case=case,
            truth=truth,
            threshold=threshold,
            replica=replica,
            policy=name,
            chosen=chosen if name == "previsao" else "",
            planning_s=times[name],
            inference_s=0,
            paid_pilot=int(pilot.sum()),
            discarded=0 if name == "uniforme" else int(pilot.sum()),
            used="",
            n0="",
            n1="",
            n2="",
            n3="",
            lower="",
            upper="",
            width="",
            covered="",
            decision="",
            false_decision="",
            verified=0,
            error=errors.get(name, ""),
        )
        cert = None
        if name in plans:
            sizes = plans[name]
            cal = np.column_stack(
                [np.bincount(seq[:k], minlength=len(y)) for k, seq in zip(sizes, draws)]
            )
            if name == "uniforme":
                cal += pilot
            row.update({f"n{j}": int(k) for j, k in enumerate(sizes + pilot.sum(0))})
            row["used"] = int(cal.sum())
            if row["used"] + row["discarded"] != cfg["budget"]:
                raise RuntimeError("budget mismatch")
            start = perf_counter()
            try:
                cert, (lo, hi) = infer(
                    dict(y=y.tolist(), cal=cal.tolist()),
                    cfg["target"],
                    cfg["alpha"],
                    precision=64,
                    design="fixed_multinomial" if name == "uniforme" else "fresh_after_pilot",
                )
            except InferenceError as e:
                row["error"] = str(e)
            row["inference_s"] = perf_counter() - start
            if cert is not None:
                t, v = Fraction(threshold), Fraction(truth)
                action = decide(lo, hi, t)
                wrong = (action == "above" and v <= t) or (action == "at_or_below" and v > t)
                row.update(
                    lower=str(lo),
                    upper=str(hi),
                    width=float(hi - lo),
                    covered=int(lo <= v <= hi),
                    decision=action,
                    false_decision=int(wrong),
                    verified=1,
                )
        yield row, cert


def run_case(args):
    cfg, case, threshold, truth, seed, out = args
    start = perf_counter()
    rng = np.random.default_rng(seed)
    R = response(case)
    x = truth_vector(case, truth)
    label = f"{case}_{truth}"
    rows = []
    with (
        (out / f"{label}.jsonl.gz").open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f,
    ):
        for i in range(cfg["runs"]):
            for row, cert in trial(rng, R, x, cfg, case, truth, threshold, i):
                rows.append(row)
                f.write((json.dumps(cert, separators=(",", ":")) + "\n").encode())
    print(label, len(rows), "rows", round(perf_counter() - start, 2), "seconds", flush=True)
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    start = perf_counter()
    cfg = json.loads((HERE / "protocol.json").read_bytes())
    configs = [(case, t, v) for case, t, values in cfg["cases"] for v in values]
    seeds = np.random.SeedSequence(cfg["seed"]).spawn(len(configs))
    args.out.mkdir(parents=True, exist_ok=False)
    jobs = [(cfg, *c, s, args.out) for c, s in zip(configs, seeds)]
    with (
        ProcessPoolExecutor(max_workers=args.workers) as pool,
        (args.out / "trials.csv").open("x", newline="") as f,
    ):
        for j, rows in enumerate(pool.map(run_case, jobs)):
            if j == 0:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader()
            writer.writerows(rows)
    meta = dict(
        python=platform.python_version(),
        platform=platform.platform(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        workers=args.workers,
        logical_cpus=os.cpu_count(),
        elapsed_s=perf_counter() - start,
        inputs={
            name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
            for name in ("protocol.json", "PROTOCOL.md")
        },
    )
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
