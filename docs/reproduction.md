# Replication criteria fixed before comparison

Require unique (cenario, replica, metodo), all 3 × 300 × 4 keys, exact truth, coverage indicator, failure indicator, four allocations, 8192 paid total and 2048 per column under fixed uniform. Recompute coverage and check endpoint order. Compare l, u, w64, w32 and w16 separately with absolute tolerance 3e-12, relative tolerance zero (two outward 1e-12 grid operations plus floating conversion). Also report bit-for-bit file equality, maximum errors, and any nonzero discrepancies even below tolerance. Different optimal dual bases and largest-remainder ties may change quantized widths or downstream allocation. Inspect divergent keys before interpreting aggregate results. Do not loosen tolerance based on observations.

## Optional reference files

The historical replay uses a separately supplied archive. The main inference commands, the test suite and the AXIOM study in `results/study` work from a clean checkout. The regression tests check the hash of the archived numerical replay and reconstruct the legacy fields from the shipped certificate. When the private reference files exist locally, the tests also compare them directly.

To reproduce the original implementation, place a trusted copy of `Unfold_Axiom_Piloto.zip` under `reference/` and verify its SHA-256 against the digest below. Extract its seven files into `reference/original/`. Keep that directory private. These optional commands run historical Python code in temporary directories and may update the local reports under `results/replication`. Use the environment described in the [installation guide](../README.md#recompute-from-counts).

~~~sh
python scripts/replicate.py
python scripts/diagnose.py
python scripts/counterexample.py
~~~

## Execution and inventory

The nested archive SHA-256 was `15b17eade270ac78190e79c7c3b8ba5ba7438b939c1c6d69ae541c642c9dc35c`, as requested. All seven extracted files were checked against the archive bytes. The repository initially contained only Git metadata. There was no existing CI. CPython 3.12.10 on Windows 10 build 19045 x64, NumPy 2.3.5 and SciPy 1.17.0 with bundled HiGHS ran without a dependency conflict. The system default Python was 3.14, so a project-local 3.12 environment was used.

| Reference file | Audit finding |
|---|---|
| README.md | Correct model and weak-duality argument subject to the stated sampling assumptions. Claims about external literature were outside this replay. |
| unfold_axiom.py | Four paired policies with fixed versus discarded pilot, dense lift and quantized dual evaluation. The response smoothing and random draw dimensions assume a square matrix. Quantile tails are unchecked in the original batch. Solver failures map to flagged unit intervals. |
| exemplo.py | Regenerated in temporary storage. JSON values matched exactly, with CRLF instead of LF on Windows. Its FP32 cast applies after optimization. |
| verificar.py | Correct integer tail and rational bound logic for the supplied example. Its fixed dimensions and totals are specific to this design. It does not establish nonemptiness. |
| exemplo.json | Extracted only y and cal for the new inference input. Both regenerated and imported proofs pass the new checker. |
| validacao.csv | All rows and every numeric field checked, including all three widths and four paid allocations. |
| validacao.txt | All twelve printed summary rows matched after UTF-8 decoding and newline normalization. |

In a temporary extraction the commands were `python -I -S verificar.py exemplo.json`, `python exemplo.py` and `python unfold_axiom.py --runs 300 --seed 76241 --csv reproducao.csv`. The wrapper [replicate.py](../scripts/replicate.py) repeats these steps in a new directory. The exact original and new default limits are

```text
594020759578359097/1342177280000000000
8506922757415531/16777216000000000
```

The [replayed CSV](../results/replication/reproducao.csv) was byte-identical, SHA-256 `26b19c8ec17a6eaa674580b54e532305f02e50d2edaf1f3645bba30978a9bf73`. [Every maximum error](../results/replication/comparison.json) was zero. All 3,600 rows covered the generating value and none failed. These are archival replay results. Only the separate example had full tail verification in the original material. The new study has independent checks for every row.

## Ties and solver dependence

[Tracing](../scripts/diagnose.py) delegates each call to NumPy unchanged and checks every resulting row against the archive. There were 905 equal cutoffs among 12,595 nontrivial largest-remainder operations, including projected count rounding. The archived NumPy argsort behavior is retained. Changing tie resolution can change counts or later random prefixes. None of 900 projected minima tied within 10⁻¹⁰. The smallest gap was 1.0089033 × 10⁻⁶. These are distinct tie mechanisms.

On the example, HiGHS auto and dual simplex produced identical exported FP32 duals. Interior point returned a different dual with the same certified lower endpoint and upper endpoint 170138455321889939/335544320000000000, larger by about 5.17 × 10⁻¹⁰. [Recorded diagnostic](../results/replication/diagnostics.json). Selection of a different dual followed by quantization can change the enclosure. None of these tests changed solver arithmetic to FP16 or FP32.

## A vacuous proof that must not trigger a decision

Run `python scripts/counterexample.py` in any checkout. It checks all 20 marginal bands, reconstructs the two dual bounds and confirms rejection by the current adapter and checker. If the original ZIP is present, it also verifies its digest and runs the archived checker. The `legacy_checker_ran` field distinguishes these two paths. The example uses the legacy dimensions, totals and tail budget. Every prepared state yields only outcome 0, while every main observation is outcome 3. Set the outcome-3 upper response bound to 0.01 for each column and its main lower bound to 0.99. All remaining constraints are trivial. The nontrivial tail probabilities 0.99^2048 and 0.99^16384 are both below 1/800. Each box passes in isolation.

Summing the four upper response inequalities gives q₃ ≤ 0.01 Σ_j x_j = 0.01. The main constraint requires q₃ ≥ 0.99, a contradiction. Give unit multipliers to just these five constraints for the positive objective. Their combined residual on the simplex is 0.98. The lower formula returns 0.98 and zero multipliers for the negative objective give upper bound 1. The legacy checker accepts [49/50, 1] even though no joint distribution exists. A naive decision at 0.44 would be positive.

This demonstrates the logical gap between a universally quantified inequality and a nonempty domain. It does not invalidate weak duality or the original compatible example. The [recorded result](../results/replication/counterexample.json) shows HiGHS reporting infeasibility and the portable checker rejecting the supplied witness independently. AXIOM requires an exact feasible witness before issuing any decision.
