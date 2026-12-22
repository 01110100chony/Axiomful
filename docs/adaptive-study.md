# Can AXIOM decide what to acquire next?

**It can select and certify one action using only baseline counts. Neither policy passed all the prespecified performance criteria for replacing a fixed design.** In the two primary settings, the symmetric selector chose exactly the same actions as a rule based only on the initial sample sizes, costs and the same early-stop check. The weighted follow-up recovered most of the lost power at equal costs, but performed poorly in the high-cost control.

These results concern synthetic stationary multinomial models and the exact hypotheses below. There is no real-device validation. A successful audit establishes the arithmetic, feasibility and policy trace. It does not establish that the policy is good for a new experiment.

## Initial study

Before simulating, we stored the [protocol](../experiments/adaptive/PROTOCOL.md) and [configuration](../experiments/adaptive/protocol.json), then recorded their hashes in the run metadata. These are local records without a third-party timestamp. We used a new seed, 12 independent streams and 500 paired replicates per setting. The [model and population definitions](acquisition.md) carry over from the previous study. Main samples cost one unit. Calibration costs one except in the expensive setting, where it costs four. Each continuation has a budget of 8,192 units. Each replicate produces a single autonomous decision and counterfactual fixed alternatives with shared prefixes.

The symmetric policy uses α = 0.05 for the full procedure, with 0.025 per terminal option. Its initial protected proof may settle the question immediately. Otherwise the [selector](adaptive-method.md) estimates the sensitivity of the nearer endpoint to more main or calibration data. The plan is fixed before either extension is drawn. Truth enters only simulation and evaluation. The other action is evaluated offline for paired comparison. No policy observes the outcomes of both continuations before choosing.

### Primary results

Both settings use the broad detector, true target probability 0.05 and threshold 0.15. The original design has 16,384 main observations and 8,192 calibration observations. Reverse swaps the totals. The fixed arms use full α at one predetermined final sample size and always pay 8,192. Protected balance uses the same simultaneous error control and early stop as the autonomous rule, then invests in the stream with lower existing cost.

| Starting design | Stop / measure / calibrate | Adaptive inconclusives | Fixed measure | Fixed calibrate | Protected balance | Mean extra spend |
|---|---:|---:|---:|---:|---:|---:|
| Original | 16 / 0 / 484 | 395 | 440 | 311 | 395 | 7,929.86 |
| Reverse | 25 / 475 / 0 | 394 | 315 | 367 | 394 | 7,782.40 |

All decision counts use denominator 500. Positive gain below means fewer inconclusives for the autonomous policy. Intervals are simultaneous over the six comparisons.

| Setting | Comparator | Wins / losses | Gain in percentage points | 95% interval |
|---|---|---:|---:|---:|
| Original | Fixed measurement | 58 / 13 | +9.00 | [2.51, 15.24] |
| Original | Fixed calibration | 0 / 84 | −16.80 | [−22.07, −11.09] |
| Original | Protected balance | 0 / 0 | 0 | [−1.23, 1.23] |
| Reverse | Fixed measurement | 0 / 79 | −15.80 | [−20.97, −10.22] |
| Reverse | Fixed calibration | 27 / 54 | −5.40 | [−12.41, 1.75] |
| Reverse | Protected balance | 0 / 0 | 0 | [−1.23, 1.23] |

The [initial criteria](../results/adaptive/criteria.json) required lower bounds above +5 points versus the previously worse fixed arm and above −5 against the previously better arm in both settings. Neither setting passed. The separate requirement for added value over protected balance also failed. In these settings, the protected version of the better fixed action reproduced the adaptive results exactly. The extra inconclusives therefore come from the protection and stopping procedure here, not from picking the opposite stream.

The mean interval width in the original design went from 15.20 percentage points for fixed calibration to 15.56 for the autonomous rule. A small width change affected many decisions close to the threshold. In the original setting 74 continuations resolved only with the chosen protected action and four only with the alternative. In reverse the corresponding counts were 52 and 19. A counterfactual success is not an available decision rule.

### Stress tests

| Cell | θ / t | Stop | Measure | Calibrate | Adaptive inconclusive | Fixed M / C inconclusive |
|---|---|---:|---:|---:|---:|---:|
| Broad, saturated | .25 / .15 | 0 | 0 | 500 | 500 | 500 / 500 |
| Broad, upper side | .25 / .06 | 6 | 0 | 494 | 457 | 477 / 415 |
| Broad, calibration 4× | .05 / .15 | 4 | 9 | 487 | 486 | 452 / 445 |
| Narrow | .11 / .085 | 55 | 0 | 445 | 212 | 294 / 140 |
| Readout | .47 / .44 | 110 | 0 | 390 | 196 | 232 / 142 |
| Equal totals, broad | .05 / .15 | 31 | 0 | 469 | 377 | 345 / 303 |
| Equal totals, narrow | .11 / .085 | 93 | 407 | 0 | 259 | 172 / 166 |
| Equal totals, readout | .39 / .42 | 238 | 262 | 0 | 134 | 80 / 108 |
| Narrow, exact null boundary | .08 / .08 | 0 | 0 | 500 | 500 | 500 / 500 |
| Easy readout | .39 / .45 | 500 | 0 | 0 | 0 | 0 / 0 |

