"""Draw simultaneous paired effects and decision instability without graphics dependencies."""

from fractions import Fraction as F
from math import ceil
from pathlib import Path
import runpy
import sys


def render(s):
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="540" viewBox="0 0 1024 540" role="img" aria-labelledby="t d">',
        '<title id="t">Do simulated futures improve triage decisions?</title>',
        '<desc id="d">Gains with simultaneous intervals and counts of changes under independent simulation.</desc>',
        '<rect width="1024" height="540" fill="#f6f8fa"/>',
        '<g font-family="Segoe UI, DejaVu Sans, sans-serif" fill="#172f45">',
    ]

    def label(x, y, t, size=15, bold=False, anchor="start", color="#172f45"):
        lines.append(
            f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}" font-weight="{700 if bold else 400}">{t}</text>'
        )

    def line(x, y, u, v, color, w=1):
        lines.append(f'<path d="M{x} {y} L{u} {v}" stroke="{color}" stroke-width="{w}"/>')

    names = ["32 worlds", "256 worlds", "256 guarded"]
    keys = ["short", "long", "guarded"]
    data = [s["extra"]["short"], s["extra"]["long"], s["primary"]["triage"]]
    limit = ceil(max(abs(float(F(e[k]))) * 100 for e in data for k in ("low", "high")) * 2) / 2

    def x(q):
        return round(480 + 230 * 100 * float(F(q)) / limit, 2)

    label(42, 41, "AXIOM   /   0.17      +      SYNTHETIC STUDY", 13, True, color="#006960")
    label(40, 83, "Does simulating the next block improve triage?", 32, True)
    label(
        42,
        117,
        f"Correct decisions gained per 100 pending cases   ·   n = {s['pending']['n']:,}   ·   simultaneous 95% intervals",
        17,
    )
    label(42, 166, "Prediction rule", 15, True)
    label(816, 166, "Helped", 15, True, "middle")
    label(929, 166, "Hurt", 15, True, "middle")
    for tick in (-1, -0.5, 0, 0.5, 1):
        pos = 480 + 230 * tick
        line(pos, 180, pos, 344, "#698399" if not tick else "#d4dee6", 2 if not tick else 1)
        label(pos, 166, f"{tick * limit:+g}" if tick else "0", 14, False, "middle")
    for i, (name, e) in enumerate(zip(names, data, strict=True)):
        y = 207 + i * 55
        color = "#006960" if i == 2 else "#335d99"
        label(42, y + 6, name, 17, True, color=color)
        line(x(e["low"]), y, x(e["high"]), y, color, 3)
        for k in ("low", "high"):
            line(x(e[k]), y - 7, x(e[k]), y + 7, color, 2)
        lines.append(f'<circle cx="{x(e["estimate"])}" cy="{y}" r="7" fill="{color}"/>')
        for pos, k in ((816, "wins"), (929, "losses")):
            label(pos, y + 6, e[k], 18, True, "middle")
    line(42, 364, 982, 364, "#c8d4dc")
    label(
        42,
        401,
        f"Change of action when only the simulation seed changes   ·   n = {s['gated']['n']:,}",
        18,
        True,
    )
    for i, k in enumerate(keys):
        stat = s["stability"][k]
        q = stat["disagree"] / stat["n"]
        left = 42 + 322 * i
        label(left, 440, names[i], 15)
        label(left, 484, f"{q:.1%}", 29, True, color="#006960")
        label(left + 115, 482, f"{stat['disagree']:,} cases", 15)
    label(
        42,
        520,
        "The second simulation batch is diagnostic only. The guarded rule retains triage when direction is unresolved.",
        14,
    )
    return "\n".join(lines + ["</g></svg>", ""])


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    checked = runpy.run_path(str(Path(__file__).with_name("report.py")))["checked"]
    (folder / "effects.svg").write_text(render(checked(folder)[0]), encoding="utf8", newline="\n")
