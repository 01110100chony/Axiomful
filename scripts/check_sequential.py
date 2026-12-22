"""Compare the proved Lean integer scanner to Python and the predeclared simulation probes."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples/sequential"
V = runpy.run_path(str(ROOT / "standalone/sequential.py"))
CORE = V["core"]


def cases():
    probes = json.loads((ROOT / "results/sequential/replay.json").read_bytes())
    CORE.require(len(probes) == 42, "missing probes")
    for item in probes.values():
        CORE.require(len(item["scores"]) == 4, "missing path")
        for scores, n, d in zip(item["scores"], item["cycles"], item["seq"], strict=True):
            CORE.require(len(scores) == 512, "incomplete trajectory")
            yield scores, (n, {1: "above", -1: "at_or_below", 0: "inconclusive"}[d])
    for name in ("before", "ramp", "alternating", "phase_up"):
        proof = CORE.load(EX / (name + ".json"))
        result = V["inspect"](proof, EX / "plan.csv", EX / (name + ".csv"))
        yield proof["scores"], (result["cycles"], result["decision"])
    for sign in (-1, 1):
        for n in (0, 1, 7, 8, 9, 510, 511, 512):
            yield [sign * 8] * n, None
        for lag in (0, 1, 63, 503, 504, 505):
            yield [0] * lag + [sign * 8] * (512 - lag), None
        for t in range(1, 9):
            for k in (7, 8, 16, 64, 256):
                yield [sign * t] * k + [-sign * t] * (512 - k), None
    yield [0] * 512, (512, "inconclusive")


def compare():
    lines = []
    expected = []
    for scores, known in cases():
        n, label, _ = V["scan"](scores)
        if known is not None and known != (n, label):
            raise ValueError("portable prefix mismatch")
        lines.append(" ".join(map(str, [len(scores), *(s + 8 for s in scores)])) + "\n")
        expected.append(f"{n} {label or 'continue'}")
    payload = "".join(lines).encode("ascii")
    out = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckSequential.lean"],
        cwd=ROOT / "formal",
        input=payload,
        stdout=subprocess.PIPE,
        check=True,
    )
    if out.stdout.decode("ascii").splitlines() != expected:
        raise ValueError("Lean first crossing mismatch")
    return dict(
        paths=len(lines),
        outcomes=Counter(s.split()[1] for s in expected),
        input_sha256=hashlib.sha256(payload).hexdigest(),
        output_sha256=hashlib.sha256("\n".join(expected).encode()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = compare()
    path = ROOT / "results/formal/sequential.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(path.read_bytes()) != result:
        raise ValueError("stale sequential comparisons")
    print(result["paths"], "sequential paths agree on time and verdict")
