"""Run both prespecified analyses. Only the scoring step reads held-out labels."""

from fractions import Fraction as F
import json

from axiom.analysis import analyze
from .prepare import ROOT


DATA = ROOT / "examples/optical"


def tv(left, right):
    return (
        sum(abs(F(a, sum(left)) - F(b, sum(right))) for a, b in zip(left, right, strict=True)) / 2
    )


def pool(table):
    return [
        [table[0][0], sum(table[0][1:])],
        [sum(row[0] for row in table[1:]), sum(sum(row[1:]) for row in table[1:])],
    ]


def score(counts, report, held):
    if [sum(row) for row in held] != counts["y"]:
        raise ValueError("labels do not match observed totals")
    n = sum(counts["y"])
    true = F(sum(row[0] for row in held), n)
    raw = F(counts["y"][0], n)
    left, right = F(report["lower"]), F(report["upper"])
    distances = [tv(a, b) for a, b in zip(zip(*counts["cal"]), zip(*held), strict=True)]
    return dict(
        source=n,
        observed_zero=str(raw),
        labelled_zero=str(true),
        observed_above=raw > F(1, 4),
        labelled_above=true > F(1, 4),
        interval=report["outward"],
        contains_labelled_fraction=left <= true <= right,
        decision=report["decision"],
        response_tv=list(map(str, distances)),
    )


def run():
    outcomes = {}
    for name in ("full", "pooled"):
        folder = DATA / name
        # Both arms were frozen as uniform before the binary method was introduced.
        outputs = analyze(
            folder / "plan.json", folder / "events.csv", "0", "0.25", region="uniform"
        )
        outcomes[name] = outputs["counts.json"], outputs["report.json"]
    held = json.loads((DATA / "holdout.json").read_bytes())
    if pool(outcomes["full"][0]["cal"]) != outcomes["pooled"][0]["cal"]:
        raise ValueError("inconsistent calibration pooling")
    return dict(full=score(*outcomes["full"], held), pooled=score(*outcomes["pooled"], pool(held)))


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
