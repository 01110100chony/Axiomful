"""Shared integrity checks and deterministic training from audited pairs."""

from pathlib import Path
import gzip
import hashlib
import json
import runpy

HERE = Path(__file__).resolve().parent
D = runpy.run_path(str(HERE / "design.py"))
BASE = runpy.run_path(str(HERE.parent / "frequencies/audit.py"))
V = BASE["V"]
require = V["require"]
CFG = D["CFG"]


def save(path, report):
    path.write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf8", newline="\n"
    )


def read(folder, split, model=None):
    require((split == "validation") == (model is not None), "model for wrong split")
    report = json.loads((folder / "audit.json").read_bytes())
    labels = D["labels"](split)
    require(
        report["inputs"] == D["inputs"](model)
        and report["split"] == split
        and set(report["cells"]) == set(labels),
        "audit inputs differ",
    )
    rows = []
    for name in labels:
        cell = report["cells"][name]
        with gzip.open(folder / (name + ".jsonl.gz"), "rb") as raw:
            require(
                hashlib.file_digest(raw, "sha256").hexdigest() == cell["records_sha256"],
                "raw record changed",
            )
        checked = gzip.decompress((folder / (name + ".verified.gz")).read_bytes())
        require(
            hashlib.sha256(checked).hexdigest() == cell["verified_sha256"],
            "verified record changed",
        )
        part = [json.loads(line) for line in checked.splitlines()]
        require(
            [r["replica"] for r in part] == list(range(CFG["per_shard"]))
            and all(r["split"] == split for r in part),
            "wrong stream",
        )
        rows.extend(part)
    require(
        len(rows) == report["trials"]
        and sum(r["pending"] for r in rows) == report["pending"]
        and sum(c["failures"] for c in report["cells"].values()) == report["failures"],
        "wrong totals",
    )
    return rows, report


def train(folder):
    rows, report = read(folder, "development")
    require(report["failures"] == 0, "failed development proof")
    bins = {g + "_" + h: dict(n=0, d=0) for g in D["groups"]() for h in D["GAPS"]}
    for r in rows:
        if r["pending"]:
            cell = bins[r["baseline"]["bin"]]
            cell["n"] += 1
            y = r["outcomes"]
            cell["d"] += y["measure"]["correct"] - y["calibrate"]["correct"]
    provenance = {s: c["records_sha256"] for s, c in report["cells"].items()}
    return D["validate_model"](
        dict(protocol=D["inputs"](), development=provenance, pending=report["pending"], bins=bins)
    )


def bound_model(folder, development):
    model = train(development)
    require(
        V["digest"](model) == V["digest"](json.loads((folder / "model.json").read_bytes())),
        "model is not the development fit",
    )
    return model
