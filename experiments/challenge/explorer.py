"""Regenerate or check the offline comparison from the two result tables."""

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(folder):
    design = json.loads((HERE / "protocol.json").read_bytes())
    with (folder / "risks.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (folder / "exact_under.csv").open() as f:
        exact = {(r["profile"], r["arm"]): int(r["upper"]) for r in csv.DictReader(f)}
    data = {}
    for p in design["profiles"]:
        key = p["id"]
        data[key] = dict(config=p, samples={})
        for x in design["x_percent"]:
            arms = {}
            for row in rows:
                if (row["profile"], int(row["x"])) != (key, x):
                    continue
                name = row["arm"]
                fields = "correct wrong open supported median q25 q75 net_low net_high"
                arms[name] = {k: int(row[k]) if row[k] else None for k in fields.split()}
                arms[name]["under"] = exact.get((key, name))
                if sum(arms[name][k] for k in ("correct", "wrong", "open")) != design["replicates"]:
                    raise ValueError("incomplete outcomes")
            if len(arms) != 8:
                raise ValueError("incomplete comparison")
            data[key]["samples"][x] = arms
    payload = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    return (HERE / "explorer.html.in").read_text(encoding="utf8").replace("__DATA__", payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    body = render(args.folder).encode()
    path = args.folder / "explorer.html"
    if args.record:
        with path.open("xb") as f:
            f.write(body)
    elif path.read_bytes() != body:
        raise ValueError("stale explorer")
    print("50 paired scenarios, 400 results")
