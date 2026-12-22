"""Plot the audited grid on a single percentage-point scale."""

from fractions import Fraction
from pathlib import Path
import json
import sys


def render(s):
    ink, muted, teal, red = "#152f41", "#475d70", "#006b64", "#a63822"
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="730" viewBox="0 0 1140 730" role="img" aria-labelledby="title desc">',
        '<title id="title">Advantage of measurement by non-target composition</title>',
        '<desc id="desc">Two sets of nine simultaneous intervals. Positive values favor measuring. Negative values favor recalibrating.</desc>',
        '<rect width="1140" height="730" fill="#f9fbfc"/>',
        '<g font-family="Arial, sans-serif">',
    ]

    def label(x, y, text, size=16, color=ink, bold=False, anchor="start"):
        items.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{text}</text>'
        )

    def line(x, y, x2, y2, color, width=1):
        items.append(
            f'<path d="M{x} {y} L{x2} {y2}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>'
        )

    label(40, 41, "AXIOM    /    0.11      •      SYNTHETIC STUDY", 14, teal, True)
    label(40, 85, "When does another block of measurements help?", 32, ink, True)
    label(
        40,
        117,
        "Correct decisions from measuring minus recalibrating among pending cases, in percentage points",
        18,
        muted,
    )
    label(40, 175, "Leakage", 15, muted, True)
    label(151, 175, "N / K", 15, muted, True)
    for j, b in enumerate((4096, 16384)):
        origin = 230 + 451 * j

        def scale(v):
            return origin + (v + 22) * 6

        label(origin, 175, f"{b:,} additional observations", 19, ink, True)
        for tick in range(-20, 31, 10):
            x = scale(tick)
            line(x, 217, x, 610, muted if tick == 0 else "#dae2ea", 1.6 if tick == 0 else 1)
            label(x, 206, f"{tick:+}" if tick else "0", 14, muted, False, "middle")
        label(origin + 410, 206, "Gain", 14, muted, True, "end")
        for i, mix in enumerate(("low", "equal", "high")):
            for k, g in enumerate(s["panels"][f"{mix}_{b}"]["groups"]):
                y = 242 + 138 * i + 43 * k
                if j == 0:
                    if k == 0:
                        label(40, y + 5, ["Low", "Equal split", "High"][i], 17, ink, True)
                    label(151, y + 5, g["ratio"], 16, muted)
                e = g["effect"]
                if not e:
                    continue
                lo, hi, mid = [float(Fraction(e[z])) * 100 for z in ("low", "high", "estimate")]
                col = {"measure": teal, "calibrate": red, "unresolved": muted}[g["advantage"]]
                sig = g["advantage"] != "unresolved"
                line(scale(lo), y, scale(hi), y, col, 4 if sig else 2)
                for t in (lo, hi):
                    line(scale(t), y - 4, scale(t), y + 4, col, 1.6)
                items.append(
                    f'<circle cx="{scale(mid)}" cy="{y}" r="5.5" stroke="{col}" stroke-width="2" fill="{col if sig else "white"}"/>'
                )
                label(origin + 410, y + 5, f"{mid:+.1f}" if mid else "0.0", 16, col, sig, "end")
    for y in (354, 492, 631):
        line(40, y, 1095, y, "#cddae2")
    label(40, 664, "●   Measure", 16, teal, True)
    label(205, 664, "●   Recalibrate", 16, red, True)
    label(395, 664, "○   Unresolved", 16, muted, True)
    label(1095, 664, "95% simultaneous intervals across 30 comparisons", 16, muted, False, "end")
    label(
        40,
        703,
        "Low and high place 90% of non-target mass on the least and most leaky states. Each ratio is a separate comparison.",
        16,
        muted,
    )
    return "\n".join(items + ["</g></svg>"])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    (folder / "effects.svg").write_text(
        render(json.loads((folder / "summary.json").read_bytes())), encoding="utf8", newline="\n"
    )
