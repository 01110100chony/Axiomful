"""Archive, numerical and experimental contracts for the offline IBM study."""

from copy import deepcopy
from fractions import Fraction as F
from itertools import permutations, product
import json
from math import comb, factorial

import pytest

from axiom_portable import verify as v
from experiments.ibm import archive as a, design as d, run, crosscheck, transfer, wiring, confirmed


@pytest.mark.parametrize("bits", ["00000000", "10000001", "1110001000000110"])
def test_packed_order(bits):
    packed = a.encode(bits)
    assert int(packed, 16) == int(bits, 2)
    assert a.decode(packed, len(bits)) == bits


@pytest.mark.parametrize("code", ["0", "zz", "FF", "1 ", "ffff"])
def test_bad_packed(code):
    with pytest.raises(ValueError):
        a.decode(code, 8)


def fixture():
    info = dict(
        backend="ibm_fez", d=3, rounds=5, basis="Z", shots=8, n_chains=2, logical_states=[0, 1]
    )
    circuits = []
    qasm = []
    for label in (1, 0):
        regs = {}
        for name in ("10_11_12_13_14", "2_3_4_5_6"):
            data = (
                [[1 - label] * 3] * 8 if name.startswith("10") else [[label, 1 - label, label]] * 8
            )
            regs["c_data_" + name] = data
            regs["c_syndrome_" + name] = [[0] * 10] * 8
            if label == 1:
                qasm.extend([f"bit[3] c_data_{name};", f"bit[10] c_syndrome_{name};"])
        circuits.append(
            dict(
                metadata=dict(basis="Z", logical_state=label, n_syndrome_rounds=5),
                per_shot_cregs=regs,
            )
        )
    return info, circuits, "\n".join(qasm)


def reduce_example(info, circuits, qasm):
    return a.reduce_job(
        "ibm_fez/d3_r5/job_4",
        {
            "info.json": json.dumps(info),
            "bitstrings.json": json.dumps(circuits).encode(),
            "circuit_state0.qasm": qasm.encode(),
            "circuit_state1.qasm": qasm.encode(),
        },
    )


def test_numeric_chain_selection_labels_and_majority():
    result = reduce_example(*fixture())
    assert result[2] == "2_3_4_5_6"
    assert result[-2:] == ("00", "ff")


def test_actual_measurement_map_over_register_labels():
    chain = "2_3_4_5_6"
    qasm = "\n".join(
        f"c_{name}_{chain}[{i}] = measure ${j};"
        for name, qubits in (("data", [12, 14, 16]), ("syndrome", [13, 15, 13, 15]))
        for i, j in reversed(list(enumerate(qubits)))
    )
    assert wiring.mapping(qasm, chain, 3, 2) == ((12, 14, 16), (13, 15, 13, 15))
    with pytest.raises(ValueError):
        wiring.mapping(qasm + qasm, chain, 3, 2)
    job = d.Snapshot("ibm_test/d3_r2/job_1", "X", chain, "0000", "1111")
    row = dict(
        path=job.path,
        label=chain,
        selected="1",
        state="0",
        data="2_4_6",
        syndrome="3_5_3_5",
        matches_label="1",
    )
    moved = dict(row, state="1", data="12_14_16", syndrome="13_15_13_15", matches_label="0")
    assert confirmed.confirmed([job], [row, moved]) == ({job.path}, [job.path])
    with pytest.raises(ValueError):
        confirmed.confirmed([job], [row])
    with pytest.raises(ValueError):
        confirmed.confirmed([job], [row, dict(moved, matches_label="1")])


def test_checked_layout_preserves_adverse_results():
    files = confirmed.subset()
    for name, data in files.items():
        assert (a.OUT / name).read_bytes() == data
    stats = json.loads(files["confirmed.json"])
    assert stats["layout_confirmed"] == 341
    assert stats["paired"]["transfer"]["lost"] == 7
    assert stats["exploratory"]["results"]["other_0"]["wrong"] == 4


@pytest.mark.parametrize(
    "issue", ["duplicate", "basis", "width", "count", "bit", "dimension", "qasm", "rounds"]
)
def test_archive_mismatches_rejected(issue):
    info, circuits, qasm = fixture()
    meta = circuits[0]["metadata"]
    reg = circuits[0]["per_shot_cregs"]["c_data_2_3_4_5_6"]
    if issue == "duplicate":
        meta["logical_state"] = 0
    if issue == "basis":
        info["basis"] = "X"
    if issue == "width":
        reg[0].pop()
    if issue == "count":
        reg.pop()
    if issue == "bit":
        reg[0][0] = True
    if issue == "dimension":
        meta["D"] = 5
    if issue == "qasm":
        qasm = qasm.replace("bit[3]", "bit[4]")
    if issue == "rounds":
        meta["n_syndrome_rounds"] = 4
    with pytest.raises(ValueError):
        reduce_example(info, circuits, qasm)


def test_matching_never_pools_chains_or_devices():
    def job(i, backend="fez", chain="1", basis="Z"):
        return d.Snapshot(f"ibm_{backend}/d3_r3/job_{i}", basis, chain, "0000", "1111")

    jobs = [job(10), job(2), job(3), job(5, chain="2"), job(4, "kingston"), job(7, basis="X")]
    assert d.match(jobs) == {job(2).path: job(10), job(3).path: job(2), job(10).path: job(3)}


def test_mixture_is_strict_and_complementary():
    assert d.mix(["0000", "1111"], [0, 49, 50, 99], 50) == (2, 2)
    with pytest.raises(ValueError):
        d.mix(["00", "11"], [0], 50)


