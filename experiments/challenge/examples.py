"""Event-level test bench. Keep latent routes outside the proof and masked logs."""

import argparse
import csv
from fractions import Fraction as F
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from axiom.challenge import schedule, certify
from .design import P, require

CASES = {"up": 60, "quarter": 60, "asymmetric": 60, "down": 40, "aware": 50, "weak": 50}


def bench(folder, pid, x, n=320):
    rng = Random(P["fixture_seed"] + pid)
    profile = P["profiles"][pid]
    plan, mask, key, obs, tags = (
        folder / (k + ".csv") for k in ("plan", "mask", "key", "observed", "tags")
    )
    schedule(plan, mask, key, n, rng=rng)

    def event(percent):
        return rng.randrange(100) < percent

    with key.open() as private, tags.open("x", newline="") as dest:
        out = csv.writer(dest, lineterminator="\n")
        out.writerow(["trial", "tag", "readout"])
        for row in csv.DictReader(private):
            j = "CDP".index(row["role"])
            routed = j == 2 or event(profile["probe"][j])
            # Both coins are fresh after commitment. The logger sees no route.
            tag = rng.getrandbits(1)
            y = (tag ^ int(not event(profile["copy"][j]))) if routed else rng.getrandbits(1)
            out.writerow([row["trial"], tag, y])

    with plan.open() as priv, mask.open() as view, obs.open("x", newline="") as dest:
        out = csv.writer(dest, lineterminator="\n")
        out.writerow(["cycle", "slot", "role", "readout"])
        for row, public in zip(csv.DictReader(priv), csv.DictReader(view), strict=True):
            role = row["role"]
            if role == "Q":
                state = int(not event(x))
                routed = False
            else:
                state = "ABCD".index(role) % 2
                routed = role in "AB" or event(profile["operating"][state])
            channel = "visible" if routed else "source"
            out.writerow(
                [row["cycle"], row["slot"], public["role"], int(not event(profile[channel][state]))]
            )
    proof, report = certify(plan, obs, key, tags, per_role=n, assume_transfer=True)
    (folder / "proof.json").write_text(
        json.dumps(proof, indent=2) + "\n", encoding="utf8", newline="\n"
    )
    return report


def fixtures(folder, record=False):
    for name, x in CASES.items():
        pid = next(i for i, p in enumerate(P["profiles"]) if p["id"] == name)
        with TemporaryDirectory() as tmp:
            report = bench(Path(tmp), pid, x)
            dest = folder / name
            if record:
                dest.mkdir(parents=True, exist_ok=False)
            for f in Path(tmp).iterdir():
                if f.name == "mask.csv":
                    continue
                target = dest / f.name
                if record:
                    target.write_bytes(f.read_bytes())
                else:
                    require(f.read_bytes() == target.read_bytes(), "stale " + str(target))
            print(
                name,
                report["matches"],
                float(F(report["conditional_cap"])),
                report["decision"],
                [round(float(F(t)), 6) for t in report["interval"] or []],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    fixtures(args.folder, args.record)
