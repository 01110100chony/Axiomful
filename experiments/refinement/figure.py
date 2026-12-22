"""Render simultaneous bounds as a standalone vector figure."""

from fractions import Fraction as F
from html import escape
import json
from pathlib import Path
import sys


def draw(folder):
    result = json.loads((folder / "summary.json").read_bytes())
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="530" viewBox="0 0 1060 530" role="img" aria-labelledby="title desc">',
        '<title id="title">When does recalculation avoid a new block?</title>',
        '<desc id="desc">Paired Monte Carlo intervals for saved blocks and changes in correct decisions. Native and deliberately rounded exports are separate.</desc>',
        '<rect width="1060" height="530" fill="#f8fafb"/>',
    ]
    ink = "#152d44"
    muted = "#496177"

    def text(x, y, s, size=16, color=ink, weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def line(x1, y1, x2, y2, color, width=1):
        svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>'
        )

    text(40, 43, "When does recalculation avoid a new block?", 28, ink, 700)
    n = result["native"]["n"]
    text(
        40,
        74,
        f"{n:,} paired simulated subjects  /  Same initial proof within each comparison  /  Simultaneous 95% intervals",
        17,
        muted,
    )
    for i, (key, title, left, right, ticks) in enumerate(
        [
            ("saving", "Subjects who avoided a block (%)", 0, 10, range(0, 11, 2)),
            (
                "correct_gain",
                "Change in correct decisions (percentage points)",
                -0.2,
                0.2,
                [-0.2, -0.1, 0, 0.1, 0.2],
            ),
        ]
    ):
        top = 120 + i * 188

        def x(v):
            return 260 + 500 * (v - left) / (right - left)

        text(40, top, title, 20, ink, 700)
        for tick in ticks:
            line(x(tick), top + 18, x(tick), top + 119, muted if not tick else "#d3dfe8")
            text(x(tick), top + 142, str(tick), 14, muted, 400, "middle")
        for j, (cond, label, color) in enumerate(
            [("native", "Native export", "#006d77"), ("stress", "Rounded to 1/256", "#a94814")]
        ):
            y = top + 45 + 50 * j
            e = result[cond]["effects"][key]
            a, b, v = 100 * float(F(e["low"])), 100 * float(F(e["high"])), 100 * e["estimate"]
            text(40, y + 6, label, 17, color, 600)
            line(x(a), y, x(b), y, color, 4)
            for v0 in (a, b):
                line(x(v0), y - 8, x(v0), y + 8, color, 2)
            svg.append(
                f'<circle cx="{x(v)}" cy="{y}" r="6" fill="{color}" stroke="white" stroke-width="1.2"/>'
            )
            text(795, y + 6, f"{v:.3f}   [{a:.3f}, {b:.3f}]", 16, color, 600)
    line(40, 471, 1020, 471, "#c4d4e0")
    text(
        40,
        503,
        "Rounding is a constructed stress test. All policies solve in double precision. Both comparisons use the same subjects.",
        16,
        muted,
    )
    svg.append("</svg>")
    (folder / "effects.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
