"""Render paired gains on one symmetric scale with the standard library."""

from fractions import Fraction as F
import json
from math import ceil
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def draw(root):
    data = json.loads((root / "summary.json").read_bytes())
    cells = list(data["strata"].values())
    size = max(
        abs(100 * float(F(c["effect"][k]))) for c in cells if c["effect"] for k in ("low", "high")
    )
    limit = max(20, 20 * ceil(size / 20))
    ink = "#122d41"
    mid = "#435e71"
    colors = {"measure": "#006c5e", "calibrate": "#a04818", "unresolved": "#526477"}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1190 872" width="1190" height="872" role="img" aria-labelledby="title desc">',
        '<title id="title">Measurement minus recalibration at fixed additional cost</title>',
        '<desc id="desc">Simultaneous confidence intervals for twelve baseline strata. The numerical results are also provided in the study report.</desc>',
        '<rect width="1190" height="872" fill="white"/><g font-family="Arial, sans-serif">',
    ]

    def text(x, y, s, sz=15, color=ink, bold=False, anchor="start"):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{sz}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    def line(x, y, x2, y2, color="#d4dfe6", w=1):
        parts.append(f'<path d="M{x} {y} L{x2} {y2}" stroke="{color}" stroke-width="{w}"/>')

    def X(v):
        return round(620 + 205 * v / limit, 2)

    text(38, 45, "When does each action resolve more cases?", 31, ink, True)
    text(
        38,
        77,
        "Correct decisions among pending subjects. The gain is measurement minus recalibration, in percentage points.",
        17,
        mid,
    )
    text(1150, 42, "AXIOM   /   0.9", 15, mid, True, "end")
    text(
        38,
        118,
        f"{data['pending']['n']:,} pending  /  {data['all']['n']:,} validation subjects",
        15,
        mid,
        True,
    )
    text(435, 118, "Favors recalibration", 15, colors["calibrate"], True)
    text(814, 118, "Favors measurement", 15, colors["measure"], True, "end")
    line(38, 137, 1152, 137)
    for x, s in [
        (38, "N / K"),
        (128, "Budget"),
        (225, "Contrast"),
        (339, "Cases"),
        (860, "Gain  [95% interval]"),
        (1055, "Advantage"),
    ]:
        text(x, 165, s, 14, mid, True)
    parts.append('<rect x="27" y="369" width="1135" height="184" fill="#f3f7f8"/>')
    for v in (-limit, -limit / 2, 0, limit / 2, limit):
        text(X(v), 165, f"{v:g}", 14, mid, True, "middle")
        line(X(v), 185, X(v), 737, ink if v == 0 else "#d2dfe5", 1.4 if v == 0 else 1)
    for j, c in enumerate(cells):
        y = 208 + j * 46
        if j % 4 == 0:
            line(38, y - 23, 1152, y - 23, "#aec2cf")
            text(38, y + 5, str(F(c["main"], c["calibration"])), 17, ink, True)
        if j % 2 == 0:
            text(128, y + 5, f"{c['budget']:,}", 16)
        text(225, y + 5, c["contrast"].title(), 16)
        text(377, y + 5, c["n"], 16, ink, False, "end")
        e = c["effect"]
        color = colors[c["advantage"]]
        if e:
            v = 100 * e["estimate"]
            lo, hi = (100 * float(F(e[k])) for k in ("low", "high"))
            line(X(lo), y, X(hi), y, color, 3)
            for t in (lo, hi):
                line(X(t), y - 6, X(t), y + 6, color, 2)
            parts.append(
                f'<circle cx="{X(v)}" cy="{y}" r="5.6" fill="{color}" stroke="white" stroke-width="1.3"/>'
            )
            text(860, y + 5, f"{v:+.1f}  [{lo:+.1f}, {hi:+.1f}]", 15, color, True)
        name = {"unresolved": "Unclear", "calibrate": "Recalibrate", "measure": "Measure"}[
            c["advantage"]
        ]
        text(1055, y + 5, name, 16, color, True)
    line(38, 737, 1152, 737, "#aec2cf")
    text(
        38,
        773,
        "N counts main observations. K counts calibration observations across four states. N + K = 20,480 throughout.",
        16,
        mid,
    )
    text(
        38,
        804,
        "High contrast starts at 0.50. Intervals have at least 95% simultaneous coverage over 12 strata and 6 policy comparisons.",
        15,
        mid,
    )
    text(
        38,
        835,
        "The estimates describe synthetic groups at equal block cost. A group average cannot predict each individual outcome.",
        15,
        mid,
    )
    (root / "effects.svg").write_text("\n".join(parts + ["</g></svg>"]) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
