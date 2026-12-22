"""Render the five unique confirmation arms as an accessible, dependency-free SVG."""

import csv
from pathlib import Path
import sys


def draw(folder):
    with (folder / "summary.csv").open(newline="") as f:
        rows = {r["arm"]: r for r in csv.DictReader(f)}
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1030" height="500" viewBox="0 0 1030 500" role="img" aria-labelledby="title desc">',
        '<title id="title">Resolution rates in the independent confirmation</title>',
        '<desc id="desc">With 32,768 total draws, the balanced allocation resolved the most decisions of the three allocations tested. Both initial designs had 24,576 draws.</desc>',
        '<rect width="1030" height="500" fill="#fbfaf6"/>',
        '<g font-family="Segoe UI, Helvetica, Arial, sans-serif" fill="#172c39">',
    ]

    def text(x, y, value, size=16, color="#172c39", weight=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{value}</text>'
        )

    text(38, 47, "How often did the interval resolve the question?", 28, weight=700)
    text(
        38,
        78,
        "Broad detector   /   true probability 5%   /   threshold 15%   /   1,600 paired replicates",
        17,
        "#445e68",
    )
    text(38, 122, "Main draws", 15, weight=600)
    text(166, 122, "Calibration", 15, weight=600)
    text(320, 122, "Correct decisions", 15, weight=600)
    text(980, 122, "Resolved", 15, weight=600, anchor="end")
    for tick in range(0, 51, 10):
        x = 320 + tick * 11
        svg.append(f'<path d="M{x} 145 V435" stroke="#d6deda" stroke-width="1"/>')
        text(x, 462, f"{tick}%", 14, "#445e68", anchor="middle")
    for y, arm in [
        (173, "original"),
        (220, "reversed"),
        (301, "more_main"),
        (348, "balanced"),
        (395, "more_cal"),
    ]:
        row = rows[arm]
        if int(row["failures"]):
            raise ValueError("figure expects complete confirmation")
        correct = int(row["verified"]) - int(row["wrong"]) - int(row["inconclusive"])
        pct = 100 * correct / int(row["verified"])
        color = "#087365" if arm == "balanced" else ("#98a7ae" if y < 250 else "#345978")
        text(38, y + 6, f"{int(row['main']):,}", 18, weight=600)
        text(166, y + 6, f"{int(row['calibration']):,}", 18, weight=600)
        svg.append(
            f'<rect x="320" y="{y - 12}" height="24" width="{11 * pct:.3f}" fill="{color}"/>'
        )
        text(332 + 11 * pct, y + 6, f"{pct:.1f}%", 17, weight=600)
        text(980, y + 6, str(correct), 18, weight=600, anchor="end")
    svg.append('<rect x="25" y="245" width="980" height="31" fill="#e4ebe8"/>')
    text(38, 266, "After 8,192 additional draws", 15, weight=600)
    text(
        38,
        488,
        "Each replicate contributes one balanced outcome shared by both starting designs.",
        14,
        "#445e68",
    )
    svg.append("</g></svg>")
    (folder / "decisions.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
