"""Pointwise paired Monte Carlo diagnostics. Run audit.py first."""

import csv
import json
from math import sqrt
from pathlib import Path
from statistics import mean, stdev
import sys
from collections import Counter


def paired(a, b):
    diff = [a[k] - b[k] for k in sorted(a.keys() & b.keys())]
    if len(diff) < 2:
        return [len(diff), None, None, None, None]
    mu = mean(diff)
    se = stdev(diff) / sqrt(len(diff))
    return [len(diff), mu, se, mu - 1.96 * se, mu + 1.96 * se]


def write(out, name, header, rows):
    with (out / name).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header.split())
        writer.writerows(rows)


def summarize(out):
    cfg = json.loads(Path(__file__).with_name("protocol.json").read_bytes())
    with (out / "trials.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    stats, contrasts = [], []
    for case, t, values in cfg["cases"]:
        for truth in values:
            widths = {}
            for name in cfg["policies"]:
                group = [
                    r for r in rows if (r["case"], r["truth"], r["policy"]) == (case, truth, name)
                ]
                ok = [r for r in group if r["verified"] == "1"]
                widths[name] = {int(r["replica"]): float(r["width"]) for r in ok}
                counts = Counter(r["decision"] for r in ok)
                choices = Counter(r["chosen"] for r in group)
                stats.append(
                    [
                        case,
                        truth,
                        t,
                        name,
                        len(ok),
                        len(group) - len(ok),
                        mean(widths[name].values()) if ok else None,
                        sum(int(r["covered"]) for r in ok),
                        sum(int(r["false_decision"]) for r in ok),
                        counts["inconclusive"],
                        counts["above"],
                        counts["at_or_below"],
                        mean(float(r["planning_s"]) for r in group) * 1000,
                        mean(float(r["inference_s"]) for r in group) * 1000,
                        choices["uniforme_com_descarte"],
                        choices["Neyman_local"],
                        choices["dual"],
                    ]
                )
            for a, b in cfg["contrasts"]:
                contrasts.append([case, truth, t, a, b, *paired(widths[a], widths[b])])
    write(
        out,
        "summary.csv",
        "case truth threshold policy verified failures mean_width covered false_decisions inconclusive above at_or_below mean_plan_ms mean_infer_ms selected_uniform selected_neyman selected_dual",
        stats,
    )
    write(
        out,
        "contrasts.csv",
        "case truth threshold first second pairs mean_diff mcse low95 high95",
        contrasts,
    )


if __name__ == "__main__":
    summarize(Path(sys.argv[1]))
