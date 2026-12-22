"""Render correct and wrong rates as a function of the external recognition limit."""

import argparse
import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

INK, SOFT, TEAL, RED, LINE = "#102a40", "#435c70", "#00736a", "#ad391d", "#d7e2e9"


def render(folder):
    summary = json.loads((folder / "summary.json").read_bytes())
    n = summary["replicates"]
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = {
            (r["profile"], int(r["x"]), int(r["cap"])): r for r in csv.DictReader(f) if r["cap"]
        }
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1170" height="660" viewBox="0 0 1170 660" role="img" aria-labelledby="heading desc">',
        '<title id="heading">How the external recognition limit changes a decision</title>',
        '<desc id="desc">A larger limit widens the compatible set. At 60 percent with no recognition fewer decisions remain. Underestimating 75 percent recognition causes errors at the 50 percent boundary.</desc>',
        '<rect width="1170" height="660" fill="white"/><g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def label(x, y, s, size=15, c=SOFT, b=False, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{700 if b else 400}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def line(x, y, u, v, c=LINE, w=1):
        out.append(f'<path d="M{x} {y} L{u} {v}" fill="none" stroke="{c}" stroke-width="{w}"/>')

    label(39, 40, "AXIOM  0.27    /    BOUNDED RECOGNITION", 14, TEAL, True)
    label(39, 83, "What changes when the detector can recognize hidden controls?", 30, INK, True)
    label(
        39,
        116,
        f"{n:,} paired synthetic runs per condition    /    5,120 observations per run    /    10% selective replacement toward state 0",
        17,
    )
    line(39, 140, 1130, 140)
    line(585, 158, 585, 509)
    for origin, profile, x, metric, title, note, truth in [
        (
            39,
            "up",
            60,
            "correct",
            "Correct decisions at 60%",
            "True recognition is 0%. Every limit here is valid.",
            0,
        ),
        (
            615,
            "partial",
            50,
            "wrong",
            "Wrong decisions at 50%",
            "True recognition is 75%. The first three limits are too low.",
            75,
        ),
    ]:
        label(origin, 181, title, 22, INK, True)
        label(origin, 209, note, 16)
        label(origin, 248, "Limit", 14, SOFT, True)
        label(origin + 82, 248, "0%", 14)
        label(origin + 248, 248, "50%", 14, SOFT, False, "middle")
        label(origin + 414, 248, "100%", 14, SOFT, False, "end")
        for tick in (0, 50, 100):
            u = origin + 82 + tick * 3.32
            line(u, 260, u, 497)
        for index, cap in enumerate((0, 25, 50, 75, 90, 100)):
            y = 280 + 40 * index
            row = rows[profile, x, cap]
            c = RED if cap < truth else TEAL
            start = origin + 82
            p = int(row[metric]) / n
            label(origin, y + 5, str(cap) + "%", 16, INK, True)
            out.append(
                f'<rect x="{start}" y="{y - 9}" width="332" height="18" fill="#ecf2f5" rx="2"/>'
            )
            out.append(
                f'<rect x="{start}" y="{y - 9}" width="{332 * p}" height="18" fill="{c}" rx="2"/>'
            )
            a, b = [
                start + 332 * int(row[metric + "_" + t]) / summary["grid"] for t in ("low", "high")
            ]
            line(a, y, b, y, INK, 2)
            for h in [a, b]:
                line(h, y - 5, h, y + 5, INK, 2)
            label(origin + 504, y + 5, f"{100 * p:.2f}%", 16, c, True, "end")
    out.append('<rect x="39" y="523" width="1091" height="67" fill="#edf4f7" rx="6"/>')
    label(
        55,
        550,
        "Green indicates a valid limit. Red indicates an underestimated limit.",
        17,
        INK,
        True,
    )
    label(
        55,
        575,
        "In both panels, the remaining runs were inconclusive. The external limit must have independent support.",
        16,
        INK,
    )
    label(
        39,
        626,
        "Black marks show simultaneous 99% Monte Carlo bounds. Percentages use all runs, including abstentions.",
        15,
    )
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    path = args.folder / "comparison.svg"
    data = render(args.folder)
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    elif path.read_bytes() != data.encode():
        raise ValueError("different SVG")
