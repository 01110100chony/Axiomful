# AXIOM 0.18 · Is AXIOM simulating the wrong futures?

**Yes, in a specific sense on this synthetic population.** The current model allows much more uncertainty about the response than exists in the generator. Giving a model the list of possible responses reduced residual prediction error and improved the expected choice of acquisition. Changing only the prior on physical compositions produced no detectable improvement. Retain the public triage rule. The winning controls rely on information that may be unavailable on real instruments.

[Prospective specification](../experiments/misspecification/PROTOCOL.md) · [Methods and reproduction](misspecification-method.md) · [Results](../results/misspecification/summary.json) · [Examples](../examples/misspecification/index.json)

![Forecast errors and gains](../results/misspecification/effects.svg)

## Study population and target

Of 3,000 new independent synthetic subjects, 1,221 stopped at the baseline and 1,779 needed a further acquisition. The unchanged risk screen from 0.17 selected 584 of the pending cases. **The denominator for every primary contrast is 584.** Each subject had one initial plan and one first pair of potential increments. For eligible subjects we simulated an additional 1,024 independent pairs conditional on the same hidden population and baseline. These 598,016 pairs improve estimates of what each action would do for that subject. They do not increase the number of independent subjects.

The forecast target is the expected difference between success of the rejected action and success of triage. Success requires a correct decisive threshold answer. Only a positive forecast in the first 256-world bank switches the research choice. No external outcomes, latent truth or later banks were used to choose. The current and flat models share worlds. The two design-informed controls have separate streams. We match the number of worlds and physical acquisition budgets. CPU costs can differ.

## Which assumptions matter?

A second independent bank estimates simulation variance. A cross-product using both forecasts and a correction for the finite set of external repeats estimates residual squared error against fixed-subject advantage. Lower is better. The last column is the corrected single-bank squared error of forecasting a triage loss, a separate binary event.

| Predictor | Simulation variance | Residual error | Single-bank gain error | Loss probability error |
|---|---:|---:|---:|---:|
| Raw proxy | 0 | 0.159044 | 0.159044 | 0.038537 |
| Current | 0.001564 | 0.158037 | 0.159139 | 0.038699 |
| Uniform physical composition | 0.001565 | 0.158125 | 0.159301 | 0.038756 |
| Known response catalogue | 0.001306 | 0.085177 | 0.087780 | 0.021463 |
| Full synthetic design | 0.001305 | 0.079931 | 0.080773 | 0.019236 |

Single-bank error and the sum of the first two columns agree in expectation. The finite-sample estimators differ. The mean within-subject variance of one external paired outcome was 0.256535. This experimental noise is distinct from both columns. Even if the true conditional law were available, a baseline generally leaves uncertainty about the underlying subject.

### Five prespecified residual contrasts

Differences are on the squared advantage scale. The ten intervals in this report are approximate simultaneous 95% intervals across both tables of contrasts, using Bonferroni-adjusted paired Student limits on subjects. Endpoints are rounded outwards.

| Contrast | Difference | Interval |
|---|---:|---:|
| Raw minus current | +0.001007 | [−0.001590, +0.003603] |
| Uniform composition minus current | +0.000088 | [−0.000126, +0.000303] |
| Catalogue minus current | −0.072860 | [−0.093130, −0.052591] |
| Full design minus current | −0.078106 | [−0.100158, −0.056053] |
| Full design minus catalogue | −0.005245 | [−0.010573, +0.000083] |

The full design reduced estimated residual error by about 49.4% relative to current. The primary test for a recoverable component passed. The catalogue alone accounts for most of the point difference along this sequence of models. The interval for the additional composition information includes zero. This experiment cannot establish equivalence or separate all possible interactions. Flat reweighting retained at least 99.47% of nominal effective sample size in every bank. Its near-null result does not establish that all composition priors are unhelpful.

**Why the catalogue helped.** A [post hoc check](../results/misspecification/identification.json) ranked all 96 candidate responses using only calibration likelihood. The highest-ranked response matched the sampled matrix and row order in all 584 cases. Each top posterior probability exceeded 99% under that finite catalogue. This identifies the main limitation of the benchmark. It effectively supplies a near-perfect response reference to the informed controls. The public solver continues to use finite calibration bounds, and only the internal predictions receive this information. No evidence here establishes that the same improvement is possible on an unknown detector.

## Do better forecasts improve decisions?

A positive gain means more correct decisive results per 100 eligible subjects, estimated using the separate repeat samples. The denominator includes subjects where the candidate kept triage. Switch counts use only bank zero. The final row compares the two candidate policies directly.

