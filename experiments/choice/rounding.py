"""Post hoc sampling diagnostic. Reset the alternate generator at every subject."""

import gzip
import json
from pathlib import Path
import sys

import numpy as np

from .check import recreate
from .design import CFG, labels


def compare(folder):
    seeds = np.random.SeedSequence(CFG["seed"]).spawn(len(labels()))
    n = 0
    changes = []
    for label, seed in zip(labels(), seeds, strict=True):
        if not label.startswith("transfer_"):
            continue
        rng = np.random.Generator(np.random.PCG64(seed))
        alternate = np.random.Generator(np.random.PCG64(0))
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for line in f:
                row = json.loads(line)
                alternate.bit_generator.state = rng.bit_generator.state
                recreate(rng, row)
                n += 1
                try:
                    recreate(alternate, row, round_once=True)
                except ValueError as error:
                    if str(error) != "input mismatch":
                        raise
                    changes.append([label, row["replica"], row["world"]])
    if n != CFG["shards_per_suite"] * CFG["per_shard"]:
        raise ValueError("missing subjects")
    report = dict(transfer_subjects=n, different_inputs=len(changes), shard_replica_world=changes)
    (folder / "rounding.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
    print(n, len(changes), changes[:3])


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
