"""First switch for each input in archive order, without selection on outcomes."""

import argparse
import gzip
import json
from pathlib import Path

from axiom.adaptive import plan, finish
from axiom_portable.verify import inspect_proof, require
from .design import CFG, B, TARGET, labels
from .audit import verify_trial, parse


def generate(folder, out):
    out.mkdir(parents=True, exist_ok=False)
    found = {}
    for label in labels():
        with gzip.open(folder / (label + ".jsonl.gz"), "rb") as f:
            for i, line in enumerate(f):
                row = parse(line)
                if not row["choices"]:
                    continue
                native = row["choices"]["own"]
                for name, other in (("main", "cal"), ("calibration", "main")):
                    if name in found or native["action"] == row["choices"][other]["action"]:
                        continue
                    _, stats = verify_trial(row, i)
                    require(not stats["failures"], "unverified example")
                    counts = row["subject"]
                    locked = plan(counts, TARGET, CFG["threshold"], B, policy="resolution")
                    req = locked["request"]
                    require(
                        req["action"] == native["action"]
                        and req["resolution_ticks"] == native["ticks"],
                        "changed policy",
                    )
                    increment = row["increments"][req["action"]]
                    result, _ = finish(locked, increment)
                    require(result["final"] == row["ends"][req["action"]], "wrong ending")
                    report = inspect_proof(
                        result, initial=counts, pinned=locked, increment=increment
                    )
                    for key, value in dict(
                        counts=counts, plan=locked, increment=increment, result=result
                    ).items():
                        (out / f"{name}-{key}.json").write_text(
                            json.dumps(value, indent=2) + "\n", encoding="utf8"
                        )
                    found[name] = dict(
                        shard=label,
                        replica=i,
                        own=req["action"],
                        after_replacement=row["choices"][other]["action"],
                        outward=report["outward"],
                        decision=report["decision"],
                    )
                    if len(found) == 2:
                        (out / "index.json").write_text(
                            json.dumps(found, indent=2) + "\n", encoding="utf8"
                        )
                        print(found)
                        return
    raise ValueError("archive lacks a switch for both inputs")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    generate(args.folder, args.out)
