"""Local build and typed boundary of the research-only 4 x 4 cut solver."""

from pathlib import Path
from functools import lru_cache
import ctypes as ct
import hashlib
import os
import subprocess
import numpy as np

SOURCE = Path(__file__).with_name("cuts.c")
BUILD = SOURCE.parents[2] / "run/v017"
LIB = BUILD / (
    "cuts-"
    + hashlib.sha256(SOURCE.read_bytes()).hexdigest()[:16]
    + (".dll" if os.name == "nt" else ".so")
)


def build():
    BUILD.mkdir(parents=True, exist_ok=True)
    if not LIB.exists():
        subprocess.run(
            [
                "gcc",
                "-std=c11",
                "-O3",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-fPIC",
                "-shared",
                str(SOURCE),
                "-o",
                str(LIB),
            ],
            check=True,
        )
    print(LIB)


@lru_cache(maxsize=1)
def function():
    if not LIB.exists():
        raise RuntimeError("Run python -m experiments.futures.kernel first")
    fn = ct.CDLL(str(LIB)).classify_boxes
    fn.argtypes = (ct.POINTER(ct.c_int64), ct.c_size_t, ct.POINTER(ct.c_uint8))
    fn.restype = None
    return fn


def classify(boxes):
    if boxes.ndim != 4 or boxes.shape[1:] != (2, 4, 5) or boxes.dtype != np.int64:
        raise ValueError("expected int64 boxes of shape (n,2,4,5)")
    data = np.ascontiguousarray(boxes)
    out = np.empty(len(data), dtype=np.uint8)
    function()(
        data.ctypes.data_as(ct.POINTER(ct.c_int64)),
        len(data),
        out.ctypes.data_as(ct.POINTER(ct.c_uint8)),
    )
    if np.any(out > 3):
        raise ValueError("malformed bounds")
    return out


if __name__ == "__main__":
    build()
