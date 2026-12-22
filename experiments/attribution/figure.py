"""Standalone interval figure for the paired attribution study."""

import csv
import json
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def draw(folder):
    summary = json.loads((folder / "criteria.json").read_bytes())
    if summary["status"] != "complete":
        raise ValueError("suppressed conclusions")
    with (folder / "primary.csv").open(encoding="utf8", newline="") as f:
        items = {
            r["effect"] if r["group"] == "pending" else "replication": r for r in csv.DictReader(f)
        }
    with (folder / "components.csv").open(encoding="utf8", newline="") as f:
        items.update({r["effect"]: r for r in csv.DictReader(f)})
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="740" viewBox="0 0 1200 740" role="img" aria-labelledby="title desc">',
        '<title id="title">Which frequencies help choose the next acquisition?</title>',
        '<desc id="desc">Paired gains in correct decisions in percentage points. Main measurements contribute positively. Calibration and interaction intervals cross zero.</desc>',
        '<rect width="1200" height="740" fill="#fbfaf6"/>',
        '<g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def text(x, y, value, size=16, weight=400, color="#193243", anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{anchor}">{escape(value)}</text>'
        )

    def line(x, y, u, v, color, width=1):
        svg.append(f'<path d="M{x} {y} L{u} {v}" stroke="{color}" stroke-width="{width}"/>')

    def pos(p):
        return 438 + 28 * p

    def value(x):
        return f"{x:+.2f}".replace("-", "−")

    text(32, 45, "Which frequencies help choose the next acquisition?", 29, 700)
    text(
        32,
        79,
        f"{summary['pending']:,} pending subjects   /   paired change in correct decisions   /   simultaneous 95% intervals",
        18,
        400,
        "#506577",
    )
    text(32, 120, "Effect", 16, 650)
    text(1166, 120, "Gain in points  [lower, upper]", 16, 650, anchor="end")
    for y, h in ((137, 186), (340, 188), (545, 99)):
        svg.append(f'<rect x="20" y="{y}" width="1160" height="{h}" fill="#eff3f2"/>')
        svg.append(f'<rect x="{pos(-2)}" y="{y}" width="112" height="{h}" fill="#dce4e6"/>')
    for tick in range(-2, 17, 2):
        x = pos(tick)
        line(x, 132, x, 644, "#617684" if tick == 0 else "#d0dadb", 1.6 if tick == 0 else 1)
        text(x, 120, str(tick).replace("-", "−"), 15, 600, anchor="middle")
    main, cal, other = "#0c6959", "#91491c", "#304e77"

    def point(y, key, title, color):
        item = items[key]
        low, mid, high = [100 * float(item[q]) for q in ("low", "gain", "high")]
        if low < -3.5 or high > 17.5:
            raise ValueError("adjust chart range")
        text(32, y + 6, title, 17, 600, color)
        line(pos(low), y, pos(high), y, color, 3)
        for p in (low, high):
            line(pos(p), y - 6, pos(p), y + 6, color, 2)
        svg.append(f'<circle cx="{pos(mid)}" cy="{y}" r="5.5" fill="{color}"/>')
        text(1166, y + 6, f"{value(mid)}  [{value(low)}, {value(high)}]", 16, 600, anchor="end")

    point(162, "total", "Both inputs together", other)
    point(206, "main_average", "Main contribution", main)
    point(250, "cal_average", "Calibration contribution", cal)
    point(294, "interaction", "Interaction", other)
    point(367, "main_first", "Main restored first", main)
    point(411, "main_last", "Main restored last", main)
    point(455, "cal_first", "Calibration restored first", cal)
    point(499, "cal_last", "Calibration restored last", cal)
    point(571, "difference", "Main minus calibration", other)
    point(617, "replication", f"Both pending (n = {summary['matched']:,})", other)
    text(
        32,
        681,
        "The shaded band spans ±2 percentage points. The last row repeats the earlier comparison on an eligible subset.",
        16,
        600,
    )
    text(
        32,
        705,
        "An independent sample from the same population replaces a stream for scoring only. The subject supplies every scientific verdict.",
        15,
        400,
        "#506577",
    )
    svg.append("</g></svg>")
    (folder / "effects.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
