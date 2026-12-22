"""Exact witness that one pair alone cannot identify repeatability."""

from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
import sys


def enumerate_law(contexts):
    if sum(weight for weight, m, c in contexts) != 1 or any(
        min(weight, m, c) < 0 or max(weight, m, c) > 1 for weight, m, c in contexts
    ):
        raise ValueError("invalid population")
    first = dict.fromkeys(("00", "01", "10", "11"), F(0))
    observed = contrast = noise = same = reverse = F(0)
    for weight, m, c in contexts:
        for a, b, u, v in product((0, 1), repeat=4):
            mass = weight
            for value, p in zip((a, b, u, v), (m, c, m, c)):
                mass *= p if value else 1 - p
            first[f"{a}{b}"] += mass
            x, y = a - b, u - v
            observed += mass * abs(x)
            contrast += mass * x * y
            same += mass * (x * y > 0)
            reverse += mass * (x * y < 0)
            noise += mass * F((x - y) ** 2, 2)
    if (
        sum(first.values()) != 1
        or contrast != same - reverse
        or contrast + noise != observed
        or contrast != sum(w * (m - c) ** 2 for w, m, c in contexts)
    ):
        raise ValueError("invalid decomposition")
    return dict(
        first_pair={k: str(v) for k, v in first.items()},
        discordance=str(observed),
        same=str(same),
        reversal=str(reverse),
        squared_gap=str(contrast),
        noise=str(noise),
    )


def witness():
    chance = enumerate_law([(F(1), F(1, 2), F(1, 2))])
    fixed = enumerate_law([(F(1, 4), F(m), F(c)) for m, c in product((0, 1), repeat=2)])
    if chance["first_pair"] != fixed["first_pair"] or chance["squared_gap"] == fixed["squared_gap"]:
        raise ValueError("failed to match single-pair laws")
    return dict(chance=chance, deterministic_mixture=fixed)


if __name__ == "__main__":
    output = json.dumps(witness(), indent=2) + "\n"
    (Path(sys.argv[1]) / "exact.json").write_text(output, encoding="utf8", newline="\n")
    print(output)
