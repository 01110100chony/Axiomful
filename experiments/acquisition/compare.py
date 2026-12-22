"""Compare every uncompressed scientific record against a separately simulated run."""

import gzip
import hashlib
import json
from pathlib import Path
import sys


def compare(folder, repeat):
    if folder.resolve() == repeat.resolve():
        raise ValueError("expected a separate replay")
    audit = json.loads((folder / "audit.json").read_bytes())
    inputs = audit["inputs"]
    for d in (folder, repeat):
        env = json.loads((d / "environment.json").read_bytes())
        streams = {p.name.removesuffix(".jsonl.gz") for p in d.glob("*.jsonl.gz")}
        if inputs != env["inputs"] or streams != audit["cells"].keys():
            raise ValueError("different design")
    hashes = {}
    for cell, meta in audit["cells"].items():
        for d in (folder, repeat):
            with gzip.open(d / (cell + ".jsonl.gz"), "rb") as f:
                digest = hashlib.file_digest(f, "sha256").hexdigest()
            if digest != meta["records_sha256"]:
                raise ValueError(f"different proof stream for {cell} in {d}")
        hashes[cell] = digest
    return dict(
        identical_records=audit.get("trials", audit["verified"] + audit["failures"]), sha256=hashes
    )


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
