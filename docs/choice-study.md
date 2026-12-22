# AXIOM 0.8 · When should the experiment measure again?

**Keep triage as the reference selector for this cross design.** Adding projected interval width and a correction for forecast level produced two extra correct decisions on the reference mixture and zero on six new response matrices. It failed the frozen replacement criterion. The new rule remains available for research. Neither selector demonstrated an advantage over both fixed actions in both suites. The software defaults remain unchanged.

![Paired effects for ten comparisons](../results/choice/effects.svg)

## Question and protocol

The [previous experiment](regions-study.md) changed the confidence region and sometimes the action. This time all four arms used the same cross region, the same stopping and refinement logic, and the same two possible increments. Only the choice between the two blocks varied. The [method](choice-method.md) describes the 693 candidate settings on earlier data, the selected integer score and the simultaneous inference. The [frozen protocol](../experiments/choice/PROTOCOL.md), [parameters](../experiments/choice/protocol.json) and [input hashes](../results/choice/environment.json) precede the reported evaluation in the local workflow.

* Each subject had four outcomes and four prepared states, 12,288 main draws and 3,072 calibration draws per state. The question was whether the true mass of column 3 strictly exceeded 0.25. The two branches shared α = 0.05 equally.
* One possible block added 12,288 main draws. The other added 3,072 calibration draws to each column. Both cost 12,288 units. Every policy stopped on the same decisive baselines. Recalibration assumed a stationary response.
* Reference sampled ten existing populations uniformly with a fair swap of measured rows 0 and 3. Transfer sampled twelve populations uniformly from six unseen response matrices on both sides of the threshold. Each subject had a fresh uniform permutation of measured labels. The new designs include weak, reversed, split and tied contrasts. Margins were chosen using rounded population means to create difficult cases. These distributions represent specific stress tests.
* Each suite used 12 independent pseudorandom substreams of 300 subjects from seed 395861027. The planner had no access to population truth or future counts. After all actions were fixed, the simulator drew both potential blocks even for stops. It solved both terminal problems for pending cases. Shared observations make comparisons paired. No trial was replaced.
* The primary endpoint was the difference in fractions of pending cases with a correct decisive answer. An incorrect answer, an inconclusive result or a failure scored zero. Changing the reference selector required no failures, a simultaneous lower gain bound **above +1 percentage point** versus triage in both suites and a positive lower bound versus each fixed action in both suites.

## What happened

Of 7,200 synthetic subjects, 2,948 stopped immediately. In all 4,252 remaining cases the initial feasible witnesses already straddled the threshold. No tighter solve was attempted. All four arms had the same acquisition cost, averaging 4,403.20 units per reference subject and 10,110.29 per transfer subject including stops.

| Suite and rule | Measure | Recalibrate | Correct among pending | Inconclusive | Mean pending width | Correct among all 3,600 |
|---|---:|---:|---:|---:|---:|---:|
| Reference · triage | 613 | 677 | 974 / 1,290 | 316 | 0.06114 | 3,284 |
| Reference · adjusted | 654 | 636 | 976 / 1,290 | 314 | 0.06101 | 3,286 |
| Reference · measure | 1,290 | 0 | 898 / 1,290 | 392 | 0.06384 | 3,208 |
| Reference · recalibrate | 0 | 1,290 | 727 / 1,290 | 563 | 0.06222 | 3,037 |
| Transfer · triage | 3 | 2,959 | 1,669 / 2,962 | 1,293 | 0.20904 | 2,307 |
| Transfer · adjusted | 57 | 2,905 | 1,669 / 2,962 | 1,293 | 0.20928 | 2,307 |
| Transfer · measure | 2,962 | 0 | 851 / 2,962 | 2,111 | 0.23023 | 1,489 |
| Transfer · recalibrate | 0 | 2,962 | 1,669 / 2,962 | 1,293 | 0.20901 | 2,307 |

