"""Standalone comparison at x = 1/2 with simultaneous Monte Carlo bounds."""

import argparse
import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

INK, SOFT, LINE = "#142c40", "#465d71", "#d7e1e9"
TEAL, RED, GRAY = "#00736a", "#ac391d", "#67849d"


def render(folder):
    s = json.loads((folder / "summary.json").read_bytes())
    n = s["replicates"]
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = {r["profile"]: r for r in csv.DictReader(f) if r["x"] == "50"}
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="646" viewBox="0 0 1160 646" role="img" aria-labelledby="title desc">',
        '<title id="title">A silent audit cannot establish successful blinding</title>',
        '<desc id="desc">At a true probability of 50%, replacing 10% of unknowns toward state zero produces fewer alerts and more errors as the detector recognizes more controls.</desc>',
        '<rect width="1160" height="646" fill="white"/><g font-family="Segoe UI,Arial,sans-serif">',
    ]
    add = parts.append

    def text(x, y, t, size=15, color=SOFT, bold=False, anchor="start"):
        add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(t)}</text>'
        )

    def line(x, y, u, v, c=LINE, w=1):
        add(f'<path d="M{x} {y} L{u} {v}" stroke="{c}" stroke-width="{w}"/>')

    def pct(row, k):
        return int(row[k]) * 100 / n

    def mark(x, y, k, r, c):
        p = pct(r, k)
        add(f'<rect x="{x}" y="{y - 8}" width="300" height="16" rx="2" fill="#edf2f5"/>')
        add(f'<rect x="{x}" y="{y - 8}" width="{3 * p:.3f}" height="16" rx="2" fill="{c}"/>')
        lo, hi = [x + 300 * int(r[k + "_" + t]) / s["grid"] for t in ("low", "high")]
        line(lo, y, hi, y, INK, 2)
        for v in (lo, hi):
            line(v, y - 4, v, y + 4, INK, 1.5)
        text(x + 378, y + 6, f"{p:.2f}%", 16, c, True, "end")

    text(38, 38, "AXIOM  0.26   /   HIDDEN CONTROLS", 14, TEAL, True)
    text(38, 81, "A silent audit cannot establish successful blinding", 31, INK, True)
    text(
        38,
        112,
        f"True state-0 probability of 50%    /    {n:,} synthetic runs per condition    /    5,120 observations per audit",
        17,
    )
    line(38, 134, 1122, 134)
    text(38, 170, "Detector behavior", 18, INK, True)
    text(308, 170, "Raised an alert", 18, TEAL, True)
    text(742, 170, "Issued a wrong decision", 18, RED, True)
    text(38, 196, "Selective replacement toward 0", 14)
    text(308, 196, "Visible and hidden controls disagree", 14)
    text(742, 196, "Shared response assumed despite possible leakage", 14)
    line(714, 150, 714, 480)
    for i, (key, name, note) in enumerate(
        [
            ("clean", "Clean detector", "Identity response"),
            ("weak", "2% replacement", "No hidden controls recognized"),
            ("up", "10% replacement", "No hidden controls recognized"),
            ("partial", "10% replacement", "75% of hidden controls recognized"),
            ("recognized", "10% replacement", "All hidden controls recognized"),
        ]
    ):
        r = rows[key]
        y = 234 + 56 * i
        text(38, y, name, 16, INK, True)
        text(38, y + 20, note, 14)
        mark(308, y + 4, "alert", r, TEAL)
        mark(742, y + 4, "audited_wrong", r, RED)
        if i == 1:
            line(38, y + 33, 1122, y + 33)
    add('<rect x="38" y="504" width="1084" height="73" fill="#eef4f7" rx="4"/>')
    text(55, 533, "The safety trade-off", 17, INK, True)
    text(
        55,
        559,
        "At 10% replacement with perfect concealment, every audit withheld the decision. Every run still counts in the error rate.",
        16,
        INK,
    )
    text(
        38,
        605,
        "Black marks show simultaneous 99% Monte Carlo limits. Values are rounded. Alerts and wrong releases are disjoint.",
        15,
    )
    text(
        38,
        629,
        "Without independent support for a shared response, the default checker always withholds the verdict.",
        15,
    )
    add("</g></svg>")
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    path = args.folder / "comparison.svg"
    data = render(args.folder)
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    elif path.read_bytes() != data.encode():
        raise ValueError("different SVG")
