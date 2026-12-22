"""Exhaustive selector comparison and descriptive outcomes on changed choices."""

from collections import Counter
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import runpy
import sys

U = runpy.run_path(str(Path(__file__).with_name("summarize.py")))
D, A, CFG = U["D"], U["A"], U["CFG"]


def cells():
    result = []
    # Lookup depends only on bin, initial size and triage action. Use a bin representative.
    for edge, n, action in product([0, *CFG["mean_cut_percent"]], CFG["main"], D["ACTIONS"]):
        req = dict(action=action, resolution_ticks=dict.fromkeys(D["ACTIONS"], edge * 10**10))
        f = D["predict"](dict(initial=dict(counts=dict(y=[n])), request=req))
        result.append(dict(main=n, triage=action, **f))
    return result


def difference(rows, branch):
    changes = Counter()
    for r in rows:
        a, b = [r["actions"][k] for k in ("gated", "triage")]
        gain = r[branch][a]["correct"] - r[branch][b]["correct"]
        changes[gain] += 1
    return dict(wins=changes[1], losses=changes[-1], ties=changes[0])


def describe(rows):
    pending = [r for r in rows if r["pending"]]
    parts = cells()
    changes = []
    for cell in parts:
        if cell["gated"] == cell["triage"]:
            continue
        part = [
            r
            for r in pending
            if r["main"] == cell["main"]
            and r["actions"]["triage"] == cell["triage"]
            and U["forecast"](r)["bin"] == cell["bin"]
        ]
        changes.append(
            dict(
                **cell,
                n=len(part),
                primary=difference(part, "outcomes"),
                repeat=difference(part, "repeat"),
            )
        )
    selected = [r for r in pending if r["actions"]["triage"] != r["actions"]["gated"]]
    A["require"](sum(c["n"] for c in changes) == len(selected), "unclassified switches")
    discordant = [r for r in pending if U["sign"](r)]
    high = [r for r in pending if U["forecast"](r)["risk"] == "high"]
    return dict(
        cells=len(parts),
        gate_changes=sum(c["gated"] != c["unrestricted"] for c in parts),
        overrides=changes,
        switched=len(selected),
        primary=difference(selected, "outcomes"),
        repeat=difference(selected, "repeat"),
        high_share=str(F(len(high), len(pending))) if pending else None,
        high_capture=str(F(sum(abs(U["sign"](s)) for s in high), len(discordant)))
        if discordant
        else None,
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    rows, audit = A["read"](folder)
    A["require"](not audit["failures"], "failed proof")
    result = describe(rows)
    A["save"](folder / "diagnostics.json", result)
    print(result)
