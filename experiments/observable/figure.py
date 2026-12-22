"""Plot simulation errors and supported signs without a chart dependency."""

from fractions import Fraction as F
from pathlib import Path
import runpy
import sys

A = runpy.run_path(str(Path(__file__).with_name("audit.py")))


def render(rows):
    ink, muted, teal, amber = "#162f43", "#466174", "#00776b", "#b34c19"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1110" height="645" viewBox="0 0 1110 645" role="img" aria-labelledby="title">',
        '<title id="title">Non-target shift estimated from counts and sign resolution by matrix</title>',
        '<rect width="1110" height="645" fill="#f8fafb"/><g font-family="Arial, sans-serif">',
    ]

    def label(x, y, t, size=16, col=ink, bold=False, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{col}" font-size="{size}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">{t}</text>'
        )

    def line(x, y, u, v, c):
        svg.append(f'<path d="M{x} {y} L{u} {v}" stroke="{c}"/>')

    label(42, 39, "AXIOM   /   0.12     •     HELD-OUT SIMULATIONS", 14, teal, True)
    label(42, 84, "How well can the non-target shift be measured?", 32, ink, True)
    label(
        42,
        118,
        "The shift is relative to equal non-target shares at the same response and target probability.",
        18,
        muted,
    )
    label(42, 170, "Error by true shift", 21, ink, True)
    label(42, 199, "Estimate minus truth, percentage points", 16, muted)
    label(632, 170, "How often is the sign resolved?", 21, ink, True)
    label(632, 199, "Cases with a bound entirely above or below zero", 16, muted)

    def X(x):
        return 310 + x * 17

    def Y(y):
        return 368 - y * 62

    for v in range(-12, 13, 6):
        line(X(v), 217, X(v), 523, "#dbe4e9")
        label(X(v), 547, v, 15, muted, False, "middle")
    for v in range(-2, 3):
        line(74, Y(v), 552, Y(v), "#91a5b2" if v == 0 else "#dbe4e9")
        label(59, Y(v) + 5, v, 15, muted, False, "end")
    label(313, 579, "True shift, percentage points", 16, muted, False, "middle")
    for resolved in (False, True):
        points = []
        for r in rows:
            d = r["scores"]["diagnostic"]
            if (d["sign"] != "unresolved") != resolved:
                continue
            x = 100 * float(F(r["truth"]["shift"]))
            y = 100 * float(F(d["shift"]) - F(r["truth"]["shift"]))
            if abs(x) > 14 or abs(y) > 2.5:
                raise ValueError("point outside plot")
            points.append(f"M{X(x):.1f} {Y(y):.1f}h.1")
        # Separate paths preserve opacity when points overlap.
        for j in range(0, len(points), 12):
            svg.append(
                f'<path d="{"".join(points[j : j + 12])}" stroke="{teal if resolved else amber}" stroke-opacity=".28" stroke-width="3.4" stroke-linecap="round"/>'
            )
    for j, (family, _) in enumerate(A["CFG"]["matrices"]):
        group = [r for r in rows if r["family"] == family]
        n = sum(r["scores"]["diagnostic"]["sign"] != "unresolved" for r in group)
        y = 253 + 78 * j
        label(632, y, f"Matrix {family}", 16, ink, True)
        label(
            1059, y, f"{n:,} / {len(group):,}   ·   {n / len(group):.1%}", 16, muted, False, "end"
        )
        svg.append(
            f'<rect x="632" y="{y + 12}" width="427" height="16" fill="#dfe7eb"/><rect x="632" y="{y + 12}" width="{427 * n / len(group)}" height="16" fill="{teal}"/>'
        )
    label(632, 548, "●   Resolved", 16, teal, True)
    label(816, 548, "●   Unresolved", 16, amber, True)
    line(42, 599, 1060, 599, "#ccdce2")
    label(
        42,
        628,
        "A small point error can coexist with a wide interval. Each point uses only the subject’s initial counts for estimation.",
        16,
        muted,
    )
    return "\n".join(svg + ["</g></svg>"])


if __name__ == "__main__":
    root = Path(sys.argv[1])
    rows, report = A["read"](root)
    A["require"](not report["failures"], "failed proofs")
    (root / "effects.svg").write_text(render(rows), encoding="utf8", newline="\n")
