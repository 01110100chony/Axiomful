"""Export an offline, read-only view of all binary benchmark cells (stdlib only)."""

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "results" / "binary"
EVENTS = ("correct", "abstain", "wrong", "covered", "unavailable")
MODES = ("uniform_projection", "binary")


def index(name, fields):
    with (OUT / name).open(encoding="utf8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    items = {tuple(r[f] for f in fields): r for r in rows}
    if len(items) != len(rows):
        raise ValueError(f"duplicate key in {name}")
    return items


def data():
    design = json.loads((HERE.parent / "comparison/protocol.json").read_bytes())
    summary = json.loads((OUT / "summary.json").read_bytes())
    fields = ("profile", "allocation", "x_percent")
    arms = index("exact.csv", (*fields, "method"))
    rates = index("rates.csv", (*fields, "seed", "method"))
    pairs = index("paired.csv", (*fields, "seed"))
    seeds = [r["seed"] for r in summary["replications"]]
    cells = []
    for budget in design["allocations"]:
        for profile in design["profiles"]:
            for x in design["x_percent"]:
                key = profile["id"], budget["id"], str(x)
                limits, observed = [], []
                for mode in MODES:
                    row = arms.pop((*key, mode))
                    limits.append([[int(row[k + "_floor"]), int(row[k + "_ceil"])] for k in EVENTS])
                for seed in seeds:
                    pair = pairs.pop((*key, str(seed)))
                    a, b = (rates.pop((*key, str(seed), method)) for method in MODES)
                    observed.append(
                        [
                            [
                                int(a[k]),
                                int(b[k]),
                                int(pair[k + "_net_low"]),
                                int(pair[k + "_net_high"]),
                            ]
                            for k in EVENTS
                        ]
                    )
                cells.append(
                    dict(
                        budget=budget["per_state"],
                        profile=profile["id"],
                        x=x,
                        limits=limits,
                        observed=observed,
                    )
                )
    if arms or rates or pairs:
        raise ValueError("extra benchmark records")
    return dict(
        cells=cells,
        profiles=design["profiles"],
        xs=design["x_percent"],
        seeds=seeds,
        n=design["replicates"],
        grid=design["grid"],
    )


def render():
    template = (HERE / "explorer.html").read_text(encoding="utf8")
    payload = json.dumps(data(), separators=(",", ":")).replace("<", "\\u003c")
    placeholder = '"__AXIOM_BENCHMARK__"'
    if template.count(placeholder) != 1:
        raise ValueError("missing benchmark placeholder")
    return template.replace(placeholder, payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="new self-contained HTML file")
    args = parser.parse_args()
    page = render()
    with args.out.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(page)
    print(args.out)
