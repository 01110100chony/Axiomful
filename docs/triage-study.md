# Does refining the calculation avoid another block?

**On the native proof, no acquisition was saved in 4,800 new simulated trials.** Every initially inconclusive case had two certified feasible points on opposite sides of the decision rule. The simultaneous upper bound for a saving in this mixture was 0.1142% of subjects, below the predeclared 1% target. AXIOM keeps triage opt-in.

[Method and proof](triage-method.md) · [Local protocol](../experiments/refinement/PROTOCOL.md) · [Parameters](../experiments/refinement/protocol.json) · [Summary with exact bounds](../results/refinement/summary.json) · [World splits](../results/refinement/worlds.json)

![Paired block savings and correct-decision changes with simultaneous intervals](../results/refinement/effects.svg)

## Design

The local protocol and [inherited design](../experiments/frequencies/protocol.json) were hashed before sampling. The [environment record](../results/refinement/environment.json) contains their SHA-256 values. This is a local freeze without an external registration or timestamp. The earlier acquisition study had already found very little room for numerical improvements.

Seed 918372541 generated twelve independent PCG64 substreams of 400 subjects. Each subject drew one of ten equally likely populations, five response families with the target on either side of 0.25. The target was column 3. Each baseline had 12,288 main draws and 3,072 calibration draws per state. Both acquisition options cost 12,288 units at price one per draw. Symmetric protection allocated 0.025 to each possible terminal design at family error 0.05.

For each subject the two conditions shared observations, boxes, feasible points, projections and possible extensions. Each condition compared triage to resolution on **the same initial certificate**. Native used binary64 multipliers. Stress rounded only the exported baseline dual coefficients to the nearest multiple of 1/256, ties to even. The statistical boxes and solver arithmetic were unchanged. Simulation choices were frozen before drawing both potential increments. Both paths used native final proofs. Only pending controls required the two terminal fits. The synthetic truth entered generation and evaluation only. The conditions are paired views of 4,800 subjects.

## Results

| Condition and policy | Stop | Refine | Measure | Calibrate | Correct | Inconclusive | Mean spend | Mean width |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Native resolution | 2,366 | 0 | 1,199 | 1,235 | 4,003 | 797 | 6,231.04 | 0.064484 |
| Native triage | 2,366 | 0 | 1,199 | 1,235 | 4,003 | 797 | 6,231.04 | 0.064484 |
| Rounded resolution | 2,020 | 0 | 1,199 | 1,581 | 4,002 | 798 | 7,116.80 | 0.064863 |
| Rounded triage | 2,020 | 346 | 1,199 | 1,235 | 4,003 | 797 | 6,231.04 | 0.065607 |

All four arms had 4,800/4,800 selected intervals covering the true target, zero observed wrong answers and zero computational failures. Correct means a decisive answer on the right side. The native rate was 83.40%. Such coverage in a conservative simulation neither guarantees perfect coverage nor validates a physical response model.

The 2,434 pending native cases each certified a ≤ t < b. Across all baselines, the mean upper bound on remaining optimization slack was 1.114 × 10⁻⁷ and the maximum was 5.128 × 10⁻⁵. Even the largest gap alone cannot establish a reason to refine. The location of the threshold relative to feasible points matters.

In stress, the mean gap was 0.002590. There were 184 lower and 162 upper attempts. All 346 resolved, reducing width by 0.002118 on average among attempts. Each avoided a calibration block, saving 4,251,648 additional draws across the paired experiment. **All 346 were already decisive with native export.** Preserving the original precision was sufficient in these cases. With rounding, the average selected interval under triage was slightly wider because it avoided further observations and only tightened the decisive side. The objective prioritizes a correct threshold answer and acquisition savings over final width.

Only one subject gained a correct answer and none lost one. That record, [part_02, replica 308](../examples/triage/index.json), was selected after analysis to illustrate the difference. The rounded control requested calibration and remained inconclusive. Refinement certified at or below 0.25. The native proof stopped immediately.

## Monte Carlo uncertainty

Simultaneous coverage of the six prespecified effects is at least 95% under independent draws from this fixed mixture. Each effect received 0.05/6 error probability. Rates use Clopper–Pearson tails at 0.05/12. Correct gain is the probability of a win minus the probability of a loss on a paired subject. Each discordance rate uses tails at 0.05/24. Subtract opposite endpoints and apply the union bound. Exact integer tail checks round outward on the 10⁻¹⁰ grid. The table rounds limits outward again. The experiment's Monte Carlo error is distinct from each subject's inference error.

