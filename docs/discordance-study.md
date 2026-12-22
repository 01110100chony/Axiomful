# When does choosing the action change the answer?

**AXIOM 0.13 · Independent paired repetitions in simulation**

An observable screen identified **25.0% of pending cases containing 75.4% of all first-pair disagreements**. Only one action succeeded in 40.07% of the flagged cases and in 4.37% of the remaining cases. The signal predicted where the choice mattered. Choosing the winner was harder. The new controller gained four net correct answers over triage among 3,482 pending subjects. Its simultaneous interval included zero. **Keep triage.**

[Method and proof](discordance-method.md) · [Frozen protocol](../experiments/discordance/PROTOCOL.md) · [Design](../experiments/discordance/protocol.json) · [Training counts](../experiments/discordance/model.json) · [Results](../results/discordance/summary.json)

## From historical data to a fresh test

The [0.12 study](observable-study.md) found 19 score changes among 1,110 switches between two selectors. That denominator excludes cases on which those selectors agreed. Here the primary population is **every pending baseline**, regardless of which policy would switch. A correct decisive answer scores one. An inconclusive, wrong or failed answer scores zero. A discordance means exactly one action scores one.

The 4,820 pending historical cases contained 678 discordances. We used them to design and fit a frequency table before new draws. It uses the mean of two initial resolution scores to predict discordance. A second table uses this bin, baseline size and triage choice to predict the winner among discordances. Neither sees the actual margin, response or future data. The high group has fitted discordance probability at least 25%. For this fit that corresponds to a **mean initial resolution score from 20% inclusive to 90% exclusive**. A resolution score is a projection from the plan. Its numerical value need not be a calibrated success probability.

The fresh study drew 7,200 independent baselines using four new matrices M–P and seven absolute distances from the 0.25 threshold, from 0.030 to 0.120 in steps of 0.015. Both sides were sampled. The two initial sizes N were 8,192 and 8,960, with K = 20,480 − N calibration observations equally divided across four states. Of non-target mass, 10% went to state 2. The remaining 90% was split over 901 possible allocations to states 0 and 1. Each extra block cost 16,384 observations. We locked choices before sampling four independent increments, two per action. Each branch reused the original baseline. Only the **first pair** scored the operational policies.

## Where the result changes

There were 3,718 initial stops and 3,482 pending cases. No numerical refinement was attempted. Among the pending cases, both actions succeeded 749 times and neither succeeded 2,270 times. Measurement alone succeeded 184 times and calibration alone 279 times. The first pair therefore differed in **463 cases, 13.30%** [11.53%, 15.22%]. The number of different categorical answers was also 463. No incorrect decisive answers occurred.

| Predicted discordance | Pending | Measure only | Calibrate only | Observed rate, simultaneous 95% | Measure minus calibrate, pp |
|---|---:|---:|---:|---:|---:|
| High | 871 | 131 | 218 | 40.07% [34.83%, 45.47%] | −9.99 [−18.67, −2.71] |
| Low | 2,611 | 53 | 61 | 4.37% [3.20%, 5.79%] | −0.31 [−2.11, +1.35] |

The prespecified high-minus-low rate difference was **+35.70 percentage points** [29.04, 42.27]. High discordance favored recalibration on average. In 131 high-group cases only measurement succeeded. A low score alone does not justify stopping, as one action still succeeded exclusively in 114 low-group cases. The conditional contrast across groups describes selection from baseline observations, not the effect of intervening on a score.

![Predicted and observed discordance and the independent repeat](../results/discordance/effects.svg)

| Mean resolution score | Pending | Predicted discordance | Observed discordance |
|---|---:|---:|---:|
| [0%, 4%) | 1,769 | 0.65% | 0.68% |
| [4%, 20%) | 384 | 17.27% | 16.93% |
| [20%, 40%) | 235 | 38.72% | 44.68% |
| [40%, 60%) | 211 | 52.53% | 46.92% |
| [60%, 80%) | 236 | 41.19% | 41.95% |
| [80%, 90%) | 189 | 30.00% | 24.34% |
| [90%, 100%] | 458 | 10.46% | 8.08% |

