"""Draw the prespecified gains and simultaneous uncertainty using standard Python."""

import csv
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def draw(folder):
    with (folder / "primary.csv").open(encoding="utf8", newline="") as f:
        data = {(r["candidate"], r["control"]): r for r in csv.DictReader(f)}
    if len(data) != 11 or any(int(r["family"]) != 11 for r in data.values()):
        raise ValueError("incomplete simultaneous family")
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="760" viewBox="0 0 1200 760" role="img" aria-labelledby="title desc">',
        '<title id="title">Value of the observed frequencies in acquisition planning</title>',
        '<desc id="desc">Paired differences in correct decision rates with simultaneous 95 percent intervals. The donor comparison uses eligible pairs only.</desc>',
        '<rect width="1200" height="760" fill="#fcfbf8"/>',
        '<g font-family="Segoe UI,Arial,sans-serif">',
    ]

    def text(x, y, value, size=16, weight=400, color="#172f3f", align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{align}">{escape(value)}</text>'
        )

    def line(x, y, u, v, color, width=1):
        svg.append(f'<path d="M{x},{y} L{u},{v}" stroke="{color}" stroke-width="{width}"/>')

    def pos(d):
        return 585 + 27 * d

    def fmt(d):
        return (f"{d:+.2f}" if d else "0.00").replace("-", "−")

    text(30, 45, "Do observed frequencies improve the next choice?", 29, 700)
    text(
        30,
        77,
        "Gain in correct decisions in percentage points   /   11 simultaneous 95% intervals   /   positive favors the candidate",
        17,
        400,
        "#516777",
    )
    text(30, 119, "Candidate", 15, 600)
    text(170, 119, "Comparison", 15, 600)
    text(1166, 119, "Gain  [lower, upper]", 15, 600, align="end")
    for y, height in [(138, 184), (332, 184), (526, 100), (636, 54)]:
        svg.append(f'<rect x="20" y="{y}" width="1160" height="{height}" fill="#eff3f1"/>')
    for tick in range(-6, 13, 2):
        x = pos(tick)
        line(x, 133, x, 691, "#7d8f99" if tick == 0 else "#d6dedf", 1.6 if tick == 0 else 1)
        text(x, 119, str(tick).replace("-", "−"), 14, 600, align="middle")
    pairs = [
        ("protected_measure", "Always measure after stop check"),
        ("protected_calibrate", "Always calibrate after stop check"),
        ("fixed_measure", "Fixed measurement, full alpha"),
        ("fixed_calibrate", "Fixed calibration, full alpha"),
        ("donor", "Matched independent choice"),
        ("contrast", "Contrast rule"),
    ]
    for j, (control, label) in enumerate(pairs):
        for k, candidate in enumerate(("resolution", "contrast")):
            if control == candidate:
                continue
            row = data[candidate, control]
            y = [162, 249, 356, 443, 555, 662][j] + k * 40
            lo, mid, hi = [float(row[key]) * 100 for key in ("low", "gain", "high")]
            if lo < -7 or hi > 12.5:
                raise ValueError("increase axis range")
            color = ("#086954", "#345c9a")[k]
            text(30, y + 6, candidate.capitalize(), 17, 650, color)
            text(170, y + 6, label, 15)
            line(pos(lo), y, pos(hi), y, color, 3)
            for point in (lo, hi):
                line(pos(point), y - 6, pos(point), y + 6, color, 2)
            svg.append(f'<circle cx="{pos(mid)}" cy="{y}" r="5.6" fill="{color}"/>')
            text(1166, y + 6, f"{fmt(mid)}  [{fmt(lo)}, {fmt(hi)}]", 16, 600, align="end")
    n = int(data["resolution", "protected_measure"]["pairs"])
    m = int(data["resolution", "donor"]["pairs"])
    text(
        30,
        720,
        f"Matched choices use {m:,} pairs with both baselines pending. All other rows use {n:,} independent subjects.",
        16,
        600,
    )
    text(
        30,
        744,
        "Fixed designs spend the full block without an initial decision. The other comparisons share a common stop and error allocation.",
        15,
        400,
        "#516777",
    )
    svg.append("</g></svg>")
    (folder / "gains.svg").write_text("\n".join(svg) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
