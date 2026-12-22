"""Reconstruct the frozen frequency tables exclusively from the 0.12 archive."""

import gzip
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
A = runpy.run_path(str(HERE.parent / "observable/audit.py"))
require = A["require"]


def fit(folder):
    rows, audit = A["read"](folder)
    require(not audit["failures"] and audit["trials"] == 9000, "invalid development set")
    bins = [
        dict(
            n=0,
            discordant=0,
            groups={
                f"{n}_{a}": dict.fromkeys(D["ACTIONS"], 0)
                for n in D["CFG"]["main"]
                for a in D["ACTIONS"]
            },
        )
        for _ in range(1 + len(D["CFG"]["mean_cut_percent"]))
    ]
    seq = iter(rows)
    h = hashlib.sha256()
    for name in A["D"]["labels"]():
        h.update(bytes.fromhex(audit["cells"][name]["records_sha256"]))
        with gzip.open(folder / (name + ".jsonl.gz"), "rb") as f:
            for line in f:
                s = next(seq)
                if not s["pending"]:
                    continue
                plan = json.loads(line)["plan"]
                k, key = D["cell"](plan)
                b = bins[k]
                b["n"] += 1
                m, c = [s["outcomes"][a]["correct"] for a in D["ACTIONS"]]
                if m != c:
                    b["discordant"] += 1
                    b["groups"][key]["measure" if m else "calibrate"] += 1
    require(
        next(seq, None) is None and sum(b["n"] for b in bins) == 4820, "missing development rows"
    )
    return dict(
        source="0.12 pending",
        sha256_of_stream_digests=h.hexdigest(),
        n=sum(b["n"] for b in bins),
        discordant=sum(b["discordant"] for b in bins),
        bins=bins,
    )


if __name__ == "__main__":
    model = fit(Path(sys.argv[1]))
    path = HERE / "model.json"
    if path.exists():
        require(json.loads(path.read_bytes()) == model, "different model")
    else:
        path.write_text(json.dumps(model, indent=2) + "\n", encoding="utf8", newline="\n")
    print([(b["n"], b["discordant"]) for b in model["bins"]])
