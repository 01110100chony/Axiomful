"""Standalone vector plot of the matched budget comparison."""

from fractions import Fraction as F
from pathlib import Path
import json
import sys


def render(s):
    ink, muted, rule = "#14314b", "#425e73", "#cfdae1"
    teal, rust, blue = "#006c61", "#b04b24", "#3456a8"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="600" viewBox="0 0 1120 600" role="img" aria-labelledby="t d">',
        '<title id="t">Measuring versus recalibrating as prices rise</title>',
        '<desc id="d">Paired differences on a common pending population with simultaneous intervals and a separate comparison of winner probabilities.</desc>',
        '<rect width="1120" height="600" fill="#fafcfd"/>',
    ]

    def label(x, y, s, size=16, color=ink, bold=400, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{anchor}">{s}</text>'
        )

    def line(x, y, u, v, col=rule, w=1):
        out.append(
            f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>'
        )

    def dot(x, y, c, r=6):
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')

    label(32, 35, "AXIOM    /    0.15      •      MATCHED PRICE STUDY", 14, teal, 700)
    label(32, 79, "One budget, three prices for recalibration", 32, ink, 700)
    label(
        32,
        111,
        f"{s['n']:,} simulated baselines    /    {s['pending']:,} pending at every price    /    16,384 units per action",
        18,
        muted,
    )
    line(32, 134, 1088, 134)
    line(557, 156, 557, 514)
    label(32, 174, "Gain from measuring", 21, ink, 700)
    label(32, 201, "Correct decisions minus recalibration, percentage points", 15, muted)
    label(587, 174, "Who wins when the choice matters?", 21, ink, 700)
    label(587, 201, "Share of measurement wins in the intermediate range", 15, muted)
    prices = list(s["prices"])
    effects = [s["prices"][p]["measure_vs_calibrate"] for p in prices]
    lim = 5 * (
        int(max(abs(float(F(e[k]))) * 100 for e in effects for k in ("low", "high")) / 5) + 1
    )

    def scale(q):
        return 329 + 177 * 100 * float(F(q)) / lim

    for tick in (-lim, -lim / 2, 0, lim / 2, lim):
        x = scale(F(str(tick)) / 100)
        line(x, 231, x, 468, muted if tick == 0 else rule)
        label(x, 491, f"{tick:+g}" if tick else "0", 14, muted, 400, "middle")
    for tick in (0, 25, 50, 75, 100):
        x = 716 + 3.45 * tick
        line(x, 231, x, 468)
        label(x, 491, f"{tick}%", 14, muted, 400, "middle")
    for j, (p, e) in enumerate(zip(prices, effects, strict=True)):
        y = 269 + j * 83
        label(32, y - 3, p + " ×", 19, ink, 700)
        label(32, y + 19, f"{int(16384 / F(p)):,} draws", 14, muted)
        color = teal if e["estimate"] > 0 else rust
        line(scale(e["low"]), y + 6, scale(e["high"]), y + 6, color, 4)
        dot(scale(e["estimate"]), y + 6, color)
        label(scale(e["estimate"]), y - 10, f"{100 * e['estimate']:+.2f}", 16, color, 700, "middle")
        g = s["prices"][p]["middle"]
        label(587, y - 3, p + " ×", 19, ink, 700)
        label(587, y + 19, f"n = {g['exclusive']}", 14, muted)
        for i, (v, c) in enumerate(
            [
                (g["measure_only"] / g["exclusive"], teal),
                (g["models"]["case_price"]["mean"], blue),
                (g["models"]["price"]["mean"], rust),
            ]
        ):
            b = y + (i - 1) * 17
            line(716, b, 716 + 345 * v, b, c, 7)
            label(726 + 345 * v, b + 4, f"{v:.1%}", 13, c, 700)
    line(32, 517, 1088, 517)
    label(32, 547, "Simultaneous 95% intervals for 33 paired contrasts", 16, ink, 700)
    label(32, 575, "Negative values favor recalibration. First future pair only.", 15, muted)
    for x, c, title in (
        (590, teal, "Observed"),
        (730, blue, "Case + price"),
        (904, rust, "Price only"),
    ):
        dot(x, 542, c, 5)
        label(x + 12, 547, title, 15, ink, 700)
    label(587, 575, "Descriptive only. Eligible cases can change with price.", 15, muted)
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "effects.svg").write_text(
        render(json.loads((root / "summary.json").read_bytes())), encoding="utf8", newline="\n"
    )
