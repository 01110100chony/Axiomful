"""Show the observed opportunity curve and outcomes on an independent repeat."""

from fractions import Fraction as F
from pathlib import Path
import json
import sys


def render(s):
    ink, sub, teal, red = "#172f42", "#446074", "#00776b", "#b04422"
    data = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="700" viewBox="0 0 1160 700" role="img" aria-labelledby="title desc">',
        '<title id="title">When only one acquisition action succeeds</title>',
        '<desc id="desc">Discordance by mean resolution forecast and the repeat outcomes after a single winner.</desc>',
        '<rect width="1160" height="700" fill="#f7fafb"/><g font-family="Arial, sans-serif">',
    ]

    def label(x, y, t, size=16, color=ink, bold=False, anchor="start"):
        data.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{t}</text>'
        )

    def rect(x, y, w, h, c):
        data.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')

    def dot(x, y):
        data.append(
            f'<circle cx="{x}" cy="{y}" r="5" stroke="{ink}" stroke-width="2.4" fill="#fff"/>'
        )

    label(44, 41, "AXIOM    /    0.13      •      PAIRED SIMULATIONS", 14, teal, True)
    label(44, 86, "When does the choice change the answer?", 34, ink, True)
    label(
        44,
        121,
        "Both actions start from the same pending case. Success requires a correct, decisive answer.",
        18,
        sub,
    )
    label(44, 180, "Only one action succeeds", 22, ink, True)
    label(44, 211, "Mean resolution score", 15, sub)
    label(624, 211, "Observed", 15, sub, False, "end")
    for x in range(0, 61, 20):
        rect(221 + x * 5.1, 243, 1, 320, "#d7e3e9")
        label(221 + x * 5.1, 235, f"{x}%", 13, sub, False, "middle")
    for i, g in enumerate(s["bins"]):
        y = 265 + i * 46
        label(
            44,
            y + 6,
            [
                "0 to 4%",
                "4 to 20%",
                "20 to 40%",
                "40 to 60%",
                "60 to 80%",
                "80 to 90%",
                "90 to 100%",
            ][i],
            16,
        )
        p = g["first"] / g["n"]
        if p > 0.63:
            raise ValueError("expand chart")
        rect(221, y - 7, p * 510, 14, teal)
        dot(221 + float(F(g["predicted"])) * 510, y)
        label(624, y + 6, f"{p:.1%}", 17, ink, True, "end")
    rect(44, 598, 25, 12, teal)
    label(82, 610, "Test frequency", 15, sub)
    dot(257, 604)
    label(272, 610, "Forecast from historical cases", 15, sub)
    rect(661, 162, 1, 451, "#cbdbe1")
    g = s["groups"]["all"]
    label(700, 180, "Repeat from the same baseline", 22, ink, True)
    label(700, 213, f"Among {g['first']:,} cases with one initial winner", 16, sub)
    labels = [
        ("same_winner", "Same winner", teal),
        ("repeat_tie", "Tie on repeat", "#7891a1"),
        ("opposite", "Opposite winner", red),
    ]
    for j, (k, name, color) in enumerate(labels):
        y = 271 + 88 * j
        label(700, y, name, 17, ink, True)
        part = g[k] / g["first"]
        label(1112, y, f"{g[k]:,}   ·   {part:.1%}", 17, sub, False, "end")
        rect(700, y + 14, 412, 15, "#e0eaee")
        rect(700, y + 14, 412 * part, 15, color)
    label(700, 541, "Different future draws can change the winner.", 16, sub)
    label(700, 569, "The repeat uses two fresh blocks and keeps", 16, sub)
    label(700, 594, "the original counts and population fixed.", 16, sub)
    rect(44, 637, 1068, 1, "#cbdbe1")
    label(
        44,
        670,
        f"{g['n']:,} pending cases   /   One block per policy   /   Bins include their lower edge   /   Descriptive frequencies",
        16,
        sub,
    )
    return "\n".join(data + ["</g></svg>"])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    (folder / "effects.svg").write_text(
        render(json.loads((folder / "summary.json").read_bytes())), encoding="utf8", newline="\n"
    )
