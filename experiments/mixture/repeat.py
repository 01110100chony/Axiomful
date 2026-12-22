"""Bitwise replay of a complete uncompressed shard including both endpoints."""

import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from axiom_portable.verify import require
from .audit import save
from .simulate import CFG, trial


def repeat(folder):
    rng = np.random.Generator(np.random.PCG64(np.random.SeedSequence(CFG["seed"]).spawn(1)[0]))
    h = hashlib.sha256()
    with gzip.open(folder / "part_00.jsonl.gz", "rb") as f:
        for i in range(CFG["per_shard"]):
            line = (
                json.dumps(trial(rng, i), separators=(",", ":"), allow_nan=False) + "\n"
            ).encode()
            require(f.readline() == line, f"changed subject {i}")
            h.update(line)
        require(not f.read(1), "extra records")
    save(
        folder / "repeat.json",
        dict(shard="part_00", matched=CFG["per_shard"], records_sha256=h.hexdigest()),
    )


if __name__ == "__main__":
    repeat(Path(sys.argv[1]))
