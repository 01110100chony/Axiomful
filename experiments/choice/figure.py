"""Draw all ten simultaneous paired comparisons from the audited summary."""

from fractions import Fraction as F
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def draw(folder):
    data = json.loads((folder / "summary.json").read_bytes())["suites"]
    ink = "#172c40"
    dim = "#455f73"
    grid = "#d6e0e6"
    colors = {"reference": "#006c67", "transfer": "#9e4820"}
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="742" viewBox="0 0 1080 742" role="img" aria-labelledby="title desc">',
        '<title id="title">Acquisition choice in two synthetic suites</title>',
        '<desc id="desc">The new adjustment fails to clear a one percentage point improvement. In transfer, neither selector beats always recalibrating.</desc>',
        '<rect width="1080" height="742" fill="#ffffff"/>',
        '<g font-family="Arial, sans-serif">',
    ]

    def text(x, y, s, size=15, fill=ink, bold=False, anchor="start"):
        items.append(
            f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def line(x, y, x2, y2, color=grid, width=1):
        items.append(f'<path d="M{x} {y} L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>')

    def panel(y, title, edges, ticks, pairs):
        left, right = edges

        def x(v):
            return round(337 + 492 * (v - left) / (right - left), 2)

        text(38, y, title, 18, ink, True)
        text(1040, y, "Gain  [simultaneous interval]", 14, dim, False, "end")
        base = y + 46
        end = base + len(pairs) * 78 - 30
        for t in ticks:
            color = ink if t == 0 else grid
            line(x(t), base - 17, x(t), end, color, 1.4 if t == 0 else 1)
            text(x(t), end + 21, f"{t:g}", 13, dim, False, "middle")
        if len(pairs) == 1:
            line(x(1), base - 17, x(1), end, "#a3690b", 2)
            text(x(1), base - 23, "+1 target", 13, "#83530a", True, "middle")
        for j, (pair, label) in enumerate(pairs):
            for i, suite in enumerate(("reference", "transfer")):
                r = data[suite]["effects"][pair]
                mid = base + 78 * j + 27 * i
                color = colors[suite]
                if i == 0:
                    text(38, mid + 5, label, 15, ink, True)
                text(226, mid + 5, suite.title(), 14, color, True)
                lo, hi = 100 * float(F(r["low"])), 100 * float(F(r["high"]))
                v = r["estimate"] * 100
                if not left <= lo <= v <= hi <= right:
                    raise ValueError("interval outside plot")
                line(x(lo), mid, x(hi), mid, color, 3)
                for t in [lo, hi]:
                    line(x(t), mid - 6, x(t), mid + 6, color, 2)
                items.append(
                    f'<circle cx="{x(v)}" cy="{mid}" r="5.7" fill="{color}" stroke="white" stroke-width="1.2"/>'
                )
                text(1040, mid + 5, f"{v:+.2f}   [{lo:.2f}, {hi:.2f}]", 15, color, True, "end")
            if j < len(pairs) - 1:
                line(38, mid + 25, 1040, mid + 25)

    text(38, 47, "Does adjusting the forecast improve the choice?", 29, ink, True)
    text(
        38,
        78,
        "Gain in correct decisions among pending cases, in percentage points. Positive values favor the first rule.",
        17,
        dim,
    )
    text(
        38,
        107,
        "REFERENCE    n = " + format(data["reference"]["pending"]["n"], ","),
        14,
        colors["reference"],
        True,
    )
    text(
        269,
        107,
        "TRANSFER    n = " + format(data["transfer"]["pending"]["n"], ","),
        14,
        colors["transfer"],
        True,
    )
    text(1040, 107, "AXIOM   /   0.8     •     Paired simulations", 14, dim, False, "end")
    line(38, 124, 1040, 124)
    panel(
        156,
        "01   Candidate versus incumbent",
        (-1.5, 1.5),
        [-1.5, -1, -0.5, 0, 0.5, 1, 1.5],
        [("adjusted_vs_triage", "Adjusted vs triage")],
    )
    line(38, 292, 1040, 292)
    panel(
        328,
        "02   Both selectors versus fixed actions",
        (-3, 33),
        [0, 5, 10, 15, 20, 25, 30],
        [
            (a + "_vs_" + b, a.title() + " vs " + b)
            for b in ("measure", "calibrate")
            for a in ("triage", "adjusted")
        ],
    )
    line(38, 693, 1040, 693)
    text(
        38,
        721,
        "Axes differ by panel. Family coverage is at least 95% across ten contrasts. Endpoints shown to nearest 0.01 pp.",
        15,
        dim,
    )
    (folder / "effects.svg").write_text("\n".join(items + ["</g></svg>"]) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
