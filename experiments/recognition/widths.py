"""Descriptive mean widths with deterministic outward rounding and paired stream checks."""

import argparse
import hashlib
from pathlib import Path

from axiom_portable.verify import GRID
from experiments.temporal.run import write_csv
from .audit import clip, inputs
from .design import CAPS, P, R, TICKS, generate, require


def widths(folder):
    rows, probes, tables = inputs(folder)
    result = []
    index = {(r["profile"], r["x"], r["cap"]): r for r in rows if r["arm"] == "bounded"}
    for pid, p in enumerate(P["profiles"]):
        name = p["id"]
        for x in P["x_percent"]:
            paths = generate(pid, x)
            require(
                hashlib.sha256(paths.tobytes()).hexdigest() == probes[f"{name}/{x}"]["sha256"],
                "stream digest",
            )
            accum = {k: [0, 0, 0] for k in CAPS}
            for counts in paths.sum(axis=1).tolist():
                boxes = [tables[str(t)][n] for t, n in zip(TICKS, counts, strict=True)]
                for k in CAPS:
                    bounds = clip(boxes, k, x)
                    if bounds is None:
                        continue
                    a, b, c, d = bounds[:4]
                    num = (b * c - a * d) * GRID
                    den = b * d
                    accum[k][0] += num // den
                    accum[k][1] += -(-num // den)
                    accum[k][2] += 1
            for k, (lft, rgt, n) in accum.items():
                require(n == R - index[name, x, k]["empty"], "unexpected compatible count")
                result.append(
                    dict(
                        profile=name,
                        x=x,
                        cap=k,
                        compatible=n,
                        mean_low=lft // n if n else None,
                        mean_high=-(-rgt // n) if n else None,
                    )
                )
    return write_csv(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    report = widths(args.folder)
    path = args.folder / "widths.csv"
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(report)
    else:
        require(report.encode() == path.read_bytes(), "different widths")
    print("Verified", len(report.splitlines()) - 1, "descriptive means")
