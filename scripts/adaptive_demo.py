"""Generate two independent synthetic blocks for the original example. Neither is a policy input."""

import argparse
import json
from pathlib import Path

import numpy as np

from axiom.adaptive import finish, plan
from axiom_portable.verify import inspect_proof, load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    counts = load(Path(__file__).resolve().parents[1] / "examples/counts.json")
    args.out.mkdir(parents=True, exist_ok=False)
    for name, cost in [("calibrate", 1), ("measure", 4)]:
        locked = plan(counts, 3, "0.45", 8192, calibration_cost=cost)
        if locked["request"]["action"] != name:
            raise ValueError("unexpected example choice")
        rng = np.random.default_rng(107421 + cost)
        R = np.kron([[0.98, 0.07], [0.02, 0.93]], [[0.97, 0.11], [0.03, 0.89]])
        if name == "measure":
            extra = {"y": rng.multinomial(8192, R @ np.array([0.48, 0.03, 0.02, 0.47])).tolist()}
        else:
            extra = {"cal": np.column_stack([rng.multinomial(2048, p) for p in R.T]).tolist()}
        final, _ = finish(locked, extra)
        for key, document in [("plan", locked), ("increment", extra), ("result", final)]:
            (args.out / f"{name}-{key}.json").write_text(
                json.dumps(document, indent=2) + "\n", encoding="utf8"
            )
        print(name, inspect_proof(final, initial=counts, pinned=locked, increment=extra))


if __name__ == "__main__":
    main()
