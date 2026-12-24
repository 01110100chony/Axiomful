"""Plot the four transferred errors, selected retrospectively, on a common scale."""

import argparse
from fractions import Fraction as F
import json
from .archive import OUT, compare, require
from .confirmed import cases


def diagram():
    excluded = set(json.loads((OUT / "confirmed.json").read_bytes())["excluded"])
    entries = list(cases(OUT / "sensitivity.csv"))
    local = {(r["path"], r["x_percent"]): r for r in entries if r["arm"] == "same"}
    errors = [
        r
        for r in entries
        if r["arm"] == "other"
        and r["radius_pp"] == 0
        and r["wrong"]
        and not excluded.intersection((r["path"], r["calibration"]))
    ]
    require(len(errors) == 4, "unexpected error count")

    def pos(p):
        return 232 + float((p - F(35, 100)) * 1750)

    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="980" height="504" viewBox="0 0 980 504" role="img">',
        "<title>All four wrong decisions after changing calibration</title>",
        "<desc>Intervals for the same readout counts using the local or a matched external calibration. Dots mark the known probability. All four transferred intervals exclude it on the wrong side of one half.</desc>",
        '<rect width="980" height="504" rx="12" fill="#f7f9fc"/>',
        '<g font-family="Arial, sans-serif" fill="#192e46" font-size="15">',
    ]

    def label(x, y, s, attrs=""):
        out.append(f'<text x="{x}" y="{y}" {attrs}>{s}</text>')

    label(
        26, 36, "When the same counts give a wrong direction", 'font-size="24" font-weight="bold"'
    )
    label(
        26,
        62,
        "All four errors among 61 transferred decisions on 80 constructed mixtures. Selected after analysis.",
    )
    label(26, 96, "Source / calibration", 'font-weight="bold"')
    label(812, 96, "Decision", 'font-weight="bold"')
    for p in range(35, 66, 5):
        x = pos(F(p, 100))
        color = "#263c56" if p == 50 else "#dae0eb"
        label(x, 96, f"{p}%", 'text-anchor="middle"')
        out.append(f'<path d="M{x} 108 V422" stroke="{color}" stroke-width="1.4"/>')
    for i, b in enumerate(errors):
        a = local[b["path"], b["x_percent"]]
        y = 136 + 79 * i
        device = b["path"].split("/")[0][4:].title()
        pair = b["path"].split("_")[-1] + " / " + b["calibration"].split("_")[-1]
        label(26, y, device + "   " + pair, 'font-weight="bold"')
        label(26, y + 25, f"Input {b['x_percent']}%")
        for r, dy, color in [(a, 0, "#04776f"), (b, 25, "#bd3f27")]:
            lft, rgt = pos(F(r["low"])), pos(F(r["high"]))
            require(232 <= lft <= rgt <= 757, "figure limits")
            out.append(
                f'<path d="M{lft:.3f} {y + dy - 5} v10 m0 -5 H{rgt:.3f} m0 -5 v10" stroke="{color}" stroke-width="4" fill="none"/>'
            )
            label(812, y + dy + 5, r["verdict"].replace("_", " "), f'fill="{color}"')
            out.append(
                f'<circle cx="{pos(F(b["x_percent"], 100))}" cy="{y + dy}" r="5" fill="#142335" stroke="white" stroke-width="1"/>'
            )
    label(26, 452, "Upper interval     Same snapshot", 'fill="#04776f" font-weight="bold"')
    label(337, 452, "Lower interval     Other snapshot", 'fill="#bd3f27" font-weight="bold"')
    label(661, 452, "Dot     Known mixing probability", 'font-weight="bold"')
    label(
        26,
        482,
        "IBM repetition-code records, d = 9, 9 rounds. Job numbers are local to each device and configuration.",
    )
    return ("\n".join([*out, "</g></svg>"]) + "\n").encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    compare({"transfer.svg": diagram()}, parser.parse_args().write)