The extremes have different interpretations. In the lowest bin 1,757 of 1,769 cases remained unresolved under both actions. In the highest bin both succeeded in 421 of 458. The largest observed difference rate occurred in the 40–60% bin. The individual bin frequencies are descriptive and do not identify an optimal cutoff.

High versus low rates were 40.2% versus 7.0% on M, 38.7% versus 5.6% on N, 38.9% versus 3.8% on O and 42.4% versus 2.8% on P. The same ordering held at both initial sizes. The table's descriptive AUC was 0.867. Brier loss was 0.08766 for the fitted screen and 0.11535 for the historical constant. The simple proxy formed from the two raw scores was slightly better at 0.08578. These comparisons do not establish that binning improves probability forecasts.

## How much repeats?

Of the 463 initial exclusive winners, **215 won again**, **227 became ties** and **21 reversed**. Among the 3,019 first-pair ties, 205 became discordant on repeat. Conditioning only on first-pair winners misses those 205. Each count below uses the same initial population and baseline for both independent future pairs.

| First pair / second pair | Calibration only | Tie | Measurement only |
|---|---:|---:|---:|
| Calibration only | 142 | 131 | 6 |
| Tie | 120 | 2,814 | 85 |
| Measurement only | 15 | 96 | 73 |

Repeating measurement alone changed its success score in 283 cases. Repeating calibration alone changed it in 255. Hence observing a disagreement once does not prove the action itself enjoys a persistent advantage.

