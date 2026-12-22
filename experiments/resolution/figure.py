"""Plot all six prespecified differences from the audited contrasts table."""

import csv
from pathlib import Path
import sys
from xml.sax.saxutils import escape


def draw(folder):
    with (folder / "contrasts.csv").open(newline="", encoding="utf8") as f:
        primary = [r for r in csv.DictReader(f) if r["primary"] == "True"]
    if len(primary) != 6 or any(int(r["pairs"]) != 400 for r in primary):
        raise ValueError("expected six complete comparisons")
    rows = []

    def text(x, y, s, sz=16, wt=400, color="#203340", align="start"):
        rows.append(
            f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{wt}" fill="{color}" text-anchor="{align}">{escape(s)}</text>'
        )

    def line(x1, y1, x2, y2, color, w=1):
        rows.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{color}" stroke-width="{w}"/>')

    def pos(p):
        return 484 + 24 * p

    def percent(p):
        return f"{p:+.2f}".replace("-", "−") if p else "0.00"

    rows.extend(
        [
            '<svg xmlns="http://www.w3.org/2000/svg" width="1180" height="538" viewBox="0 0 1180 538" role="img" aria-labelledby="title desc">',
            '<title id="title">Gain in the proportion of resolved questions</title>',
            '<desc id="desc">Simultaneous 95% intervals for all prespecified comparisons. Each row includes the point estimate, limits and the lower bound required to pass.</desc>',
            '<rect width="1180" height="538" fill="#fbfaf6"/>',
            '<g font-family="Segoe UI, Arial, sans-serif">',
        ]
    )
    text(32, 44, "How often did the new policy resolve more questions?", 29, 700)
    text(
        32,
        76,
        "Paired gain in percentage points   /   400 trials per setting   /   simultaneous 95% intervals",
        18,
        400,
        "#47606c",
    )
    text(32, 120, "Setting", 15, 600)
    text(170, 120, "Comparator", 15, 600)
    text(1144, 120, "Gain  [lower, upper]", 15, 600, align="end")
    names = {"cost4": "4× price", "original": "Original", "reverse": "Reversed"}
    comparisons = {
        "measure": "Fixed measure",
        "calibrate": "Fixed calibrate",
        "sensitivity": "Sensitivity",
    }
    for i in (0, 2, 4):
        y = 139 + 52 * i
        rows.append(
            f'<rect x="20" y="{y}" width="1140" height="97" fill="{("#edf1ef" if i == 2 else "#f3f5f2")}"/>'
        )
    for tick in (-5, 0, 5, 10, 15):
        x = pos(tick)
        line(x, 134, x, 449, "#80959d" if tick == 0 else "#d0d9d8", 1.5 if tick == 0 else 1)
        label = f"{tick:+d}" if tick else "0"
        text(x, 120, label.replace("-", "−"), 15, 600, align="middle")
    for i, r in enumerate(primary):
        y = 162 + 52 * i
        text(32, y + 6, names[r["cell"]], 17, 600)
        text(170, y + 6, comparisons[r["comparator"]], 16)
        low, mid, high, limit = [
            100 * float(r[k]) for k in ("low", "gain", "high", "required_lower")
        ]
        if low < -6 or high > 18:
            raise ValueError("range exceeds figure")
        color = "#086958" if r["passed"] == "True" else "#a23d26"
        line(pos(low), y, pos(high), y, color, 3)
        for p in (low, high):
            line(pos(p), y - 6, pos(p), y + 6, color, 2)
        line(pos(limit), y - 13, pos(limit), y + 13, "#b34e20", 4)
        rows.append(f'<circle cx="{pos(mid)}" cy="{y}" r="6" fill="{color}"/>')
        text(
            1144, y + 6, f"{percent(mid)}  [{percent(low)}, {percent(high)}]", 16, 600, align="end"
        )
    line(35, 474, 35, 494, "#b34e20", 4)
    text(51, 490, "The lower endpoint must exceed the orange mark in each row.", 16, 600)
    text(
        32,
        519,
        "Positive values favor the resolution policy. All three settings use weighted protection for adaptive choices.",
        15,
        400,
        "#47606c",
    )
    rows.append("</g></svg>")
    (folder / "primary.svg").write_text("\n".join(rows) + "\n", encoding="utf8")


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