| Effect per subject | Native estimate [simultaneous interval] | Rounded estimate [simultaneous interval] |
|---|---:|---:|
| Attempt rate | 0% [0, 0.1142]% | 7.2083% [6.2578, 8.2487]% |
| Block saved | 0% [0, 0.1142]% | 7.2083% [6.2578, 8.2487]% |
| Correct gain in percentage points | 0 [−0.1286, 0.1286] | +0.0208 [−0.1285, 0.1753] |

Material value required a lower saving bound above 1% and a lower correct-gain bound above −1 percentage point. Only stress met both criteria. Neither condition established improved correctness. The control already has the same forecast rule and error protection, so this comparison isolates the extra numerical step. It cannot establish global optimality among acquisition policies.

## Validation and timing

* [Isolated audit](../results/refinement/audit.json) checked all 4,800 paired records. The 21,066 checks count 9,600 initial enclosures, 5,560 hypothetical projection proofs, 5,560 terminal proofs and 346 candidate bounds. They share data. There were zero rejected proofs.
* [Cross-check](../results/refinement/crosscheck.json) regenerated all 4,800 worlds, initial counts and both possible increments using a separate population implementation. Independent classification and six beta-quantile comparisons agreed. The largest outward difference was 1.50 × 10⁻¹⁰.
* [Replay](../results/refinement/replay.json) reproduced every uncompressed record byte for byte. On this Windows system with Python 3.12.10, NumPy 2.3.5 and SciPy 1.17.0, four workers took 100.68 seconds for generation and 121.32 seconds for the repeat while the separate audit also ran. Timing and compression metadata are excluded from the comparison.
* [Descriptive timing](../results/refinement/timing.json) alternated the order of the two public plan calls on the first 200 native subjects, clearing the tail cache before each. Mean planning times were 54.25 ms for resolution and 55.76 ms for triage. Median paired overhead was 1.27 ms. All public plan digests agreed with the archived reconstructions. On 346 stress attempts, the extra endpoint routine alone took a median 6.56 ms. Measurements exclude instrument time. They do not establish the price of computation in acquisition units.
* [Post-study analytical check](../results/refinement/analytic.json) enumerated all 343 binary tables formed by choosing each outcome-zero count from {0, 5, 20, 50, 80, 95, 100} out of 100 in each of three streams. Exact elimination identified 134 empty cases, all rejected by inference. For the other 209 tables, force both endpoint routines independently of the gate. Of 418 bounds, 210 were exact initially and 208 tightened. All 418 final bounds equaled the analytical extrema exactly. This finite test does not prove recovery on every polytope.
* The [constructed examples](../examples/triage/index.json) use thresholds selected near the native example's endpoints. Refinement changes the lower endpoint by about 3.56 × 10⁻¹⁶ and the upper by 2.89 × 10⁻¹⁷. Another attempt improves a bound yet still needs data. These are software checks excluded from the experiment. Solver versions or different bases can change such delicate examples.

## Limits and next question

One same-box attempt cannot overcome finite sampling or response ambiguity demonstrated by the witnesses. This test covers a fixed simulated mixture, one cost ratio, symmetric protection and stationary response. No laboratory data, hardware or external service were used. Artificial rounding tests robustness and says nothing about its prevalence. Retain native coefficients. Before deploying triage as a default, test whether measured resource limits or real archived proof formats cause frequent recoverable uncertainty. For the native regime, a higher priority is to compare less conservative simultaneous confidence regions under the same error guarantee, with independent coverage checks and a fresh test set.

## Reproduction

From the repository root install the package as described in the [README](../README.md). The first four commands use only standard Python. The full audit and summary regenerate derived files in the specified folder. The individual check is read-only.

```sh
python -I -S experiments/refinement/audit.py results/refinement --record part_02 308
python -I -S experiments/refinement/audit.py results/refinement --workers 3
python -I -S experiments/refinement/summarize.py results/refinement
python -I -S experiments/refinement/figure.py results/refinement
python -m experiments.refinement.check results/refinement
python -m experiments.refinement.analytic results/refinement
python -m experiments.refinement.benchmark results/refinement
python -m experiments.refinement.examples run/triage-examples
```

Use a fresh output directory for simulation. The reported run set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1`. The comparison validates every uncompressed record against the audited hashes.

```sh
python -m experiments.refinement.simulate --out run/triage-replay --workers 4
python -I -S experiments/acquisition/compare.py results/refinement run/triage-replay
```
