"""Display the six prespecified paired effects on a common scale."""

from fractions import Fraction as F
from html import escape
import json
from pathlib import Path
import sys


def draw(folder):
    summary = json.loads((folder / "summary.json").read_bytes())
    effects = summary["effects"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="600" viewBox="0 0 1120 600" role="img" aria-labelledby="title desc">',
        '<title id="title">Confidence regions compared with uniform allocation</title>',
        '<desc id="desc">Cross allocation improved correct decisions and avoided blocks. Fixed focus lost decisions when measured rows were exchanged.</desc>',
        '<rect width="1120" height="600" fill="#f8fafb"/>',
    ]
    ink = "#132f45"
    muted = "#45627b"

    def text(x, y, s, size=16, color=ink, weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="Segoe UI, Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def line(x1, y1, x2, y2, color, width=1):
        svg.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>'
        )

    def x(v):
        return 534 + 17 * v

    text(40, 46, "How did the confidence region change the decision?", 29, ink, 700)
    text(
        40,
        80,
        "Paired differences from uniform allocation in percentage points   /   Simultaneous 95% intervals",
        18,
        muted,
    )
    for tick in range(-15, 16, 5):
        line(
            x(tick), 133, x(tick), 505, "#7890a2" if tick == 0 else "#d7e1e8", 2 if tick == 0 else 1
        )
        text(x(tick), 122, str(tick), 15, muted, 400, "middle")
    text(857, 122, "Estimate  [lower, upper]", 15, muted, 600)
    for i, (key, title) in enumerate(
        (
            ("correct", "Correct decisions"),
            ("saving", "Blocks avoided"),
            ("swapped_correct", "Correct after row swap"),
        )
    ):
        top = 156 + 128 * i
        n = effects["cross"][key]["n"]
        text(40, top, title, 18, ink, 700)
        for j, (arm, label, color) in enumerate(
            [("focus", "Fixed row", "#a3411d"), ("cross", "Cross", "#00736d")]
        ):
            y = top + 34 + j * 36
            text(40, y + 5, label, 16, color, 600)
            e = effects[arm][key]
            v, a, b = 100 * e["estimate"], 100 * float(F(e["low"])), 100 * float(F(e["high"]))
            line(x(a), y, x(b), y, color, 4)
            for val in (a, b):
                line(x(val), y - 7, x(val), y + 7, color, 2)
            svg.append(
                f'<circle cx="{x(v)}" cy="{y}" r="6.5" fill="{color}" stroke="white" stroke-width="1.5"/>'
            )
            text(857, y + 6, f"{v:+.2f}   [{a:+.2f}, {b:+.2f}]", 17, color, 600)
        if i < 2:
            line(40, top + 97, 1076, top + 97, "#dde6eb")
    line(40, 522, 1076, 522, "#c3d5df")
    text(
        40,
        552,
        f"{summary['n']:,} simulated subjects in the first two comparisons. Measured rows 0 and 3 were exchanged in {n:,} subjects.",
        16,
        muted,
    )
    text(
        40,
        578,
        "Positive values favor the alternative. Cross requires independent measurement and calibration streams.",
        16,
        muted,
    )
    svg.append("</svg>")
    (folder / "effects.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
