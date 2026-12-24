"""Independent audit of selected QASM wiring and final majorities from pinned tarballs."""

import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import tarfile

from .archive import OUT, require, compare, csv_bytes


def mapping(qasm, chain, width, rounds):
    def read(name, n):
        matches = re.findall(rf"c_{name}_{chain}\[(\d+)\] = measure \$(\d+);", qasm)
        ordered = sorted((int(i), int(v)) for i, v in matches)
        require([i for i, _ in ordered] == list(range(n)), chain + " " + name)
        return tuple(v for _, v in ordered)

    data = read("data", width)
    ancilla = read("syndrome", (width - 1) * rounds)
    return data, ancilla


def audit(directory):
    with (OUT / "shots.csv").open(encoding="ascii") as f:
        shots = {row["path"]: row for row in csv.DictReader(f)}
    manifest = json.loads((OUT / "source.json").read_bytes())
    pending = {(j, k) for j in shots for k in ("bits", "state0", "state1")}
    n = 0
    wiring = []
    for backend, source in manifest["sources"].items():
        path = directory / (backend + ".tar.gz")
        with path.open("rb") as f:
            require(hashlib.file_digest(f, "sha256").hexdigest() == source["sha256"], backend)
        with (
            gzip.open(path) as f,
            tarfile.open(fileobj=f, mode="r|", bufsize=128 * 1024) as archive,
        ):
            for member in archive:
                if not member.name.endswith((".qasm", "bitstrings.json")):
                    continue
                j, name = member.name.rsplit("/", 1)
                row = shots[j]
                chain = row["chain"]
                layout = tuple(map(int, chain.split("_")))
                b = archive.extractfile(member).read()
                if name.endswith(".qasm"):
                    pending.remove((j, name[8:-5]))
                    qasm = b.decode("ascii")
                    labels = re.findall(r"bit\[\d+\] c_data_([\d_]+);", qasm)
                    require(min(tuple(map(int, s.split("_"))) for s in labels) == layout, j)
                    d, r = map(int, j.split("/")[1][1:].split("_r"))
                    for label in labels:
                        bits, ancilla = mapping(qasm, label, d, r)
                        physical = tuple(map(int, label.split("_")))
                        wiring.append(
                            (
                                j,
                                name[13],
                                label,
                                int(label == chain),
                                "_".join(map(str, bits)),
                                "_".join(map(str, ancilla)),
                                int(bits == physical[::2] and ancilla == physical[1::2] * r),
                                hashlib.sha256(b).hexdigest(),
                            )
                        )
                else:
                    pending.remove((j, "bits"))
                    require(hashlib.sha256(b).hexdigest() == row["raw_sha256"], j)
                    sections = b.split(b'"logical_state":')
                    require(len(sections) == 3, j)
                    seen = set()
                    for section in sections[1:]:
                        state = int(section.split(b",", 1)[0].split(b"}")[0])
                        require(state in (0, 1) and state not in seen, j)
                        seen.add(state)
                        start = section.index(f'"c_data_{chain}":'.encode())
                        # Parse just this matrix independently of the full JSON reader.
                        data = section[start:]
                        end = re.search(rb"\]\s*\]", data).end()
                        rows = json.loads(data[data.index(b"[") : end])
                        packed = bytes.fromhex(row[("zero", "one")[state]])
                        require(len(rows) == len(packed) * 8 == int(row["shots"]), j)
                        for i, bits in enumerate(rows):
                            vote = sorted(bits)[len(bits) // 2]
                            require(vote == ((packed[i // 8] >> (7 - i % 8)) & 1), j)
                        n += len(rows)
        print(backend, n, flush=True)
    require(not pending and n == 3779584, "missing archive material")
    return csv_bytes(
        [
            (
                "path",
                "state",
                "label",
                "selected",
                "data",
                "syndrome",
                "matches_label",
                "circuit_sha256",
            ),
            *sorted(wiring),
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    compare({"wiring.csv": audit(args.directory)}, args.write)