Let m and c denote the true conditional probabilities of a successful outcome given the complete population and baseline. The [two-pair identity](discordance-method.md#why-repeat-the-paired-experiment) estimates E[(m−c)²] as (215−21)/3,482 = **0.05572** [0.03709, 0.07566]. This is a squared probability difference. It is positive even when the better action depends on the case. It gives no individual guarantee. The high and low estimates were 0.17451 and 0.01609, with high minus low **0.15843** [0.08160, 0.23503]. The screen also concentrated reproducible differences.

Averaging the two pairs gives discordance 0.12981. The exact sample decomposition assigns 0.05572 to the squared conditional gap and 0.07410 to future sampling variation, or about 43% and 57% of this mean, respectively. These are descriptive shares of an aggregate, not labels for individual cases. A [counterexample](../results/discordance/exact.json) gives identical single-pair distributions with entirely different repeatability.

## Does this improve autonomous acquisition?

The gated candidate uses its trained winner model only for the high group and otherwise retains triage. The unrestricted candidate applies that winner model on all pending subjects. Both preserve the common stop and refinement logic.

| Policy | Correct among pending | Correct overall | Inconclusive | Missed successes vs hindsight |
|---|---:|---:|---:|---:|
| Gated | 1,056 | 4,774 | 2,426 | 156 |
| Unrestricted | 1,056 | 4,774 | 2,426 | 156 |
| Triage | 1,052 | 4,770 | 2,430 | 160 |
| Augmented from 0.12 | 1,051 | 4,769 | 2,431 | 161 |
| Always calibrate | 1,028 | 4,746 | 2,454 | 184 |
| Always measure | 933 | 4,651 | 2,549 | 279 |

Hindsight takes any available success and reaches 1,212 pending successes. All policies paid for one additional block per pending case, totaling 57,049,088 observations each. Neither branch repetition nor the unchosen action counts as deployed spending.

Among first-pair discordances the candidate selected the winner in 307/463 cases (66.31% [59.00%, 73.11%]) and triage in 303/463 (65.44% [58.11%, 72.30%]). The candidate changed 82 of 3,482 triage choices, gaining 20, losing 16 and tying 46. Its primary gain was **+0.115 pp [−0.717, +1.023]** against triage. Its gains were +0.144 pp [−0.685, +1.067] against the previous augmented rule, +3.532 pp [1.568, 5.932] against measurement and +0.804 pp [−0.283, +2.278] against recalibration. The adoption requirement was a lower bound above +1 pp against triage and above zero against all other controls. It failed.

An [exhaustive diagnostic](../results/discordance/diagnostics.json) found that the fitted winner table differed from triage in only three of 28 possible cells, all already in high bins. The gate therefore changed **zero decisions by construction** relative to the unrestricted fit. The repeat scored 18 gains and 15 losses on the 82 changes, a descriptive check sharing the same baselines. There is no evidence here of added operational value from gating.

## Verification and limits

The isolated audit verified [28,092 proof objects](../results/discordance/audit.json), including 7,200 initial proofs, 6,964 projections and 13,928 potential endpoints. Zero proof failures or incorrect decisive answers were observed. First-pair target coverage was 7,200/7,200 for each policy. This empirical result does not imply perfect future coverage. The [independent check](../results/discordance/crosscheck.json) regenerated observations, reconstructed historical counts, checked decisions and aggregate scores, and compared all 17 simultaneous intervals with beta quantiles. The largest endpoint discrepancy was below 10⁻¹⁰. A second simulation reproduced [all 24 uncompressed streams](../results/discordance/reproduction.json) by SHA-256. Local hashes establish consistency only. The first simulation took 212.4 seconds with five workers on the [recorded host](../results/discordance/environment.json), excluding the audit.

These results rely on a stationary multinomial response, four states, independent potential increments, two initial sizes, one fixed equal-price block and a synthetic population. A deployment supplies one branch and cannot directly observe these repeated contrasts. The conditional mechanism can change with different coupling, drift or population shifts. The 25% cutoff is an experimental design choice. No threshold certificate, public action or policy default was changed.

**Next test.** Improve the conditional winner model in the intermediate range and compare it against a direct signed-gain predictor using identical information. Check before sampling that any proposed gate actually separates their actions. Use fresh cases and additional predeclared prices. Retain the independent repeat so that frequent disagreements and systematic advantages can be distinguished.

## Reproduction

From the checkout, the first command checks stream hashes and recomputes the study from local audit manifests. The [examples](../examples/discordance/index.json) are illustrative selections. For the reversal example measurement succeeds on pair one and recalibration succeeds on pair two. The portable result binds the original measurement request. The record command verifies all four branches from the archive.

```sh
python -I -S experiments/discordance/report.py
python -I -S experiments/discordance/lookup.py examples/discordance/reversal-plan.json --counts examples/discordance/reversal-counts.json
python -I -S standalone/verify.py examples/discordance/reversal-result.json --plan examples/discordance/reversal-plan.json --initial-counts examples/discordance/reversal-counts.json --increment examples/discordance/reversal-increment.json
python -I -S experiments/discordance/audit.py results/discordance --record part_00 221
```

For full regeneration follow the [installation instructions](../README.md#recompute-from-counts), use fresh output directories and set OMP_NUM_THREADS and OPENBLAS_NUM_THREADS to 1. The checkout contains the research scripts. The installed package supplies the solver and portable verifier.

```sh
python -I -S experiments/discordance/fit.py results/observable
python -m experiments.discordance.simulate --out run/discordance --workers 5
python -I -S experiments/discordance/audit.py run/discordance --workers 5
python -I -S experiments/discordance/summarize.py run/discordance
python -I -S experiments/discordance/exact.py run/discordance
python -I -S experiments/discordance/diagnostics.py run/discordance
python -I -S experiments/discordance/figure.py run/discordance
python -m experiments.discordance.check run/discordance results/observable
python -m experiments.discordance.examples run/discordance run/discordance-examples
python -I -S experiments/acquisition/compare.py results/discordance run/discordance
python -m pytest -q
```