The [full summary](../results/choice/summary.json) retains the exact interval endpoints. Values below are rounded to the nearest 0.01 percentage point. A win means only the first rule delivered a correct decision. The intervals cover all ten gains simultaneously with at least 95% confidence under the sampling protocol.

| Comparison | Reference wins / losses | Gain [interval] in pp | Transfer wins / losses | Gain [interval] in pp |
|---|---:|---:|---:|---:|
| Adjusted − triage | 4 / 2 | +0.16 [−0.81, +1.12] | 0 / 0 | 0.00 [−0.23, +0.23] |
| Triage − measure | 128 / 52 | +5.89 [+1.61, +10.11] | 934 / 116 | +27.62 [+23.86, +31.25] |
| Triage − recalibrate | 280 / 33 | +19.15 [+14.17, +23.93] | 0 / 0 | 0.00 [−0.23, +0.23] |
| Adjusted − measure | 126 / 48 | +6.05 [+1.84, +10.19] | 934 / 116 | +27.62 [+23.86, +31.25] |
| Adjusted − recalibrate | 284 / 35 | +19.30 [+14.26, +24.14] | 0 / 0 | 0.00 [−0.23, +0.23] |

**Reference.** The adjustment changed 59 actions. Of 50 switches to measurement, four gained decisions and two lost them. The nine switches to calibration left correctness unchanged. The data remain compatible with a small loss and with a gain slightly above the proposed one-point threshold. See the [first win and loss](../examples/choice/index.json) selected after evaluation for illustration.

**Transfer.** Of 58 switches, 56 went to measurement and two to calibration. None changed correctness. The interval excludes a one-point gain under this particular mixture. Equal observed correctness does not establish equality for other samples or models. Recalibration won more cases than measurement in every [transfer population](../results/choice/worlds.json), yet measurement alone succeeded on 116 individual pending subjects.

Choosing the better *realized* path after seeing both blocks would have yielded 1,059 and 1,785 correct pending decisions. Triage missed 85 and 116 of those, adjusted missed 83 and 116. This hindsight comparison includes random future variation that a planner cannot observe. It gives an upper bound for the recorded pairs, with no guarantee that the gap is recoverable.

## Why changing actions helped so little

The original forecasts estimate decisiveness. They need only rank the two blocks to choose between them. In the reference suite the measurement forecast underestimated success by 16.87 percentage points on average, but the original ranking still beat both fixed actions. Large errors in absolute forecasts need not imply large gains from changing the decision boundary.

| Suite | Block | Mean forecast | Decisive frequency | Brier score |
|---|---|---:|---:|---:|
| Reference | Measure | 52.75% | 69.61% | 0.1796 |
| Reference | Recalibrate | 51.07% | 56.36% | 0.0940 |
| Transfer | Measure | 28.68% | 28.73% | 0.1186 |
| Transfer | Recalibrate | 52.33% | 56.35% | 0.1182 |

A [post hoc breakdown](../results/choice/gaps.json) compares the two potential outcomes when the forecast favored recalibration by up to five percentage points. On the reference mixture, measurement alone succeeded on 11 of 77 and recalibration alone on eight. On transfer the corresponding numbers were one and 13 of 629. The bins were chosen after observing results. They motivate a test of whether the same forecast gap means different things under different detector responses. They supply no validated override.

## Verification, sensitivity and limitations

The [solver-free audit](../results/choice/audit.json) checked 7,200 baselines, 8,504 hypothetical projections and 8,504 terminal proofs. These 24,208 checks include shared evidence. There were no failed proofs or incorrect decisive answers. All reported target intervals covered their simulated truths. Individual simultaneous boxes can still miss a generating probability. For example, all observed boxes on the triage path contained their generating values in 3,507 reference and 3,488 transfer cases. Empirical target coverage does not certify the physical model.

