"""Use only the standard library to verify the confirmation and test the frozen hypothesis."""

from fractions import Fraction
import hashlib
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
audit = runpy.run_path(str(HERE / "audit.py"))
analysis = runpy.run_path(str(HERE / "summarize.py"))


def analyze(folder):
    cfg = json.loads((HERE / "confirmation.json").read_bytes())
    inputs = {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("confirmation.json", "CONFIRMATION.md")
    }
    if inputs != json.loads((folder / "environment.json").read_bytes())["inputs"]:
        raise ValueError("confirmation protocol mismatch")
    if any(cfg[k] != analysis["CFG"][k] for k in ("target", "alpha", "family_error", "min_gain")):
        raise ValueError("incompatible settings")
    cell = dict(cfg, name="confirmation")
    name, report = audit["audit_cell"]((folder, cell))
    groups = analysis["records"](folder, cell, report)
    n = cfg["replicates"]
    effects = {
        key: analysis["classify"](group, Fraction(cfg["threshold"]), Fraction(cfg["truth"]))
        for key, group in groups.items()
    }
    stats = [
        dict(
            arm=key,
            main=cfg["sizes"][key][0],
            calibration=cfg["sizes"][key][1],
            **analysis["summary"](g, n),
        )
        for key, g in effects.items()
    ]
    contrasts = [
        dict(
            A=arm,
            B="balanced",
            **analysis["paired"](effects[arm], effects["balanced"], len(cfg["comparators"]), n),
        )
        for arm in cfg["comparators"]
    ]
    analysis["write"](folder / "summary.csv", stats)
    analysis["write"](folder / "contrasts.csv", contrasts)
    confirmed = all(row["practical"] == "B" for row in contrasts)
    result = dict(
        inputs=inputs,
        cells={name: report},
        confirmed=confirmed,
        verified=report["verified"],
        failures=report["failures"],
    )
    (folder / "audit.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print("Confirmation criterion met:", confirmed)


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))
