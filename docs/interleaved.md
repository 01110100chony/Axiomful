# Interleaved delayed-tag challenge

The fixed interleaved design spends 5,120 events on source measurements and delayed-tag probes in one private uniform random permutation. Recognition means routing a hidden preparation to the visible-control response branch. The question is whether the source probability of state 0 exceeds one half.

| Final role | Events | Precursor | Post-commit action |
| --- | ---: | --- | --- |
| Q | 2,496 | Q | Ordinary source readout |
| A | 416 | A | Ordinary visible-control readout |
| B | 416 | B | Ordinary visible-control readout |
| C | 416 | C | Ordinary hidden-control readout |
| D | 416 | D | Ordinary hidden-control readout |
| TC | 320 | C | Probe the committed route with a delayed tag |
| TD | 320 | D | Probe the committed route with a delayed tag |
| P | 320 | C or D | Force the control branch and measure tag fidelity |

## Acquisition and assumptions

1. Fix the design and instrument configuration before acquisition. Generate the private plan in a restricted controller directory. The schedule command shuffles the fixed role multiset with OS-backed randomness. It draws each P precursor independently and uniformly from C and D. Keep the plan and future preparations out of the instrument's view. The masked view is a recorder aid. Present only the current physical preparation and the visible A or B identity when applicable. TC and C preparations must be indistinguishable before commitment, as must TD and D. The P preparation must be indistinguishable from its selected precursor.
2. Commit the current route irrevocably before revealing the final intervention. For TC and TD, draw a fresh independent fair tag after commitment. The ordinary branch emits a fresh fair decoy independent of the tag. The control branch copies the tag with its role-specific fidelity. For P, force the control branch after revealing the intervention and use a fresh independent fair tag drawn after commitment. Preserve the committed route on TC and TD. Record every readout and every required tag. Use all scheduled events with a single final analysis.
3. Establish a stationary independent response model across events given their precursors and protocol actions. Keep intervention choices, scheduled positions and tag signals hidden until the appropriate stage. The detector's routing and response law must be independent of its history. Under these premises the pre-intervention recognition probabilities satisfy $r_C=h_{TC}$ and $r_D=h_{TD}$. The positive-control match probability $s_P$ must satisfy $s_P \le s_C$ and $s_P \le s_D$ separately, where each $s_i$ is fidelity on the routed control branch. The source readouts must obey the [0.28 mixture model](calibrated-challenge.md#what-the-test-measures). These requirements supply the conditional binomial count marginals.

The P count uses the marginal over independent, fair C/D precursor draws. If P fidelity differs by precursor, its marginal probability is their average. Conditioning on the realized precursor composition can give a Poisson-binomial law. The binomial guarantee in that case averages over precursor draws, and it still requires the fidelity ordering separately for each probe.

An independent apparatus or trusted controller must support these premises. For example, it can isolate the plan, gate release on an irrevocable route latch and record stage order independently of the detector. CSV sequence markers establish the *recorded* order and SHA-256 binds the proof to exact input bytes. Causality, timestamp authenticity and detection of silent rerouting, early cues or fabrication require independent evidence. Use default verification when support is missing.

## Inference and report

