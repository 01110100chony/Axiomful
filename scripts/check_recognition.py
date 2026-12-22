"""Check five-channel tail grids and rational compatible sets against Lean."""

import argparse
from fractions import Fraction as F
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "results/recognition"
V = runpy.run_path(str(ROOT / "standalone/recognition.py"))
CORE = V["core"]
G = CORE.GRID
KEYS = [12, 1, 1, 3, 3]


def cases(tables):
    probes = json.loads((DIR / "replay.json").read_bytes())
    if len(probes) != 48:
        raise ValueError("missing cells")
    for name, probe in probes.items():
        x = F(int(name.split("/")[1]), 100)
        for i, counts in enumerate(probe["counts"]):
            boxes = [tables[str(k)][t] for k, t in zip(KEYS, counts, strict=True)]
            for cap, prior in probe["caps"].items():
                yield (
                    boxes,
                    F(int(cap), 100),
                    (prior["decision"][i], prior["miss"][i], prior["empty"][i], x),
                )
    for bounds in product(([0, 0], [G, G], [G // 2, G // 2], [0, G]), repeat=5):
        for cap in (F(0), F(1, 3), F(1)):
            yield list(bounds), cap, None
    for shift in (-1, 0, 1):
        for cap in (F(0), F(3, 4), F(1) - F(1, 10**40), F(1)):
            yield [[G // 2 + shift] * 2, [G] * 2, [0] * 2, [G] * 2, [0] * 2], cap, None


def compare():
    tables = json.loads((DIR / "bands.json").read_bytes())
    lines = []
    expected = []
    for boxes, r, known in cases(tables):
        result = V["project"](boxes, r)
        label = V["decide"](result)
        if known is not None:
            code, miss, empty, x = known
            if (
                (result is None) != empty
                or (result is None or not result[0] <= x <= result[1]) != miss
                or {"above": 1, "at_or_below": -1, "inconclusive": 0}[label] != code
            ):
                raise ValueError("saved projection differs")
        if result is None:
            expected.append("empty")
        else:
            lft, rgt = result
            expected.append(
                f"{lft.numerator} {lft.denominator} {rgt.numerator} {rgt.denominator} {label}"
            )
        lines.append(" ".join(map(str, [r.numerator, r.denominator, G, *sum(boxes, [])])) + "\n")
    payload = "".join(lines).encode("ascii")
    out = subprocess.run(
        ["lake", "env", "lean", "-DwarningAsError=true", "--run", "CheckRecognition.lean"],
        cwd=ROOT / "formal",
        input=payload,
        stdout=subprocess.PIPE,
        check=True,
    )
    if out.stdout.decode("ascii").splitlines() != expected:
        raise ValueError("Lean projection differs")
    tails = {}
    for k, n in [(12, 3072), (1, 512), (3, 512)]:
        table = tables[str(k)]
        if len(table) != n + 1:
            raise ValueError("band grid")
        for i, (low, high) in enumerate(table):
            CORE.check_box(i, n, low, high, F(k, 800))
            for t, u in [(i, low), (n - i, G - high)]:
                tails[f"{n} {t} {u} {G - u} {k} 800 {2**112} {2**24}\n"] = None
    check = runpy.run_path(str(ROOT / "scripts/check_paired.py"))["check_batch"]
    check(list(tails))
    return dict(
        projections=len(lines),
        distinct_tail_inputs=len(tails),
        tail_sha256=hashlib.sha256("".join(tails).encode()).hexdigest(),
        input_sha256=hashlib.sha256(payload).hexdigest(),
        output_sha256=hashlib.sha256("\n".join(expected).encode()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    result = compare()
    path = ROOT / "results/formal/recognition.json"
    if parser.parse_args().record:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8", newline="\n")
    elif json.loads(path.read_bytes()) != result:
        raise ValueError("stale recognition audit")
    print(
        result["projections"],
        "recognition intervals and",
        result["distinct_tail_inputs"],
        "distinct tails agree",
    )
