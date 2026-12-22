"""Expand recorded count probes into masked slot-level fixtures."""

import argparse
import csv
import io
import json
from fractions import Fraction
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from axiom.blind import write_plan
from axiom.recognition import certify
from .design import P, require

ROOT = Path(__file__).resolve().parents[2]


def fixtures():
    private, view = io.StringIO(), io.StringIO()
    rng = Random(P["seed"] + 1)
    write_plan(private, view, rng)
    yield "plan.csv", private.getvalue().encode()
    probes = json.loads((ROOT / "results/recognition/replay.json").read_bytes())
    labels = list(csv.reader(io.StringIO(private.getvalue())))[1:]
    with TemporaryDirectory() as folder:
        plan = Path(folder) / "key"
        plan.write_bytes(private.getvalue().encode())
        observed = Path(folder) / "obs"
        for name, which, bound in [
            ("recovery", "up/60", "0.25"),
            ("partial", "partial/50", "0.75"),
            ("recognized", "recognized/50", "1"),
            ("down", "down_partial/40", "0.75"),
            ("asymmetric", "asymmetric/60", "0.75"),
        ]:
            record = probes[which]
            rows = list(csv.reader(io.StringIO(view.getvalue())))
            for j, (q, a, b, c, d) in enumerate(record["paths"][0]):
                controls = dict(zip("ABCD", [a, b, c, d], strict=True))
                outcomes = [0] * q + [1] * (6 - q)
                rng.shuffle(outcomes)
                for k in range(10 * j, 10 * j + 10):
                    role = labels[k][2]
                    rows[k + 1][3] = str(outcomes.pop() if role == "Q" else 1 - controls[role])
            output = io.StringIO()
            csv.writer(output, lineterminator="\n").writerows(rows)
            observed.write_bytes(output.getvalue().encode())
            proof, result = certify(plan, observed, recognition_max=bound)
            require(proof["counts"] == record["counts"][0], "count replay")
            answer = record["caps"][str(int(Fraction(bound) * 100))]["decision"][0]
            require(
                result["decision"] == {1: "above", 0: "inconclusive", -1: "at_or_below"}[answer],
                "decision replay",
            )
            print(name, bound, result["decision"], result["interval"], result["control_alert"])
            yield name + ".csv", observed.read_bytes()
            yield name + ".json", (json.dumps(proof, indent=2) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    for name, data in fixtures():
        path = args.folder / name
        if args.record:
            with path.open("xb") as f:
                f.write(data)
        else:
            require(path.read_bytes() == data, "fixture changed")
