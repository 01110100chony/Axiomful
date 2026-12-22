"""Plot the audited winner estimates with a separate descriptive price breakdown."""

from fractions import Fraction as F
import json
from pathlib import Path
import sys


def render(s, diag):
    ink, muted, accent, red, rule = "#132e44", "#486275", "#007566", "#ae4826", "#d2dee5"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1140 540" width="1140" height="540" role="img" aria-labelledby="title desc">',
        '<title id="title">Predicting which action alone resolves the question</title>',
        '<desc id="desc">Simultaneous intervals for accuracy on exclusive pairs, with mean forecast and actual measurement frequency by price.</desc>',
        '<rect width="1140" height="540" fill="#f8fafb"/>',
    ]

    def text(x, y, t, size=16, color=ink, weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{t}</text>'
        )

    def line(x, y, u, v, color=rule, width=1):
        svg.append(
            f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
        )

    def dot(x, y, color):
        svg.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{color}"/>')

    text(32, 34, "AXIOM     /     0.14      •      SYNTHETIC HOLDOUT", 14, accent, 700)
    text(32, 75, "Which action alone delivered a correct decision?", 30, ink, 700)
    text(
        32,
        106,
        f"First pair only    /    {s['middle']['first']:,} exclusive winners in {s['middle']['n']:,} intermediate cases    /    {s['pending']['n']:,} pending plans",
        17,
        muted,
    )
    line(32, 127, 1108, 127)
    line(626, 152, 626, 466)
    text(32, 164, "Winner selection accuracy", 21, ink, 700)
    text(32, 189, "Simultaneous 95% intervals across 20 quantities", 15, muted)

    def scale(p):
        return 182 + (100 * float(F(p)) - 40) * 8.4

    for tick in range(40, 81, 10):
        x = scale(F(tick, 100))
        line(x, 210, x, 452)
        text(x, 474, f"{tick}%", 14, muted, anchor="middle")
    names = {
        "triage": "Triage",
        "guarded": "Guarded",
        "direct": "Direct gain",
        "conditional": "Conditional",
        "table": "Prior table",
        "measure": "Measure only",
        "calibrate": "Recalibrate only",
    }
    for i, (arm, name) in enumerate(names.items()):
        v = s["accuracy"][arm]
        color = accent if arm == "triage" else red if arm == "conditional" else muted
        y = 224 + 36 * i
        text(32, y + 5, name, 16, color, 700 if color != muted else 400)
        line(scale(v["low"]), y, scale(v["high"]), y, color, 3)
        dot(scale(v["estimate"]), y, color)
        text(594, y + 5, f"{100 * v['estimate']:.1f}%", 16, color, 700, "end")
    text(658, 164, "How often did measurement win?", 21, ink, 700)
    text(658, 189, "Mean forecasts vs observed shares, descriptive", 15, muted)
    for i, k in enumerate(["price_1", "price_2"]):
        g = diag[k]
        y = 225 + 142 * i
        title = "Equal prices" if i == 0 else "Recalibration costs twice as much"
        text(658, y, title + f"  (n = {g['discordant']})", 16, ink, 700)
        for j, (key, name, color) in enumerate(
            [
                ("conditional", "Conditional", red),
                ("raw", "Raw proxy", muted),
                ("actual", "Observed", accent),
            ]
        ):
            p = (
                g["measure_only"] / g["discordant"]
                if key == "actual"
                else g["probability_errors"][key]["mean"]
            )
            b = y + 29 * (j + 1)
            text(658, b + 5, name, 15, color)
            line(776, b, 1031, b, rule, 7)
            line(776, b, 776 + 255 * p, b, color, 7)
            text(1104, b + 5, f"{p:.1%}", 16, color, 700, "end")
    line(32, 493, 1108, 493)
    text(
        32,
        522,
        "The winner is observed only after acquisition. All seven rules chose before either future outcome was sampled.",
        16,
        muted,
    )
    return "\n".join(svg + ["</svg>", ""])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    args = [
        json.loads((folder / name).read_bytes()) for name in ("summary.json", "diagnostics.json")
    ]
    (folder / "effects.svg").write_text(render(*args), encoding="utf-8", newline="\n")
