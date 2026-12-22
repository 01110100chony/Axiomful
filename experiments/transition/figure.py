"""Discrete concentration of the action advantage. Never interpolate between ratios."""

from fractions import Fraction as F
import json
from math import ceil
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def render(folder):
    s = json.loads((folder / "summary.json").read_bytes())
    panels = s["panels"]
    ink = "#142f43"
    mid = "#425b6e"
    colors = dict(measure="#006656", calibrate="#a34313", unresolved="#586678")
    chart = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1260" height="864" viewBox="0 0 1260 864" role="img" aria-labelledby="title desc">',
        '<title id="title">Measurement versus recalibration at nine initial ratios</title>',
        '<desc id="desc">Paired gains and simultaneous confidence intervals on a common scale, pooled and separately for flat and tilted response matrices. Positive values favor measurement. Numerical data in the report.</desc>',
        '<rect width="1260" height="864" fill="white"/><g font-family="Arial, sans-serif">',
    ]

    def text(x, y, label, size=15, color=ink, bold=False, anchor="start"):
        chart.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(label))}</text>'
        )

    def line(x, y, x2, y2, color="#dce4e9", width=1):
        chart.append(
            f'<path d="M{x} {y} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="{width}"/>'
        )

    def point(x, y, color, open_circle=False):
        fill = "white" if open_circle else color
        chart.append(
            f'<circle cx="{x}" cy="{y}" r="5.1" fill="{fill}" stroke="{color}" stroke-width="2"/>'
        )

    high = max(
        abs(float(F(g["effect"][k])) * 100)
        for panel in panels.values()
        for g in panel["groups"]
        if g["effect"]
        for k in ("low", "high")
    )
    span = max(20, 20 * ceil(high / 20))
    text(38, 48, "Where does the preferred action change?", 32, ink, True)
    text(1220, 43, "AXIOM  /  0.10", 15, mid, True, "end")
    text(
        38,
        82,
        "Correct decisions among pending cases. Gain is measurement minus recalibration, in percentage points.",
        18,
        mid,
    )
    for xpos, key, label in [
        (42, "measure", "Measure"),
        (193, "calibrate", "Recalibrate"),
        (361, "unresolved", "Unclear"),
    ]:
        point(xpos, 118, colors[key], key == "unresolved")
        text(xpos + 16, 123, label, 16, colors[key], True)
    text(
        1220,
        123,
        f"{s['pending']['n']:,} pending cases    /    {s['all']['n']:,} synthetic subjects",
        16,
        mid,
        False,
        "end",
    )
    line(38, 147, 1220, 147)
    text(38, 182, "Initial samples", 17, ink, True)
    text(38, 215, "N / K", 14, mid, True)
    text(124, 215, "N", 14, mid, True, "end")
    text(199, 215, "K", 14, mid, True, "end")
    for i, g in enumerate(panels["pooled"]["groups"]):
        y = 254 + 51 * i
        if g["main"] == g["calibration"]:
            chart.append(f'<rect x="28" y="{y - 25}" width="1205" height="50" fill="#ecf3f7"/>')
        line(38, y - 25, 1220, y - 25)
        text(38, y + 5, f"{float(F(g['ratio'])):.3f}", 15, ink, True)
        text(128, y + 5, f"{g['main']:,}", 14, mid, False, "end")
        text(201, y + 5, f"{g['calibration']:,}", 14, mid, False, "end")
    for j, name in enumerate(("pooled", "flat", "tilted")):
        x0 = 235 + 336 * j

        def x(v):
            return round(x0 + 119 + 119 * v / span, 2)

        text(
            x0, 182, ["All responses", "Flat nuisance row", "Tilted nuisance row"][j], 17, ink, True
        )
        for v in [-span, -span / 2, 0, span / 2, span]:
            text(x(v), 215, f"{v:g}", 13, mid, False, "middle")
            line(x(v), 229, x(v), 688, ink if v == 0 else "#dce4e9", 1.4 if v == 0 else 1)
        text(x0 + 306, 215, "Gain", 14, mid, True, "end")
        for i, g in enumerate(panels[name]["groups"]):
            e = g["effect"]
            if not e:
                continue
            y = 254 + 51 * i
            lo, hi = (x(100 * float(F(e[k]))) for k in ("low", "high"))
            color = colors[g["advantage"]]
            center = x(e["estimate"] * 100)
            line(lo, y, hi, y, color, 3)
            for edge in (lo, hi):
                line(edge, y - 6, edge, y + 6, color, 2)
            point(center, y, color, g["advantage"] == "unresolved")
            text(x0 + 306, y + 5, f"{100 * e['estimate']:+.1f}", 16, color, True, "end")
    line(38, 688, 1220, 688, "#aec2ce")
    text(
        38,
        728,
        "N counts main observations and K counts all calibration observations. Both actions add 16,384 draws.",
        16,
        ink,
    )
    text(
        38,
        759,
        "The response pairs share measured probabilities and maximum contrast. The two shapes describe the simulated population.",
        15,
        mid,
    )
    text(
        38,
        790,
        "Whiskers cover all 33 contrasts jointly with at least 95% confidence. Each ratio was sampled separately.",
        15,
        mid,
    )
    text(
        38,
        821,
        "Hollow points include zero. At N/K = 7/9 the pooled upper limit is −0.00068 pp, too close to zero to see at this scale.",
        15,
        mid,
    )
    (folder / "effects.svg").write_text("\n".join(chart + ["</g></svg>"]) + "\n", encoding="utf8")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
