"""Shared fixed design and record identifiers. No scientific dependencies."""

from fractions import Fraction
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = json.loads((HERE / "protocol.json").read_bytes())


def inputs():
    return {
        name: hashlib.sha256((HERE / name).read_bytes()).hexdigest()
        for name in ("PROTOCOL.md", "protocol.json")
    }


def cells(cfg=CFG):
    for label, response, n, k, origin, truths, margins in cfg["designs"]:
        for value in truths:
            side = "below" if Fraction(value) < Fraction(origin) else "above"
            yield dict(
                label=label,
                response=response,
                n=n,
                k=k,
                origin=origin,
                truth=value,
                side=side,
                margins=margins,
                name=f"{label}_{side}",
            )


def thresholds(cell):
    sign = 1 if cell["side"] == "below" else -1
    return {d: Fraction(cell["truth"]) + sign * Fraction(d) for d in cell["margins"]}


def sizes(cell, arm, cfg=CFG):
    dn, dk = cfg["arms"][arm]
    return cell["n"] + dn, cell["k"] + dk
