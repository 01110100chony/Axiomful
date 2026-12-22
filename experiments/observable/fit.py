"""Fit on audited historical pairs only. No new test stream is opened."""

from fractions import Fraction as F
import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
A = runpy.run_path(str(HERE.parent / "mixture/audit.py"))
require = A["require"]


def solve(rows, k):
    # Integer normal equations with exact elimination, unpenalized intercept.
    s = D["S"]
    M = [
        [
            F(sum(x[i] * x[j] for x, y in rows) + int(i == j and i > 0) * D["CFG"]["ridge"] * s * s)
            for j in range(k)
        ]
        + [F(sum(x[i] * y * s for x, y in rows))]
        for i in range(k)
    ]
    for i in range(k):
        M[i] = [v / M[i][i] for v in M[i]]
        for j in range(k):
            if j != i:
                M[j] = [a - M[j][i] * b for a, b in zip(M[j], M[i])]
    return [round(r[-1] * 10**12) for r in M]


def training(folder):
    verified, report = A["read"](folder)
    require(not report["failures"], "failed training record")
    offset = 0
    for name in A["D"]["labels"]():
        with gzip.open(folder / (name + ".jsonl.gz"), "rb") as f:
            for line in f:
                r = verified[offset]
                offset += 1
                if not r["pending"] or r["budget"] != D["CFG"]["budget"]:
                    continue
                raw = json.loads(line)
                p = raw["plan"]
                c = raw["counts"]
                j = p["initial"]["region"]["rows"][0]
                x, _, delta, _ = D["L"]["estimate"](c, j, D["T"], D["L"]["directions"](c["cal"]))
                require(
                    x is not None and list(map(str, x)) == r["scores"]["masses"],
                    "training estimate mismatch",
                )
                yield (
                    D["features"](p, x, delta),
                    r["outcomes"]["measure"]["correct"] - r["outcomes"]["calibrate"]["correct"],
                )
    require(offset == report["trials"], "lost records")


def fit(folder):
    rows = list(training(folder))
    return dict(
        n=len(rows),
        source="0.11 grid, pending large blocks",
        training_sha256=hashlib.sha256(
            json.dumps(rows, separators=(",", ":")).encode()
        ).hexdigest(),
        coefficient_scale=10**12,
        coefficients={k: solve(rows, n) for k, n in (("base", 6), ("augmented", 11))},
    )


if __name__ == "__main__":
    model = fit(Path(sys.argv[1]))
    path = HERE / "model.json"
    if path.exists():
        require(model == json.loads(path.read_bytes()), "different frozen model")
    else:
        path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf8", newline="\n")
    print(model)
