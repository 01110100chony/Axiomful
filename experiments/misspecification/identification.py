"""Post hoc check of how much the catalogue reveals from calibration alone."""

import gzip
import json
from pathlib import Path
import sys
import numpy as np
from scipy.special import softmax
from .audit import read, save, require
from .design import labels, scenario
from .catalogue import LIB


def identify(folder):
    rows, _ = read(folder)
    offset = 0
    correct = []
    confidence = []
    support = []
    for label in labels():
        with gzip.open(folder / (label + ".jsonl.gz")) as fp:
            for line in fp:
                row = rows[offset]
                offset += 1
                if not row["internal"]:
                    continue
                r = json.loads(line)
                calibration = np.asarray(r["counts"]["cal"])
                probs = softmax(np.sum(calibration * np.log(LIB), axis=(1, 2)))
                index = int(probs.argmax())
                # Reveal the sampled family and permutation only for scoring.
                true = np.array(scenario(r["indices"])[6])[r["order"]] / 100
                correct.append(int(np.array_equal(LIB[index], true)))
                confidence.append(float(probs[index]))
                support.append(row["internal"]["support"])
    require(offset == len(rows), "missing records")
    return dict(
        eligible=len(correct),
        correct=sum(correct),
        lowest_model_probability=min(confidence),
        above_99=sum(x >= 0.99 for x in confidence),
        single_retained_response=support.count(1),
    )


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = identify(folder)
    save(folder / "identification.json", result)
    print(result)