| Contrast | Choices differing | Gain (pp) | Interval (pp) |
|---|---:|---:|---:|
| Current vs triage | 55 | +0.124 | [−1.113, +1.360] |
| Uniform composition vs triage | 58 | +0.127 | [−1.125, +1.378] |
| Catalogue vs triage | 200 | +7.097 | [+4.563, +9.630] |
| Full design vs triage | 194 | +7.413 | [+4.953, +9.873] |
| Full design vs current | 201 | +7.289 | [+4.734, +9.844] |

Both informed controls cleared the research threshold of a lower gain above one percentage point. The current model and flat prior did not. Gains for the full design were positive in each of four response families and each budget considered separately. These breakdowns are descriptive. The three budget estimates in ascending order were +9.60, +6.38 and +5.35 points. No budget-specific rule was fitted.

In the [helped example](../examples/misspecification/helped-plan.json), triage requested measuring. Current predicted −3.13 points for switching to calibration and the catalogue predicted +41.41. Repeated external pairs estimated +56.05. In the [hurt example](../examples/misspecification/hurt-plan.json) the full model predicted +1.56 while repeats estimated −21.00. These examples were chosen after scoring. The hurt and composition entries illustrate two properties of the same subject. Each released certificate follows the original public request.

## What more computing buys

The prespecified subset contained 60 eligible subjects. Each had two additional independent forecasts with 8,192 worlds each. Within this subset, changing the number of simulated worlds by a factor of 32 had a large effect on Monte Carlo noise.

| Law | Variance at 256 | Variance at 8,192 | Residual at 256 | Residual at 8,192 |
|---|---:|---:|---:|---:|
| Current | 0.001880 | 0.000040 | 0.154823 | 0.155154 |
| Uniform composition | 0.001875 | 0.000041 | 0.155087 | 0.155340 |
| Catalogue | 0.001114 | 0.000064 | 0.087850 | 0.087528 |
| Full design | 0.001588 | 0.000041 | 0.088121 | 0.085773 |

For current, independent banks disagreed on 9 of 60 actions at 256 and 1 of 60 at 8,192. Its larger first reference bank retained triage on all 60. More computation stabilized this model without closing its forecast gap. The high-count estimates are finite Monte Carlo references, not exact solutions.

## Certified first pairs and reproducibility

The table below uses one certified outcome per subject and arm, including common stops. These counts are separate from the repeat-based primary analysis. Every arm covered the truth on all 3,000 subjects and made zero false threshold declarations. No universal coverage claim follows from those empirical rates.

| Policy | Correct | Inconclusive | Mean width | Helped / hurt vs triage |
|---|---:|---:|---:|---:|
| Triage | 1,917 | 1,083 | 0.135058 | 0 / 0 |
| Current | 1,924 | 1,076 | 0.135070 | 14 / 7 |
| Uniform composition | 1,923 | 1,077 | 0.135070 | 14 / 8 |
| Catalogue | 1,961 | 1,039 | 0.135178 | 70 / 26 |
| Full design | 1,962 | 1,038 | 0.135164 | 66 / 21 |
| Always measure if pending | 1,851 | 1,149 | 0.135904 | 63 / 129 |
| Always recalibrate if pending | 1,868 | 1,132 | 0.135382 | 59 / 108 |

- The [isolated audit](../results/misspecification/audit.json) verified 3,000 baseline, 3,558 projected and 3,558 terminal certificates, with zero failures. The [second run](../results/misspecification/reproduction.json) regenerated all 3,000 uncompressed records identically. Concurrent runs took 206.73 seconds with four workers and 250.92 seconds with three.
- The [independent check](../results/misspecification/crosscheck.json) replayed every external pair. Fast classification matched all 3,558 pending first-pair endpoints. The 40 prespecified repeat endpoint checks also matched the full solver and verifier. Remaining repeat outcomes and internal worlds use numerical quantile tables and integer classification without individual portable proofs. The maximum discrepancy in interval checks, including the critical value, was below 2×10⁻¹³.
- The experiment retained 3,846,144 distinct simulated world draws across the three samplers. Flat reuses current draws. No bank exhausted its proposal budget. No simulated region was empty. The within-bank dependence of the two actions is deliberate.
- All 533 tests passed with warnings treated as errors. The installed wheel reproduced the precision example. The standalone verifier checked every released example. The catalogue test independently summed all 8,822,592 candidate weights on a permuted historical baseline.

## Next experiment

Estimate response structure from earlier independent calibrations. Freeze a model using only training families. Compare it against current and the informed reference on unseen response matrices, including controlled drift away from the training catalogue. Measure both forecast error and the cost of an incorrect switch. Retain public triage whenever the response model lacks out-of-sample support. The present experiment gives no deployment justification for treating a learned catalogue as exact.
