"""Derive checked observed prefixes from the three existing full temporal fixtures."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from axiom.sequential import checkpoint
from axiom_portable.sequential import read_prefix, scan
from experiments.temporal.design import require

SOURCE = Path(__file__).resolve().parents[2] / "examples/temporal"


def fixtures():
    plan = SOURCE / "plan.csv"
    yield "plan.csv", plan.read_bytes()
    with TemporaryDirectory() as folder:
        target = Path(folder) / "prefix.csv"
        for name in ["ramp", "alternating", "phase_up"]:
            source = SOURCE / (name + ".csv")
            scores, _, _ = read_prefix(plan, source)
            n = scan(scores)[0]
            cases = [(name, n)]
            if name == "ramp":
                cases.append(("before", n - 1))
            for label, t in cases:
                raw = b"".join(source.read_bytes().splitlines(keepends=True)[: 1 + 10 * t])
                target.write_bytes(raw)
                data, result = checkpoint(plan, target)
                print(label, t, result["action"], result["decision"])
                yield label + ".csv", raw
                yield label + ".json", (json.dumps(data, indent=2) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    for name, raw in fixtures():
        path = args.folder / name
        if args.record:
            with path.open("xb") as f:
                f.write(raw)
        else:
            require(path.read_bytes() == raw, "stale example " + name)
