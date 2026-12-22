"""First pending example per contrast action in archive order, without outcome selection."""

import argparse
import gzip
import json
from pathlib import Path

from axiom.adaptive import plan, finish
from axiom_portable.verify import inspect_proof, require
from .design import CFG, B, TARGET, labels


def generate(folder, out):
    out.mkdir(parents=True, exist_ok=False)
    seen = set()
    for label in labels():
        with gzip.open(folder / (label + ".jsonl.gz")) as stream:
            for line in stream:
                row = json.loads(line)
                record = row["subject"]
                action = record["contrast"]["action"]
                if action == "stop" or action in seen:
                    continue
                counts = record["plan"]["initial"]["counts"]
                locked = plan(counts, TARGET, CFG["threshold"], B, policy="contrast")
                require(locked["request"] == record["contrast"], "different request")
                block = row["increments"][action]
                result, _ = finish(locked, block)
                require(result["final"] == row["protected"][action], "different terminal proof")
                data = inspect_proof(result, initial=counts, increment=block, pinned=locked)
                print(label, row["replica"], action, data["outward"], data["decision"])
                for key, value in dict(
                    counts=counts, plan=locked, increment=block, result=result
                ).items():
                    (out / f"{action}-{key}.json").write_text(
                        json.dumps(value, indent=2) + "\n", encoding="utf8"
                    )
                seen.add(action)
                if len(seen) == 2:
                    return
    raise ValueError("archive does not contain both actions")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    generate(args.folder, args.out)
