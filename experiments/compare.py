"""Compare non-timing outcomes and all proof records across two local runs."""

import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys


def outcomes(folder):
    with (folder / "trials.csv").open(newline="") as f:
        for row in csv.DictReader(f):
            del row["planning_s"], row["inference_s"]
            yield row


def proofs(folder):
    return {
        p.name: sha256(gzip.decompress(p.read_bytes())).hexdigest()
        for p in sorted(folder.glob("*.jsonl.gz"))
    }


def compare(a, b):
    n = 0
    for n, (left, right) in enumerate(zip(outcomes(a), outcomes(b), strict=True), 1):
        if left != right:
            raise ValueError(f"trial {n} differs")
    hashes = proofs(a)
    if not hashes or hashes != proofs(b):
        raise ValueError("different proof records")
    print(
        json.dumps(dict(identical_non_timing_rows=n, matching_uncompressed_sha256=hashes), indent=2)
    )


if __name__ == "__main__":
    compare(Path(sys.argv[1]), Path(sys.argv[2]))
