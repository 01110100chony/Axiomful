"""Plot first-pair alert performance and actionable losses, no plotting dependency."""

from pathlib import Path
import json
import sys


def render(s):
    ink, muted, rule, teal, red, light = (
        "#173450",
        "#4c6274",
        "#d3dfe5",
        "#06736c",
        "#af4527",
        "#d6e0e5",
    )
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1140" height="600" viewBox="0 0 1140 600" role="img" aria-labelledby="t d">',
        '<title id="t">Can forecast uncertainty anticipate triage losses?</title>',
        '<desc id="d">First-pair detection sensitivity compared with the outcome of changing the action on a flagged case.</desc>',
        '<rect width="1140" height="600" fill="#f8fbfc"/>',
    ]

    def label(x, y, t, size=16, color=ink, bold=400, anchor="start"):
        out.append(
            f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{anchor}">{t}</text>'
        )

    def line(x, y, u, v, col=rule, w=1):
        out.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{col}" stroke-width="{w}"/>')

    label(32, 36, "AXIOM    /    0.16       •       PROSPECTIVE ERROR DETECTION", 14, teal, 700)
    label(32, 79, "Can a warning tell us when to switch?", 33, ink, 700)
    first = s["first"]
    label(
        32,
        111,
        f"{first['n']:,} pending plans    /    {first['losses']:,} triage losses    /    First future pair per simulated subject",
        18,
        muted,
    )
    line(32, 135, 1108, 135)
    line(580, 158, 580, 496)
    label(32, 177, "Which warnings caught the losses?", 21, ink, 700)
    label(32, 205, "Share of all losses flagged by each baseline rule", 16, muted)
    names = dict(
        full="Full model",
        score="Scores only",
        raw="Raw proxy",
        gap="Small gap",
        reversal="Rank reversal",
    )
    for i, (k, name) in enumerate(names.items()):
        v = s["screen"][k]["high"]
        q = v["losses"] / first["losses"]
        y = 248 + i * 48
        c = teal if k == "full" else muted
        label(32, y + 5, name, 16, c, 700 if i == 0 else 400)
        line(170, y, 475, y, light, 14)
        line(170, y, 170 + 305 * q, y, c, 14)
        label(551, y + 5, f"{q:.1%}", 17, c, 700, "end")
    label(32, 486, "Each cutoff was fixed on earlier data.", 15, muted)
    label(610, 177, "What if every alert reversed the action?", 21, ink, 700)
    label(610, 205, "Share of cases improved, unchanged or worsened", 16, muted)
    for i, (key, title) in enumerate([("high", "Alert"), ("low", "No alert")]):
        g = s["screen"]["full"][key]
        y = 251 + i * 114
        label(610, y, f"{title}    /    {g['n']:,} cases", 17, ink, 700)
        start = 610
        for k, c in (("losses", teal), ("ties", light), ("wins", red)):
            end = start + 490 * g[k] / g["n"]
            line(start, y + 28, end, y + 28, c, 24)
            start = end
        for j, (k, title, c) in enumerate(
            [("losses", "better", teal), ("ties", "same", muted), ("wins", "worse", red)]
        ):
            label(610 + 169 * j, y + 65, f"{g[k] / g['n']:.1%} {title}", 16, c, 700)
    label(610, 486, "Each row compares the alternative with triage.", 15, muted)
    line(32, 515, 1108, 515)
    label(
        32,
        548,
        "A triage loss means only the other action would have produced a correct decisive answer.",
        17,
        ink,
        700,
    )
    label(
        32,
        578,
        "All warnings are computed before either action is sampled. The study reports simultaneous intervals for 26 quantities.",
        15,
        muted,
    )
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    (root / "effects.svg").write_text(
        render(json.loads((root / "summary.json").read_bytes())), encoding="utf8", newline="\n"
    )
