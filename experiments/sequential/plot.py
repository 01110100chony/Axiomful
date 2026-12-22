"""Draw a standalone SVG from the paired study, with simultaneous uncertainty limits."""

import argparse
import csv
import json
from pathlib import Path
from xml.sax.saxutils import escape

INK, SOFT, LINE = "#122c3f", "#485f71", "#d8e2e7"
TEAL, INDIGO, RED = "#007369", "#5c51a0", "#a9391e"


def render(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        rows = {(r["profile"], int(r["x"])): r for r in csv.DictReader(f)}
    summary = json.loads((folder / "summary.json").read_bytes())
    n, grid = summary["replicates"], summary["grid"]
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="650" viewBox="0 0 1200 650" role="img" aria-labelledby="title desc">',
        '<title id="title">Stopping at the first crossing</title>',
        '<desc id="desc">Savings increase with distance from the threshold. At the threshold, the sequential rule makes more wrong decisions than a single fixed look in all five valid profiles.</desc>',
        '<rect width="1200" height="650" fill="#ffffff"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
    ]
    add = lines.append

    def label(x, y, text, size=15, color=SOFT, bold=False, anchor="start"):
        add(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(text)}</text>'
        )

    def line(x, y, u, v, c=LINE, width=1, dash="none"):
        add(
            f'<path d="M{x} {y} L{u} {v}" stroke="{c}" stroke-width="{width}" stroke-dasharray="{dash}" fill="none"/>'
        )

    def dot(x, y, c, r=5):
        add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')

    def legend(x, y, color, name):
        dot(x, y - 5, color)
        label(x + 14, y, name, 15, color, True)

    def percent(r, key):
        return int(r[key]) * 100 / n

    label(
        38,
        39,
        "AXIOM  0.25   /   SEQUENTIAL DECISIONS",
        14,
        TEAL,
        True,
    )
    label(38, 82, "Early stopping saves the most observations away from 50%", 30, INK, True)
    label(
        38,
        113,
        f"Paired synthetic runs    /    {n:,} paths per condition    /    512 cycles of ten observations    /    One fixed source per run",
        17,
    )
    line(38, 135, 1162, 135)
    line(594, 154, 594, 501)
    label(38, 175, "Mean observations saved", 22, INK, True)
    label(38, 202, "Relative to collecting all 5,120 observations", 16)
    legend(49, 237, TEAL, "Gradual drift")
    legend(231, 237, INDIGO, "Feedback from previous score")

    def sx(x):
        return 123 + (x - 45) * 40

    def sy(y):
        return 462 - 2.5 * y

    for y in range(0, 81, 20):
        line(93, sy(y), 548, sy(y))
        label(78, sy(y) + 5, f"{y}%", 14, SOFT, False, "end")
    labels = [45, 48, 49, 50, 51, 52, 55]
    line(sx(50), sy(80), sx(50), sy(0), "#9babba", 1, "4 4")
    for x in labels:
        label(sx(x), 485, str(x) + "%", 14, INK, x == 50, "middle")
    for profile, c in (("ramp", TEAL), ("feedback", INDIGO)):
        for x in labels:
            row = rows[profile, x]
            value = 100 * (1 - int(row["cycles"]) / (n * 512))
            u = sx(x) + (-5 if c == TEAL else 5)
            low, high = [sy(100 * int(row["saved_" + side]) / grid) for side in ("low", "high")]
            line(u, low, u, high, c, 1.8)
            for v in [low, high]:
                line(u - 4, v, u + 4, v, c, 1.5)
            dot(u, sy(value), c, 3)
            if x in (45, 55):
                label(
                    u,
                    sy(value) + (-13 if c == TEAL else 24),
                    f"{value:.2f}%",
                    14,
                    c,
                    True,
                    "middle",
                )
    label(316, 515, "True probability of state 0", 15, SOFT, False, "middle")
    label(624, 175, "Wrong decisions at the threshold", 22, INK, True)
    label(624, 202, "Percentage of all runs with a true probability of 50%", 16)
    legend(630, 237, SOFT, "Fixed horizon")
    legend(810, 237, TEAL, "First crossing")
    label(1150, 237, "5% limit", 14, RED, True, "end")

    def rx(v):
        return 764 + v * 76

    for axis in range(6):
        line(
            rx(axis),
            260,
            rx(axis),
            468,
            RED if axis == 5 else LINE,
            1,
            "5 4" if axis == 5 else "none",
        )
        label(rx(axis), 490, f"{axis}%", 14, RED if axis == 5 else SOFT, axis == 5, "middle")
    for j, (profile, name) in enumerate(
        [
            ("stable", "Stable"),
            ("ramp", "Gradual drift"),
            ("feedback", "Feedback"),
            ("alternating", "Alternating"),
            ("noisy_phase", "Noisy phase"),
        ]
    ):
        r = rows[profile, 50]
        y = 276 + 44 * j
        label(624, y + 5, name, 15, INK)
        line(rx(percent(r, "fixed_wrong")), y, rx(percent(r, "seq_wrong")), y, "#b0c3cb", 2)
        for key, c in (("fixed_wrong", SOFT), ("seq_wrong", TEAL)):
            a, b = [rx(100 * int(r[key + "_" + k]) / grid) for k in ("low", "high")]
            line(a, y, b, y, c, 2)
            for t in [a, b]:
                line(t, y - 4, t, y + 4, c, 1.5)
            value = percent(r, key)
            dot(rx(value), y, c)
            label(b + 7, y - 7, f"{value:.2f}%", 13, c, True)
    add('<rect x="38" y="540" width="1124" height="56" rx="5" fill="#fff2ed"/>')
    bad = rows["anticipating", 50]
    label(56, 574, "Outside the model", 17, RED, True)
    label(
        245,
        574,
        f"When the detector altered only unknowns, the sequential error rate at 50% reached {percent(bad, 'seq_wrong'):.3f}%.",
        17,
        INK,
    )
    label(
        38,
        626,
        "Whiskers show simultaneous 99% Monte Carlo bounds. Both rules count inconclusive runs in the denominator.",
        15,
    )
    add("</g></svg>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    data = render(args.folder)
    path = args.folder / "comparison.svg"
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as out:
            out.write(data)
    elif path.read_bytes() != data.encode():
        raise ValueError("stale comparison")
