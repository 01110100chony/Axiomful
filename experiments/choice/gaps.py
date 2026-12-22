"""Post hoc diagnostic of forecast differences versus paired realized differences."""

from pathlib import Path
import json
import runpy
import sys

U = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
S = U["V"]["PROB_SCALE"]


def group(rows):
    # Half-open bins on the exact tick scale, with closed outer endpoints.
    edges = [-S, -S // 5, -S // 20, 0, S // 20, S // 5, S + 1]
    table = []
    for lo, hi in zip(edges, edges[1:]):
        scores = []
        results = []
        for r in rows:
            ticks = r["scores"]["measure"] - r["scores"]["calibrate"]
            if lo <= ticks < hi:
                scores.append(ticks)
                results.append(U["reward"](r, "measure") - U["reward"](r, "calibrate"))
        n = len(scores)
        table.append(
            dict(
                from_tick=lo,
                before_tick=hi,
                n=n,
                predicted_difference=sum(scores) / (n * S) if n else None,
                realized_difference=sum(results) / n if n else None,
                measure_only=results.count(1),
                calibrate_only=results.count(-1),
            )
        )
    U["require"](sum(x["n"] for x in table) == len(rows), "missing cases")
    return table


def main(folder):
    audit = json.loads((folder / "audit.json").read_bytes())
    U["require"](not audit["failures"], "incomplete observations")
    rows = U["records"](folder, audit)
    output = {"analysis": "post hoc, descriptive only", "scale": S}
    for suite in U["SUITES"]:
        output[suite] = group([r for r in rows if r["pending"] and r["suite"] == suite])
    (folder / "gaps.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
