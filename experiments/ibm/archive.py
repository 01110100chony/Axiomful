"""Reduce pinned IBM hardware archives to one decoded bit per recorded shot."""

import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "ibm"
ORIGIN = "https://zenodo.org/records/20768087/files/"
# Repository checksums identify the exact upstream edition.
DEVICES = {
    "ibm_fez": ("27ce2827dde0713a436179121bfd7173", 41, 164864),
    "ibm_kingston": ("7ed09b461e962c174cedb6c7ee44018b", 155, 1902592),
    "ibm_pittsburgh": ("be1614be0ab19664517b760a8b2bf5bd", 156, 1712128),
}
FILES = {
    "info.json",
    "circuit_state0.qasm",
    "circuit_state1.qasm",
    "calibration.json",
    "bitstrings.json",
}
COLUMNS = ("path", "basis", "chain", "shots", "chains", "raw_sha256", "zero", "one")


def require(condition, context):
    if not condition:
        raise ValueError(context)


def encode(bits):
    require(len(bits) % 8 == 0, "whole bytes required")
    return "".join(f"{int(bits[i : i + 8], 2):02x}" for i in range(0, len(bits), 8))


def decode(code, n):
    require(len(code) * 4 == n and re.fullmatch("[0-9a-f]+", code), "invalid shot vector")
    return "".join(f"{v:08b}" for v in bytes.fromhex(code))


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate key")
    return obj


def reduce_job(path, files):
    info = json.loads(files["info.json"], object_pairs_hook=unique)
    backend, config, job = path.split("/")
    d, r, n, basis = (info[k] for k in ("d", "rounds", "shots", "basis"))
    require(
        backend == info["backend"]
        and config == f"d{d}_r{r}"
        and re.fullmatch(r"job_[0-9]+", job)
        and d in (3, 5, 7, 9, 11)
        and 1 <= r <= 11
        and basis in ("X", "Z")
        and info["logical_states"] == [0, 1]
        and n > 0
        and n % 8 == 0,
        path,
    )
    raw = files["bitstrings.json"]
    circuits = json.loads(raw, object_pairs_hook=unique)
    require(len(circuits) == 2, path)
    expected = None
    packed = {}
    for item in circuits:
        meta = item["metadata"]
        label = meta["logical_state"]
        require(
            type(label) is int
            and label in (0, 1)
            and label not in packed
            and (meta.get("D", d), meta["n_syndrome_rounds"], meta["basis"]) == (d, r, basis),
            path,
        )
        registers = item["per_shot_cregs"]
        circuit = files[f"circuit_state{label}.qasm"].decode("ascii")
        declarations = {
            name: int(width) for width, name in re.findall(r"(?m)^bit\[(\d+)\] (\w+);", circuit)
        }
        require(registers.keys() == declarations.keys(), f"QASM registers {path}")
        chains = sorted(
            tuple(map(int, key[7:].split("_"))) for key in registers if key.startswith("c_data_")
        )
        require(
            len(chains) == info["n_chains"] > 0
            and len(registers) == 2 * len(chains)
            and (expected is None or chains == expected),
            f"chain identity {path}",
        )
        expected = chains
        for chain in chains:
            require(len(set(chain)) == len(chain) == 2 * d - 1, path)
            suffix = "_".join(map(str, chain))
            for prefix, width in (("c_data_", d), ("c_syndrome_", (d - 1) * r)):
                name = prefix + suffix
                values = registers[name]
                require(
                    declarations[name] == width
                    and len(values) == n
                    and all(len(row) == width for row in values),
                    f"shape {path}/{name}",
                )
        key = "_".join(map(str, chains[0]))
        rows = registers["c_data_" + key]
        require(
            all(type(x) is int and x in (0, 1) for row in rows for x in row),
            f"nonbinary data {path}",
        )
        packed[label] = encode("".join("1" if sum(row) > d // 2 else "0" for row in rows))
    return path, basis, key, n, len(chains), hashlib.sha256(raw).hexdigest(), packed[0], packed[1]


def jobs(handle, device):
    # Stream only regular files. Never extract user-controlled paths.
    current, members = None, {}
    with (
        gzip.GzipFile(fileobj=handle) as stream,
        tarfile.open(fileobj=stream, mode="r|", bufsize=128 * 1024) as archive,
    ):
        for entry in archive:
            if entry.isdir():
                continue
            path, name = entry.name.rsplit("/", 1)
            require(path.startswith(device + "/") and name in FILES and entry.isfile(), entry.name)
            if path != current:
                require(not members, "incomplete job")
                current = path
            require(name not in members, entry.name)
            members[name] = archive.extractfile(entry).read()
            if members.keys() == FILES:
                yield reduce_job(path, members)
                members.clear()
    require(not members, "truncated job")


def reduce_device(directory, device):
    filename = device + ".tar.gz"
    md5, count, shots = DEVICES[device]
    with (directory / filename).open("rb") as f:
        require(
            hashlib.file_digest(f, lambda: hashlib.md5(usedforsecurity=False)).hexdigest() == md5,
            f"unexpected Zenodo file {filename}",
        )
        f.seek(0)
        sha = hashlib.file_digest(f, "sha256").hexdigest()
        f.seek(0)
        rows = []
        for row in jobs(f, device):
            rows.append(row)
            if len(rows) % 20 == 0:
                print(device, len(rows), flush=True)
    require(
        len({row[0] for row in rows}) == len(rows) == count
        and sum(2 * row[3] for row in rows) == shots,
        device,
    )
    return rows, dict(
        url=ORIGIN + filename + "?download=1",
        md5=md5,
        sha256=sha,
        snapshots=count,
        shots=shots,
        chain_samples=sum(2 * row[3] * row[4] for row in rows),
    )


def csv_bytes(rows):
    output = io.StringIO()
    csv.writer(output, lineterminator="\n").writerows(rows)
    return output.getvalue().encode("ascii")


def json_bytes(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("ascii")


def compare(files, write):
    if write:
        OUT.mkdir(exist_ok=True)
    for name, data in files.items():
        if write:
            (OUT / name).write_bytes(data)
        else:
            require(data == (OUT / name).read_bytes(), f"replay mismatch {name}")
        print(name, hashlib.sha256(data).hexdigest())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sources, rows = {}, []
    for device in DEVICES:
        more, sources[device] = reduce_device(args.directory, device)
        rows.extend(more)
    data = csv_bytes([COLUMNS, *sorted(rows)])
    manifest = dict(
        sources=sources,
        sha256=hashlib.sha256(data).hexdigest(),
        attribution="Samuel Stein (2026), Zenodo 20768087 v0.1, CC BY 4.0. "
        "One chain per snapshot, final data majority, packed in file order.",
    )
    compare({"shots.csv": data, "source.json": json_bytes(manifest)}, args.write)


if __name__ == "__main__":
    main()
