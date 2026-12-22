"""Descriptive, post-hoc breakdown of the pending population by donor status."""

from pathlib import Path
import runpy
from statistics import fmean
import sys

S = runpy.run_path(str(Path(__file__).with_name("summarize.py")))


def analyze(folder):
    units, audit = S["read"](folder)
    if audit["failures"]:
        raise ValueError("diagnostics require complete pairs")
    pending = [u for u in units if u["own"]["pending"]]
    rows = []
    populations = [("mixture", pending)]
    populations.extend(
        (cfg[0], [u for u in pending if u["own"]["world"] // 2 == i])
        for i, cfg in enumerate(S["CFG"]["responses"])
    )
    for name, group in populations:
        for status in ("all", "pending", "decisive"):
            subset = [
                u
                for u in group
                if status == "all" or (status == "pending") == bool(u["own"]["matched"])
            ]
            if not subset:
                continue
            effects = []
            for u in subset:
                y = {arm: r["correct"] for arm, r in u.items()}
                effects.append(dict(total=y["own"] - y["donor"], **S["components"](y)))
            for key in effects[0]:
                values = [float(e[key]) for e in effects]
                rows.append(
                    dict(
                        population=name,
                        donor=status,
                        effect=key,
                        n=len(values),
                        sum=sum(values),
                        gain=fmean(values),
                        mcse=S["se"](values),
                    )
                )
    S["write"](folder / "diagnostics.csv", rows)


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))