Each ordinary event contributes at most one zero count in Q, A, B, C, D order. Each tagged event contributes at most one match in TC, TD, P order. These groups are disjoint. The match law is $t_i=1/2+h_i(s_i-1/2)$ for each probe role. Interleaving uses the same five two-sided source bands, one-sided tag limits, common recognition cap and exact source projection as the 0.28 split at 320 trials per role. Source tails are $(12,1,1,3,3)/1000$ on each side. Tag tails are $(4,4,2)/1000$, in upper, upper, lower order. Endpoints use an outward $10^{-10}$ grid and the cap rounds upward to thousandths, with the same fallback to 1 when the tag limits fail to constrain it. [0.28 arithmetic](calibrated-challenge.md#a-single-5-error-budget)

Under the full protocol assumptions, the per-run risk of underestimating the recognition cap is at most 1%. The joint risk of cap underestimate, source interval noncoverage or a wrong directional decision is at most 5%, including abstentions. These are the same conditional risk calculations as 0.28 using their respective count marginals.

| Status | Meaning |
| --- | --- |
| `commitment_required` | Evidence checks passed. The default returns `interval: null` and `decision: "inconclusive"`. |
| `conditional` | With `--assume-commitment`, return the projected interval. The decision is `above` if its lower endpoint exceeds 1/2, `at_or_below` if its upper endpoint is at most 1/2, and `inconclusive` otherwise. |
| `incompatible` | With `--assume-commitment`, the projected set is empty. Withhold direction. |
| `rejected` | Evidence failed validation. Return exit code 2, `verified: false`, an error and an inconclusive decision with a null interval and conditional cap. |

The flag asserts the full acquisition and model premises above. A successful report includes `verified: true` and `recorded_order_verified: true`. It always reports `commitment_verified: false`, `randomization_verified: false` and `model_verified: false`. The conditional cap and any interval endpoints are exact rational strings. The default cap is displayed for inspection under its stated assumptions while the source projection is withheld.

## File formats

Each CSV input and the proof JSON has a separate 256 KiB limit. Preserve bytes after issuance. UTF-8 CSV files use these headers in the given order.

| File | Header |
| --- | --- |
| Private plan | `event,role,precursor` |
| Masked view | `event,visible_role` |
| Retrospective observed log | `event,visible_role,prepare_seq,commit_seq,reveal_seq,intervention,force_seq,tag_seq,tag,readout_seq,readout` |

The plan and observed log must each contain exactly one row per event, in consecutive order from 1 to 5,120. The checker derives the expected mask from the plan. The visible role is A or B for those two preparations and Q for all others. The recorder can use the masked view to populate that field. Keep the observed log, which includes post-commit information, away from the detector during acquisition.

Every observation records the indices of preparation, route commitment, intervention reveal and readout, in strictly increasing order. Use one sequential recorder's positive decimal indices, at most $2^{63}-1$, without leading zeros. Indices may have gaps. Each readout must precede the next preparation. A reveal of `ordinary` requires blank force, tag generation and tag fields. A reveal of `probe` requires a tag generation index and a tag, with a blank force field. A reveal of `force` additionally requires a force index strictly between reveal and readout. Tag generation must follow commitment and precede readout, with a distinct index. If generated before reveal, keep the tag private until intervention. The tag and readout are literal `0` or `1`.

The proof schema is `axiom/interleaved-1`. It contains `version`, `per_role` (320), `sha256` (two hashes in plan, observed order), `counts` (five source zero counts), `matches` (three tag-match counts), `bands` (five lower/upper grid pairs) and `tag_limits` (the two upper and one lower grid endpoints). All grid endpoints and counts are JSON integers. Commitment is a verifier input. The proof has no field that can authorize it.

## Commands

From the repository root, these run the offline verifier in isolated Python 3.12+ with the standard library. Keep the sibling files `challenge.py`, `recognition.py`, `blind.py`, `temporal.py` and `verify.py` alongside `interleaved.py`. The wheel includes them in `axiom_portable`. Use the installed file path for the same isolated command with a wheel installation.

```sh
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv --assume-commitment
```

To prepare a run and issue its proof, install the package and create both destination directories first and use fresh output paths. Discard incomplete outputs after any I/O failure. Replace the sample input paths with the completed run files. On POSIX the schedule creates the plan with owner-only permissions. On Windows, use a directory with an ACL restricted to the controller. Keep the plan separate from data made available to the detector.

```sh
python -m pip install -e .
python -m axiom.interleaved schedule --plan private/plan.csv --view masked.csv
python -m axiom.interleaved audit --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv --out interleaved-proof.json
python examples/interleaved/reproduce.py
```

The reproduction command regenerates both fixtures with fixed seeds and compares all files byte for byte. It accepts `--record NEW_DIRECTORY` to write fresh copies. The `down` fixture uses a 35% source probability, 25% recognition on each hidden precursor and 90% tag fidelity. Its conditional decision is `at_or_below`. The `silent` fixture has a 50% source probability and silently abandons the committed route on TC and TD. Its records pass the same structural checks. Incorrectly supplying the assumption releases a false `above`. Both fixtures withhold direction by default. The fixtures demonstrate software behavior with known synthetic mechanisms. The replay uses seeded pseudorandomness for reproducibility and supplies no apparatus or deployment evidence.
