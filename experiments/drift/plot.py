"""Deterministic SVG, using only the saved primary rows. Percentages are for display."""

import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

INK, MUTED, GRID = "#142940", "#465f74", "#d3dfe7"
BASE, GUARD = "#b44321", "#006b78"


def render(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        data = {
            int(r["drift_percent"]): r
            for r in csv.DictReader(f)
            if r["design"] == "large"
            and r["x_percent"] == "50"
            and r["destination"] in ("none", "0")
        }
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="540" '
        'viewBox="0 0 1060 540" role="img" aria-labelledby="title desc">',
        '<title id="title">False decisions under state replacement</title>',
        '<desc id="desc">In the large design the first observed risk above 5% occurs at '
        "3% replacement for the original rule and 9% for the guard. "
        "The assumed replacement budget ends at 5%.</desc>",
        '<rect width="1060" height="540" fill="white"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
    ]
    add = lines.append

    def label(x, y, text, size=15, color=MUTED, bold=False, align="start"):
        add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{align}">{escape(text)}</text>'
        )

    def line(x1, y1, x2, y2, color=GRID, dash="none"):
        add(
            f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" stroke-width="1.4" '
            f'stroke-dasharray="{dash}" fill="none"/>'
        )

    def dot(x, y, c):
        if c == BASE:
            add(f'<circle cx="{x}" cy="{y:.2f}" r="5.5" fill="{c}"/>')
        else:
            add(f'<path d="M{x} {y - 6:.2f} l6 6 -6 6 -6 -6 Z" fill="{c}" stroke="white"/>')

    label(38, 44, "When calibration and measurement disagree", 28, INK, True)
    label(
        38,
        76,
        "Large design   /   Target probability 50%   /   Replacement toward state 0   /   Strict threshold 50%",
        17,
    )
    line(38, 99, 1022, 99)
    label(38, 135, "Probability of a false decision", 19, INK, True)
    label(637, 135, "First tested points above 5%", 19, INK, True)
    add('<rect x="95" y="167" width="240" height="266" fill="#e2f3ef"/>')
    for p in range(0, 101, 20):
        y = 433 - 2.66 * p
        line(95, y, 575, y)
        label(81, y + 5, f"{p}%", align="end")
    for d in range(11):
        label(95 + 48 * d, 458, str(d), align="middle")
    label(335, 486, "Replacement probability (%)", 16, INK, align="middle")
    line(95, 419.7, 575, 419.7, INK, "5 4")
    label(111, 193, "Assumed range", 14, GUARD, True)
    label(111, 214, "0 to 5% replacement", 14, GUARD)
    for col, c in [("error", BASE), ("guard_error", GUARD)]:
        points = [(95 + 48 * d, 433 - 266 * float(data[d][col])) for d in range(11)]
        path = " ".join(f"{x},{y:.2f}" for x, y in points)
        add(f'<polyline points="{path}" stroke="{c}" fill="none" stroke-width="2"/>')
        for x, y in points:
            dot(x, y, c)
    line(609, 122, 609, 490)
    for y, c, txt in [(178, BASE, "Original decision"), (326, GUARD, "Guard with a 5% budget")]:
        dot(645, y - 5, c)
        label(661, y, txt, 17, c, True)
    for d, y, col, c in [
        (2, 218, "error", BASE),
        (3, 264, "error", BASE),
        (8, 366, "guard_error", GUARD),
        (9, 412, "guard_error", GUARD),
    ]:
        v = float(data[d][col]) * 100
        label(638, y + 5, f"At {d}%", 16, INK)
        add(f'<rect x="699" y="{y - 10}" width="{v * 36:.2f}" height="20" fill="{c}" rx="2"/>')
        label(710 + v * 36, y + 5, f"{v:.2f}%", 16, c, True)
    for top in [197, 345]:
        line(879, top, 879, top + 87, INK, "4 3")
    label(879, 458, "5% risk limit", 15, INK, align="middle")
    label(
        38,
        523,
        "Only the first 11 levels are shown. Lines connect tested values. The full table extends to 30% replacement.",
        14,
    )
    return "\n".join([*lines, "</g>", "</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    path = args.folder / "risk.svg"
    data = render(args.folder)
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    elif path.read_text(encoding="utf8") != data:
        raise ValueError("stale risk figure")


if __name__ == "__main__":
    main()
