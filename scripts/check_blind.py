"""Differential checks of the integer candidate, alarm time, and conditional release."""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
V = runpy.run_path(str(ROOT / "standalone/blind.py"))


def cases():
    saved = json.loads((ROOT / "results/blind/replay.json").read_bytes())
    if len(saved) != 45:
        raise ValueError("missing simulations")
    for cell in saved.values():
        if len(cell["paths"]) != 2:
            raise ValueError("missing path")
        for i, path in enumerate(cell["paths"]):
            codes = [16 * q + 8 * a + 4 * b + 2 * c + d for q, a, b, c, d, _ in path]
            yield codes, (cell["candidate"][i] * cell["candidate_cycles"][i], cell["alarm"][i])
    for k in range(112):
        yield [k] * 512, None
    neutral = 3 * 16 + 8 + 2
    for j in (1, 2, 4, 8):
        for start in (0, 1, 490, 501, 502):
            yield [neutral] * start + [neutral ^ j] * (512 - start), None
    for n in (0, 7, 8, 10, 11, 64, 500, 512):
        yield [0] * n + [111] * (512 - n), None


def compare():
    lines = []
    expected = []
    for codes, reference in cases():
        t, a = V["scan"](codes)
        if reference is not None and (t, a) != reference:
            raise ValueError("stored trajectory mismatch")

        def release(assume):
            label = V["outcome"](t, a, assume)[0]
            return {"above": abs(t), "at_or_below": -abs(t), "inconclusive": 0}[label]

        expected.append(f"{t} {a} {release(True)} {release(False)}")
        lines.append(" ".join(map(str, codes)) + "\n")
    payload = "".join(lines).encode("ascii")
    out = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckBlind.lean"],
        cwd=ROOT / "formal",
        input=payload,
        stdout=subprocess.PIPE,
        check=True,
    )
    if out.stdout.decode("ascii").splitlines() != expected:
        raise ValueError("Lean blind replay mismatch")
    return dict(
        paths=len(expected),
        input_sha256=hashlib.sha256(payload).hexdigest(),
        output_sha256=hashlib.sha256("\n".join(expected).encode()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    result = compare()
    path = ROOT / "results/formal/blind.json"
    if args.record:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(path.read_bytes()) != result:
        raise ValueError("stale blind comparison")
    print(result["paths"], "blinded audits agree on candidate, alert time and both release modes")
