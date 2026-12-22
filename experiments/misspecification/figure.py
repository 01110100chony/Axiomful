"""Reproducible dashboard of the two primary diagnostics."""

from pathlib import Path
from math import ceil
import runpy
import sys


def render(s):
    models = s["predictive"]["models"]
    policy = s["inference"]["policy"]
    keys = ("raw", "current", "flat", "catalogue", "matched")
    names = ("Raw proxy", "Current", "Flat in x", "Response list", "Full design")
    teal = "#006e67"
    blue = "#325f94"
    orange = "#ba5b16"
    ink = "#102f45"
    faint = "#cfdae0"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="630" viewBox="0 0 1100 630" role="img" aria-labelledby="title desc">',
        '<title id="title">Which predictive assumptions matter?</title>',
        '<desc id="desc">Mean residual error, simulation variance and expected gain when changing the acquisition decision.</desc>',
        '<rect width="1100" height="630" fill="#f7fafb"/>',
        '<g font-family="Segoe UI, DejaVu Sans, sans-serif">',
    ]

    def label(x, y, v, size=15, color=ink, bold=False, anchor="start"):
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{v}</text>'
        )

    def line(x, y, u, v, color, width=1):
        parts.append(f'<path d="M{x} {y} L{u} {v}" stroke="{color}" stroke-width="{width}"/>')

    label(40, 42, "AXIOM    /    0.18        SYNTHETIC MODEL CHECK", 14, teal, True)
    label(39, 87, "Which predictive assumptions matter?", 34, ink, True)
    label(
        40,
        121,
        f"{s['gate']['n']:,} eligible subjects    ·    256 worlds per forecast    ·    1,024 external pairs per subject",
        18,
    )
    label(40, 178, "Predictive law", 17, ink, True)
    label(247, 178, "Squared error of predicted advantage", 17, ink, True)
    label(713, 178, "Action gain over triage (pp)", 17, ink, True)
    line(248, 209, 266, 209, blue, 10)
    label(275, 214, "Residual", 14)
    line(376, 209, 394, 209, orange, 10)
    label(404, 214, "Simulation variance", 14)
    scale = max(models[k]["gain"]["residual"] + models[k]["gain"]["simulation"] for k in keys)
    limit = ceil(
        100
        * max(abs(e[v]) for k, e in policy.items() if k.endswith("triage") for v in ("low", "high"))
    )

    def pos(v):
        return 870 + 150 * 100 * v / limit

    for t in (-1, 0, 1):
        x = 870 + t * 150
        label(x, 214, str(t * limit), 14, ink, False, "middle")
        line(x, 230, x, 510, "#718899" if not t else faint, 1.5)
    for i, k in enumerate(keys):
        y = 262 + 54 * i
        g = models[k]["gain"]
        label(40, y + 6, names[i], 17, ink, True)
        a, b = g["residual"], g["simulation"]
        u = 247 + 304 * a / scale
        line(247, y, u, y, blue, 17)
        line(u, y, u + 304 * b / scale, y, orange, 17)
        label(570, y + 5, f"{a + b:.4f}", 15, ink, True)
        if k == "raw":
            label(805, y + 5, "same action", 14, ink, False, "middle")
            continue
        e = policy[k + "-triage"]
        left, right = pos(e["low"]), pos(e["high"])
        line(left, y, right, y, teal, 3)
        for x in [left, right]:
            line(x, y - 7, x, y + 7, teal, 2)
        parts.append(f'<circle cx="{pos(e["estimate"])}" cy="{y}" r="6" fill="{teal}"/>')
    line(40, 530, 1060, 530, faint)
    label(
        40,
        563,
        "Left bars sum two separately estimated components. Right intervals use paired subjects and a 95% family level.",
        15,
    )
    label(
        40,
        593,
        "The last two controls know the synthetic response catalogue. Only the last knows the composition distribution.",
        15,
    )
    return "\n".join(parts + ["</g></svg>", ""])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    checked = runpy.run_path(str(Path(__file__).with_name("report.py")))["checked"]
    (folder / "effects.svg").write_text(render(checked(folder)[0]), encoding="utf8", newline="\n")
