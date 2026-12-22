"""Fresh independent fixed-size confirmation with a single shared balanced outcome."""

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

from .design import HERE, CFG
from .simulate import draws, population, record

PLAN = json.loads((HERE / "confirmation.json").read_bytes())


def simulate_block(block):
    rows = []
    for i, main, cal in block:
        for arm, (n, k) in PLAN["sizes"].items():
            result = record(dict(y=main[n], cal=cal[k]))
            row = dict(cell="confirmation", arm=arm, replica=i, **result)
            rows.append(json.dumps(row, separators=(",", ":"), allow_nan=False))
    return ("\n".join(rows) + "\n").encode()


def blocks():
    rng = np.random.Generator(np.random.PCG64(PLAN["seed"]))
    R, x = population(PLAN)
    batch = []
    for i in range(PLAN["replicates"]):
        batch.append((i, *draws(rng, R, R @ x, PLAN["sizes"].values())))
        if len(batch) == 50:
            yield batch
            batch = []
    if batch:
        yield batch


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--workers", type=int, default=4)
    args = p.parse_args()
    if any(PLAN[k] != CFG[k] for k in ("target", "alpha", "family_error", "min_gain")):
        raise ValueError("incompatible analysis settings")
    start = perf_counter()
    args.out.mkdir(parents=True, exist_ok=False)
    inputs = {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("confirmation.json", "CONFIRMATION.md")
    }
    with (
        ProcessPoolExecutor(max_workers=args.workers) as pool,
        (args.out / "confirmation.jsonl.gz").open("xb") as raw,
        gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as f,
    ):
        for result in pool.map(simulate_block, blocks()):
            f.write(result)
    meta = dict(
        inputs=inputs,
        elapsed_s=perf_counter() - start,
        python=platform.python_version(),
        platform=platform.platform(),
        numpy=np.__version__,
        scipy=scipy.__version__,
        workers=args.workers,
    )
    (args.out / "environment.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf8")
    print(meta)


if __name__ == "__main__":
    main()
