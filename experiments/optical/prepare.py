"""Recreate the derived logs from the original UCI archive, without network access."""

import argparse
from collections import Counter
from io import BytesIO
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

DIGITS = (0, 6, 8, 9)
FIT = 80
ARCHIVE = "0d7b054fea010270e9b3f06411c654c5e59547732ad626381980baffe0a23fb0"
ROOT = Path(__file__).resolve().parents[2]


def rows(data):
    for line in data.splitlines():
        *features, digit = map(int, line.split(b","))
        if len(features) != 64 or any(not 0 <= x <= 16 for x in features) or not 0 <= digit <= 9:
            raise ValueError("unexpected UCI row")
        if digit in DIGITS:
            yield digit, features


def separate(training):
    used = Counter()
    sums = {d: [0] * 64 for d in DIGITS}
    calibration = []
    for digit, features in training:
        if used[digit] < FIT:
            used[digit] += 1
            sums[digit] = [x + y for x, y in zip(sums[digit], features, strict=True)]
        else:
            calibration.append((digit, features))
    if any(used[d] != FIT for d in DIGITS):
        raise ValueError("missing template images")
    return sums, calibration


def classify(sums, image):
    # The common factor FIT^2 avoids floating-point tie breaks.
    return min(
        DIGITS,
        key=lambda digit: sum(
            (FIT * x - total) ** 2 for x, total in zip(image, sums[digit], strict=True)
        ),
    )


def encode(data):
    return (json.dumps(data, indent=2) + "\n").encode()


def derive(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ARCHIVE:
        raise ValueError("UCI archive differs from the pinned source")
    with ZipFile(BytesIO(raw)) as z:
        sums, cal = separate(rows(z.read("optdigits.tra")))
        source = list(rows(z.read("optdigits.tes")))
    prepared = [(d, classify(sums, x)) for d, x in cal]
    measured = [(d, classify(sums, x)) for d, x in source]
    outputs = {}
    for name in ("full", "pooled"):

        def label(d, mode=name):
            return str(d) if mode == "full" or d == 0 else "other"

        labels = list(dict.fromkeys(map(label, DIGITS)))
        totals = Counter(label(d) for d, _ in prepared)
        plan = dict(
            measured=labels,
            states=labels,
            source_total=len(measured),
            calibration_totals=[totals[d] for d in labels],
        )
        log = [(label(d), label(y)) for d, y in prepared] + [("", label(y)) for _, y in measured]
        lines = ["event,prepared,observed"] + [f"{i},{d},{y}" for i, (d, y) in enumerate(log, 1)]
        outputs[f"{name}/plan.json"] = encode(plan)
        outputs[f"{name}/events.csv"] = ("\n".join(lines) + "\n").encode()
    held = Counter(measured)
    outputs["holdout.json"] = encode([[held[d, y] for d in DIGITS] for y in DIGITS])
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--export", type=Path, help="write a new directory instead of checking the repository"
    )
    args = parser.parse_args()
    outputs = derive(args.archive)
    if args.export:
        args.export.mkdir(exist_ok=False, parents=True)
    for name, data in outputs.items():
        if args.export:
            file = args.export / name
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_bytes(data)
        elif (ROOT / "examples/optical" / name).read_bytes() != data:
            raise ValueError(f"derived evidence mismatch: {name}")
    print(f"{len(outputs)} derived files {'written' if args.export else 'matched'}")


if __name__ == "__main__":
    main()