The equal-total controls start with 12,288 draws of each kind. At the same totals the selector favored calibration for broad and measurement for narrow and readout. For equal broad the gain over protected balance was 7.20 points [1.73, 12.54], pointwise and exploratory. It still trailed both full-α fixed arms. At the exact boundary there were no false positive decisions, but every attempt remained unresolved. In the saturated case the full block was spent without resolving any case. The fallback rule was triggered 323 times in saturated and 320 times in upper. The easy cell saved the entire extra budget. These cells have different difficulty, so the number of stops across them is not a forecast of real-world savings.

[All choices](../results/adaptive/choices.csv) · [Policy summaries](../results/adaptive/summary.csv) · [Paired contrasts and MC errors](../results/adaptive/contrasts.csv) · [Audit](../results/adaptive/audit.json)

## Fresh weighted follow-up

The first study motivated a separate [frozen plan](../experiments/adaptive/WEIGHTED.md) and [seed](../experiments/adaptive/weighted.json). This is a targeted follow-up, not a new primary endpoint for the first study. It uses 800 independent pairs per setting. Both selectors were locked before any continuation. No runs are pooled. In designs with at least a 2:1 cost imbalance the weighted policy reserves 98% of α for the extension of the less funded stream and 2% for the other. This is fixed before seeing cell frequencies. An early decision needs the stricter 2% share.

| Setting | Weighted stop / M / C | Weighted inconclusive | Symmetric | Fixed M | Fixed C |
|---|---:|---:|---:|---:|---:|
| Original | 0 / 0 / 800 | 504 | 621 | 722 | 498 |
| Reverse | 1 / 799 / 0 | 486 | 595 | 480 | 576 |
| Calibration 4× | 0 / 169 / 631 | 799 | 750 | 694 | 699 |

| Setting | Comparator | Gain in percentage points | Simultaneous 95% interval | Required lower bound |
|---|---|---:|---:|---:|
| Original | Symmetric | +14.63 | [10.48, 18.52] | > 5 |
| Original | Fixed measurement | +27.25 | [20.93, 33.15] | > 5 |
| Original | Fixed calibration | −0.75 | [−2.11, 0.61] | > −5 |
| Reverse | Symmetric | +13.63 | [9.43, 17.56] | > 5 |
| Reverse | Fixed measurement | −0.75 | [−2.11, 0.61] | > −5 |
| Reverse | Fixed calibration | +11.25 | [4.77, 17.55] | > 5 |

**Five of six conditions passed.** The last lower bound, 4.7740446 percentage points, failed the strict five-point requirement. The policy remained within the prespecified noninferiority margin relative to the better fixed option in both equal-cost settings. That is not superiority. It also stopped less often than the symmetric rule. This follow-up tests the error allocation and resulting actions together, not the separate effect of each change.

With 4× calibration price, the weighted rule resolved just one case. The design prior favored measuring, while the sensitivity score often chose calibration with only 0.001 available error. The heuristic ignores the difference in final confidence levels. This mismatch is one plausible explanation for the poor result. The loss relative to fixed measurement was 13.13 points [10.02, 16.04] in the exploratory comparison. Do not enable weighting as a general remedy. The CLI keeps symmetric protection by default and labels the selector experimental.

[Follow-up counts](../results/adaptive/weighted/summary.csv) · [Contrasts](../results/adaptive/weighted/contrasts.csv) · [Exact criteria and audit](../results/adaptive/weighted/audit.json)

## Inference, validation and limits

For each comparison define D as the comparator inconclusive indicator minus the candidate indicator. Report the mean difference and sample SD divided by √n. Bound the probabilities of D = +1 and D = −1 separately by exact Clopper–Pearson inversion with tail 0.05/(4F), subtract opposite endpoints and round outward on the 10⁻¹⁰ grid before comparison. The union bound covers all F contrasts simultaneously. F = 6 for each study's own primary family and F = 1 elsewhere. No combined family guarantee is claimed. The five-point criteria use unrounded rational comparisons. These are simulation uncertainty intervals, distinct from each event-level confidence interval. An inconclusive report is neither a failure nor a false decision. Only complete pairs enter comparisons, and failed or wrong decisions preclude qualification.

In 6,000 initial paired replicates and 2,400 new follow-up replicates, every reported policy outcome covered the generating value. No incorrect decisions or failed solves were observed. Neither zero risk nor general effectiveness follows. In one 500-replicate cell, even zero errors allow a one-sided 95% binomial upper bound near 0.60%. Dependence within pairs precludes treating all certificates as independent experiments.

The isolated checker validated 36,000 initial and 14,319 follow-up prefix or fixed proofs, including simulated counterfactuals. It recomputed the actions, exact bounds, sizes, costs and decisions using standard Python. Each initial gzip JSON Lines record contains the baseline, frozen plan, both new blocks, fixed baseline and both fixed and protected endings. Follow-up records contain both planned procedures and both fixed proofs. The compressed CSV streams contain the reconstructed policy outcomes. [Initial replay](../results/adaptive/replay.json) and [weighted replay](../results/adaptive/weighted/replay.json) compare SHA-256 over each complete decompressed stream. Replays use the same seeds and do not add evidence. The first runs took 175.90 s and 99.14 s respectively on Windows with CPython 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. These are local simulation times under concurrent load, not acquisition latency.

**Next hypothesis.** Compare one fixed acquisition design selected from prior independent calibration records against a small, disjoint planning sample and a selector that explicitly accounts for the branch-specific confidence level. Measure decisions per unit spent under unequal costs. Use new data and a separate guarantee before adding repeated looks. The current selector should not be used to claim that observing frequencies always improves an acquisition plan.