The [independent arithmetic check](../results/choice/crosscheck.json) replayed all draws, assignments, forecast scores, classifications and ten gain intervals. The maximal absolute difference in forecast probabilities was 9.43 × 10⁻¹³ or less. Against beta quantiles, the maximum outward discrepancy for performance intervals was below 1.91 × 10⁻¹⁰. A [second simulation](../results/choice/replay.json) matched all 7,200 uncompressed records byte for byte.

**Sampling precision.** The first independent replay rounded exact rational matrix entries to binary64 once. It disagreed at transfer shard 00, zero-based replica 21. For example, the generator evaluated (1 − 0.25) × 0.05 as 0.037500000000000006, whereas directly converting 3/80 gives 0.0375. Such differences can change multinomial draws from the same generator state. The checker now verifies the design against rational construction within 2⁻⁵² and replays the generator's staged binary64 operations. No original draw, weight or protocol was edited. A [separate diagnostic](../results/choice/rounding.json) reset the alternate stream at each subject to avoid propagating divergence. At least one baseline or incremental count changed in 452 of 3,600 transfer cases under single rounding. This diagnoses sensitivity of exact replay and does not count changed decisions. Preserve the operation order and environment for byte-level reproduction.

**Dependence.** A separate [exact sensitivity study](../results/choice/dependence.json) generated a uniform four-category table of 30 counts and used two permutations of that same table as calibration columns. All marginal laws were preserved while mutual independence failed. Summing integer multinomial masses over 5,456 tables and 576 permutation pairs, the main stream's box miss rate ranged from 0.1562% to 1.0423%, against 0.5838% under independence. Maximum family miss was 1.3925%. These couplings changed coverage without exceeding the nominal family budget in this small fixed-sample example. They do not extend the cross proof to dependent streams or test detector drift.

**Runtime.** Generation took 139.21 s and repetition 156.53 s with four workers on Windows, Python 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. The [public API benchmark](../results/choice/timing.json) alternated order on the first 60 pending subjects per suite after warm-up and cleared the binomial tail cache before each plan. Mean planning times were 90.03 ms for triage and 90.32 ms for adjusted. All 240 plans and their terminal proofs matched the archive. These are local descriptive timings and exclude instrument latency.

**Next hypothesis.** Test whether estimating the *difference* in resolution rates conditional on a baseline response contrast and the main-to-calibration sample ratio improves ranking. Vary the starting ratios and budgets, hold cross fixed, include both fixed controls, and reserve new response families and seeds. These v0.8 data can serve only as development data for that proposal. No hardware or field effectiveness is claimed.

## Reproduction

Use the [installation steps](../README.md#recompute-from-counts). To check one illustrative pair in isolation, run the first command below. The remaining standard-library commands regenerate derived reports from the archived records.

```sh
python -I -S experiments/choice/audit.py results/choice --record reference_02 56
python -I -S experiments/choice/audit.py results/choice --workers 3
python -I -S experiments/choice/summarize.py results/choice
python -I -S experiments/choice/gaps.py results/choice
python -I -S experiments/choice/figure.py results/choice
```

The numerical commands below use the repository root. For matching thread settings, set `OMP_NUM_THREADS=1` and `OPENBLAS_NUM_THREADS=1` in the shell before starting Python. Use fresh output directories for development, examples and simulation. The test protocol binds the archived selection file, including its original line endings. Compare parsed selection objects across operating systems.

```sh
python -m experiments.choice.develop run/choice-development
python -m experiments.choice.fit run/choice-development
python -m experiments.choice.check results/choice
python -m experiments.choice.rounding results/choice
python -m experiments.choice.dependence results/choice
python -m experiments.choice.examples results/choice run/choice-examples
python -m experiments.choice.timing results/choice
python -m experiments.choice.simulate --out run/choice-reproduction --workers 4
python -I -S experiments/acquisition/compare.py results/choice run/choice-reproduction
python -m pytest -q
```

A hash checks local consistency only. The [raw records and reports](../results/choice/) permit separate reanalysis. The release includes the [development archive](../results/choice-development/) and the [experiment source](../experiments/choice/).
