"""Freeze the single prespecified conditional rule from development only."""

import argparse
import runpy
from pathlib import Path

A = runpy.run_path(str(Path(__file__).with_name("archive.py")))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("development", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    model = A["train"](args.development)
    A["save"](args.out, model)
    print(model["pending"], "pending", len(model["bins"]), "bins", A["D"]["inputs"](model)["model"])


if __name__ == "__main__":
    main()
