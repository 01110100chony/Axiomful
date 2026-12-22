"""Rebuild the primary matched-pair comparison from the exact experiment table."""

import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

INK, MUTED, RULE, GOOD, ERROR = "#112e41", "#466275", "#c8d6de", "#007867", "#b34420"


def render(folder):
    with (folder / "risks.csv").open(encoding="utf8", newline="") as f:
        pairs = {
            (r["arm"], r["x_percent"]): r
            for r in csv.DictReader(f)
            if r["design"] == "balanced"
            and r["response"] == "identity"
            and (r["x_percent"], r["delta_percent"], r["destination"])
            in [("52", "0", "none"), ("50", "4", "0")]
        }
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1110" height="550" '
        'viewBox="0 0 1110 550" role="img" aria-labelledby="title desc">',
        '<title id="title">Controls on the measurement path separate two populations</title>',
        '<desc id="desc">Two populations give 52% target readouts. Shared controls preserve '
        "38.23% correct decisions in the clean case and cut errors to 0.049% in the altered case.</desc>",
        '<rect width="1110" height="550" fill="white"/>',
        '<g font-family="Segoe UI, Arial, sans-serif">',
    ]
    add = svg.append

    def label(x, y, s, size=15, color=MUTED, bold=False, anchor="start"):
        add(
            f'<text x="{x}" y="{y}" fill="{color}" font-weight="{700 if bold else 400}" '
            f'font-size="{size}" text-anchor="{anchor}">{escape(s)}</text>'
        )

    def line(x1, y1, x2, y2, c=RULE, dash="none"):
        add(
            f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{c}" stroke-width="1.3" stroke-dasharray="{dash}"/>'
        )

    label(35, 42, "Two populations, the same 52% readout rate", 28, INK, True)
    label(
        35,
        74,
        "Binary experiment   /   4,096 main observations   /   512 controls per state   /   Decision threshold 50%",
        17,
    )
    line(35, 96, 1075, 96)
    label(35, 141, "Control design", 18, INK, True)
    label(255, 132, "Correct decision", 20, GOOD, True)
    label(255, 156, "52% at source, no replacement", 16)
    label(690, 132, "Wrong decision", 20, ERROR, True)
    label(690, 156, "50% at source, 4% replaced toward state 0", 16)
    add('<rect x="22" y="315" width="1060" height="60" rx="6" fill="#e0f4ee"/>')
    for start in (255, 690):
        for i in (0, 10, 20, 30, 40):
            x = start + i * 7.5
            line(x, 191, x, 440)
            label(x, 183, str(i) + "%", 13, anchor="middle")
    for index, (key, title, detail) in enumerate(
        [
            ("ordinary", "Ordinary", "Separate calibration"),
            ("fixed", "Fixed guard", "5% replacement budget"),
            ("shared", "Shared path", "Interleaved controls"),
            ("bypass", "Bypass", "Unaffected controls"),
        ]
    ):
        y = 213 + 66 * index
        label(35, y, title, 17, INK, True)
        label(35, y + 20, detail, 14)
        for x, pop, col, color in [(255, "52", "correct", GOOD), (690, "50", "error", ERROR)]:
            v = 100 * float(pairs[key, pop][col])
            width = v * 7.5
            add(f'<rect x="{x}" y="{y - 6}" width="{width:.4f}" height="19" fill="{color}"/>')
            if width < 2:
                line(x + width, y - 6, x + width, y + 13, color)
            label(
                x + (48 if x == 690 and width < 2 else width + 10),
                y + 9,
                f"{v:.3f}%",
                16,
                color,
                True,
            )
    line(727.5, 191, 727.5, 447, INK, "4 3")
    label(727.5, 469, "5% error limit", 14, INK, True, "middle")
    line(35, 487, 1075, 487)
    label(
        35,
        517,
        "Percentages use all runs. Each panel reports a different source population. Only the right panel measures error.",
        15,
    )
    return "\n".join([*svg, "</g>", "</svg>", ""])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    data = render(args.folder)
    path = args.folder / "comparison.svg"
    if args.record:
        with path.open("x", encoding="utf8", newline="\n") as f:
            f.write(data)
    elif path.read_text(encoding="utf8") != data:
        raise ValueError("stale comparison")


if __name__ == "__main__":
    main()