@pytest.mark.parametrize("x", [F(1, 4), F(1, 2), F(11, 20), F(3, 4)])
def test_archive_moment_domination_by_enumeration(x):
    # Enumerate independent permutations, including repetitions of identical bits.
    # At z=2 and z=1/2 check both directions, even for heterogeneous paired shots.
    for z in (F(2), F(1, 2)):
        for zeros, ones in product(range(4), repeat=2):
            aggregate = F()
            for u, w in product(
                permutations([1] * zeros + [0] * (3 - zeros)),
                permutations([1] * ones + [0] * (3 - ones)),
            ):
                # Omit position 0 for calibration. Average over the source selectors.
                aggregate += (x * z ** u[1] + (1 - x) * z ** w[1]) * (
                    x * z ** u[2] + (1 - x) * z ** w[2]
                )
            q = (x * zeros + (1 - x) * ones) / 3
            assert aggregate / 36 <= (1 - q + q * z) ** 2


def test_archive_integrity_and_portable_proof():
    sources = json.loads((a.OUT / "source.json").read_bytes())
    assert sources["sha256"] == run.DATA
    assert {k: s["md5"] for k, s in sources["sources"].items()} == {
        k: t[0] for k, t in a.DEVICES.items()
    }
    assert sum(s["chain_samples"] for s in sources["sources"].values()) == 20654080
    records = run.read_records()
    cal, source = records[0].split(False)
    proof, bounds = run.binary(source[0].count("0"), records[0].n, cal)
    assert proof == json.loads((a.OUT / "certificate.json").read_bytes())
    assert v.verify(proof, json.loads((a.OUT / "counts.json").read_bytes())) == bounds


@pytest.mark.parametrize("m,n", [(1, 1), (4, 9), (10, 6), (11, 11)])
def test_exact_two_sided_ties(m, n):
    for x, y in product(range(m + 1), range(n + 1)):
        weight = comb(m, x) * comb(n, y)
        k = x + y
        probs = [comb(m, i) * comb(n, k - i) for i in range(max(0, k - n), min(m, k) + 1)]
        assert d.fisher(x, m, y, n) == F(sum(p for p in probs if p <= weight), comb(m + n, k))


@pytest.mark.parametrize("n", [256, 512, 1024, 2048, 4096, 5120])
@pytest.mark.parametrize("cost", [5, 13])
def test_exact_grid(n, cost):
    _, radius = d.archive_band(0, n, cost)
    assert 2 * n * (radius - F(1, v.GRID)) ** 2 < cost <= 2 * n * radius**2
    # Taylor lower sums for exp(z) suffice for both error budgets.
    assert sum(F(cost**j, factorial(j)) for j in range(35)) > 120 * (1408 if cost == 13 else 1)


def test_inversion_and_failures():
    assert d.inversion(1, 2, (0, 8, 8)) == F(1, 2)
    assert d.inversion(0, 2, (1, 3, 4)) == 1
    assert d.inversion(1, 2, (1, 1, 2)) is None
    assert run.binary(0, 1024, (1024, 1024, 1024)) == (None, None)
    assert d.metrics((F(), F(1, 2)), F(1, 2))["verdict"] == "at_or_below"
    assert d.metrics((F(3, 4), F(1)), F(1, 2))["wrong"] == 1


def test_saturation_in_sensitivity_bound():
    # At x=1/2, the upper response in the first column is already saturated.
    q = (9 * v.GRID // 10, v.GRID)
    assert transfer.minimum(q, (v.GRID, v.GRID), (0, 0), F(1, 2)) == 8 * v.GRID // 10
    assert transfer.minimum(q, (0, 0), (0, 0), F(0)) == q[0]
    assert transfer.minimum(q, (0, v.GRID), (0, v.GRID), F(1)) == 0


def test_transfer_example_changes_decision_with_same_source():
    tables = []
    for arm, verdict in (("same", "inconclusive"), ("other", "above")):
        counts = json.loads((a.OUT / f"{arm}_counts.json").read_bytes())
        proof = json.loads((a.OUT / f"{arm}_proof.json").read_bytes())
        assert v.decide(*v.verify(proof, counts), F(1, 2)) == verdict
        tables.append(counts)
    assert tables[0]["y"] == tables[1]["y"] == [2386, 1710]
    assert tables[0]["cal"] != tables[1]["cal"]


def test_empty_rate_and_exhaustive_categories():
    job = d.Snapshot("test", "Z", "0", "0" * 2048, "1" * 2048)
    rows = list(run.evaluate(job, job, (1024, 0, 1024), "ordered", 50, 512, 512))
    assert run.describe(rows)["wrong_given_issued"] is None
    assert run.describe(rows)["inconclusive"] == 1


def test_independent_reconstruction_rejects_missing_and_edited_cases():
    j = "ibm_fez/d3_r5/job_1"
    s = d.Snapshot(j, "X", "2", "0" * 32, "1" * 32)
    packed = {j: dict(path=j, shots=32, zero="00000000", one="ffffffff", chain="2", basis="X")}
    rows = [{k: str(z) for k, z in r.items()} for r in run.experiment([s])]
    assert crosscheck.validate(packed, rows)["randomized"] == 12
    for key in ("calibration", "a", "high", "verdict", "rejected"):
        bad = deepcopy(rows)
        bad[0][key] = "9"
        with pytest.raises(ValueError):
            crosscheck.validate(packed, bad)
    with pytest.raises(ValueError):
        crosscheck.validate(packed, rows[:-1])
