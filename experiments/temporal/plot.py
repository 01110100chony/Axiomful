"""Render primary contrasts and simultaneous Monte Carlo limits without plotting dependencies."""

import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

INK, SOFT, LINE = "#152d43", "#456077", "#d0dbe4"
RED, TEAL, BLUE = "#aa3919", "#006f68", "#486884"


def render(folder):
    with (folder / "risks.csv").open(newline="") as f:
        rows = {(r["profile"], r["x"], r["arm"]): r for r in csv.DictReader(f)}
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="585" '
        'viewBox="0 0 1120 585" role="img" aria-labelledby="title desc">',
        '<title id="title">Randomizing control positions under changing response</title>',
        '<desc id="desc">With an aligned oscillation, product errors drop from 99.989% to 0.633%. '
        "With a four-step drift, product decisions are correct in 99.591% of runs.</desc>",
        '<rect width="1120" height="585" fill="white"/>',
        '<g font-family="Segoe UI,Arial,sans-serif">',
    ]
    add = lines.append

    def label(x, y, text, size=15, color=SOFT, bold=False, anchor="start"):
        add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(text)}</text>'
        )

    def line(x, y, u, v, color=LINE, dash="none"):
        add(f'<path d="M{x} {y} L{u} {v}" stroke="{color}" stroke-dasharray="{dash}" fill="none"/>')

    label(34, 44, "When the detector changes during acquisition", 28, INK, True)
    label(
        34,
        77,
        "5,120 observations per run    /    512 cycles of ten slots    /    65,536 simulated runs per condition",
        17,
    )
    line(34, 100, 1085, 100)
    line(560, 118, 560, 505)
    for x, profile, target, metric, title, subtitle, arms in [
        (
            36,
            "phase_up",
            "50",
            "wrong",
            "Wrong decisions at the threshold",
            "Repeated ten-slot disturbance, 50% at source",
            [
                ("locked_pool", "Fixed positions, pooled", RED),
                ("locked_product", "Fixed positions, product", RED),
                ("random_product", "Random positions, product", TEAL),
            ],
        ),
        (
            596,
            "ramp",
            "55",
            "correct",
            "Correct decisions above the threshold",
            "Four-step upward drift, 55% at source",
            [
                ("random_epochs", "Four separate periods", BLUE),
                ("random_pool", "Pooled counts", BLUE),
                ("random_product", "Product across cycles", TEAL),
            ],
        ),
    ]:
        label(x, 142, title, 21, INK, True)
        label(x, 172, subtitle, 16)
        for i, (arm, name, color) in enumerate(arms):
            y = 216 + 87 * i
            row = rows[profile, target, arm]
            val = 100 * int(row[metric]) / 65536
            a, b = [int(row[metric + suffix]) / 1e8 for suffix in ["_low", "_high"]]
            label(x, y, name, 16, INK, True)
            label(x + 483, y, f"{val:.3f}%", 18, color, True, "end")
            add(f'<rect x="{x}" y="{y + 12}" width="483" height="14" rx="2" fill="#e9eff3"/>')
            add(f'<rect x="{x}" y="{y + 12}" width="{4.83 * val:.3f}" height="14" fill="{color}"/>')
            label(x + 483, y + 48, f"99% interval   {a:.3f}% to {b:.3f}%", 14, SOFT, False, "end")
            if metric == "wrong":
                line(x + 24.15, y + 7, x + 24.15, y + 32, INK, "3 2")
        for i in [0, 25, 50, 75, 100]:
            label(x + 4.83 * i, 484, f"{i}%", 14, SOFT, False, "middle")
    line(34, 509, 1085, 509)
    label(
        34,
        538,
        "The dashed marks indicate the 5% error budget. Each panel uses all runs, including inconclusive ones.",
        15,
    )
    label(
        34,
        563,
        "Intervals account for Monte Carlo uncertainty across all 700 reported outcome proportions. Both panels use synthetic data.",
        14,
    )
    return "\n".join([*lines, "</g>", "</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    target = args.folder / "comparison.svg"
    svg = render(args.folder)
    if args.record:
        with target.open("x", encoding="utf8", newline="\n") as f:
            f.write(svg)
    elif target.read_text(encoding="utf8") != svg:
        raise ValueError("stale figure")


if __name__ == "__main__":
    main()
