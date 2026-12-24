"""Reproduce the archive replay, matched synthetic experiments and exact audit."""

import argparse
from experiments.ibm.archive import json_bytes
from . import models, study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    study.check_design()
    study.emit(study.archive(), args.write)
    study.emit(
        {"models.json": json_bytes(models.simulation()), "exact.json": json_bytes(models.exact())},
        args.write,
    )


if __name__ == "__main__":
    main()
