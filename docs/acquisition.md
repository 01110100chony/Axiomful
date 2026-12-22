# Spend the next 8,192 draws on measurement or calibration?

**The preferred action reversed with the starting allocation.** For the broad synthetic detector at θ = 5% and t = 15%, adding uniform calibration was better when calibration was scarce. Adding main measurements was better when main measurements were scarce. A fresh confirmation met the prespecified five-percentage-point criterion for both directions. Even the better design left 59.81% of replicates inconclusive.

This is a design comparison under equal per-draw cost and stationarity. A calibration draw observes a known prepared state. Recalibrating here adds counts to existing data without altering the response. If the device changes, pooling old and new calibration can be invalid. No physical instrument, timing data from an instrument or external experimental dataset was used.

## Independent confirmation

The first study identified a reversal in an exploratory control. We then fixed a [new protocol](../experiments/acquisition/CONFIRMATION.md) and [second seed](../experiments/acquisition/confirmation.json) before generating 1,600 new paired replicates. This is an independent Monte Carlo sample on the same synthetic model and implementation. The choice of scenario was informed by the first study. There is no pooling between studies.

![Correct decisions by allocation](../results/acquisition/confirmation/decisions.svg)

Each starting design contains 24,576 observations. Each spending option ends with 32,768. Calibration totals are divided equally across four known states. The two routes to 16,384 main and 16,384 calibration observations use the **same** final counts within a replicate.

| Starting main / calibration | No addition | Add 8,192 main | Add 8,192 calibration | Preferred action |
|---|---:|---:|---:|---|
| 16,384 / 8,192 | 93 / 1,600 | 167 / 1,600 | **643 / 1,600** | Calibrate |
| 8,192 / 16,384 | 182 / 1,600 | **643 / 1,600** | 427 / 1,600 | Measure |

Entries are correct threshold decisions. The remaining attempts were inconclusive. For this truth the correct decision is “at or below”. The common balanced result appears twice for readability and counts once in the proof archive.

| Comparison favoring balanced | Wins / losses | Fewer inconclusives, pp | Paired MC SE, pp | Simultaneous 95% interval, pp |
|---|---:|---:|---:|---:|
| Versus 24,576 main / 8,192 calibration | 491 / 15 | 29.75 | 1.19 | [25.76, 33.52] |
| Versus 8,192 main / 24,576 calibration | 315 / 99 | 13.50 | 1.23 | [9.03, 17.88] |
| Versus original starting counts | 550 / 0 | 34.38 | 1.19 | [30.79, 37.70] |
| Versus reversed starting counts | 472 / 11 | 28.81 | 1.17 | [24.95, 32.46] |

All four simultaneous lower endpoints exceeded five points. There were zero false decisions and no failures. Individual replicates can still lose a decision after adding data. The comparison concerns average performance of prespecified final designs. It is not conditional on having seen an inconclusive first result.

The 16,384 / 16,384 allocation was best of **three** final allocations in this confirmation. The study does not locate a continuous optimum. Buying observations of the smaller sample is not established as a general rule. In particular, one calibration total is spread across several response columns.

[Confirmation summary](../results/acquisition/confirmation/summary.csv) · [Contrasts](../results/acquisition/confirmation/contrasts.csv) · [Proof audit](../results/acquisition/confirmation/audit.json) · [Replay](../results/acquisition/confirmation/replay.json)

## Initial fixed-budget study

[Design](../experiments/acquisition/PROTOCOL.md) and [parameters](../experiments/acquisition/protocol.json) were written and hashed locally before the simulation. The confirmation was a later, separately frozen experiment. The digests support change detection and are not third-party timestamps.

Use the same synthetic populations as [the pilot-cost study](study.md). The two-norm response condition numbers were 21.27 for the broad detector, 1.94 for the narrower detector and 1.33 for readout. The original starts with 16,384 main and 8,192 uniformly allocated calibration draws. Use 600 paired replicates for each of two truths per design, including a fourth design with reversed starting totals for the broad response. Generate independent multinomial increments at fixed sizes, sharing the baseline and nested prefixes across arms. There is no pilot, adaptive choice, repeated stopping or access to truth in the inference step.

In addition to the baseline, compare all-measurement, all-calibration, and a 4,096 / 4,096 split. Three cost controls keep the same additional budget but charge 2, 4 or 8 units per calibration. The first three spending arms use equal unit cost. The primary family includes calibration versus measurement and each versus no addition on the original broad detector, for two truths and five margins. Using one certificate at five thresholds creates repeated evaluations, not five independent samples. Margins vary by changing t relative to fixed θ, with the original threshold included on both sides.

### Primary findings

Numbers in the middle columns are inconclusive outcomes out of 600. Positive gain favors calibration over measurement. Intervals cover the family of 30 primary contrasts simultaneously at 95% or higher. The split is descriptive.

| θ | t | Base | Measure | Calibrate | Split | Gain, pp [interval] |
|---:|---:|---:|---:|---:|---:|---|
| 5% | 12% | 600 | 600 | 600 | 600 | 0 [−1.29, 1.29] |
| 5% | 15% | 575 | 548 | 367 | 444 | **30.17 [21.97, 37.51]** |
| 5% | 17.5% | 55 | 18 | 0 | 3 | 3.00 [−0.10, 6.07] |
| 5% | 20% | 0 | 0 | 0 | 0 | 0 [−1.29, 1.29] |
| 5% | 24% | 0 | 0 | 0 | 0 | 0 [−1.29, 1.29] |
| 25% | 18% | 600 | 600 | 600 | 600 | 0 [−1.29, 1.29] |
| 25% | 15% | 600 | 600 | 600 | 600 | 0 [−1.29, 1.29] |
| 25% | 12.5% | 600 | 600 | 600 | 600 | 0 [−1.29, 1.29] |
| 25% | 10% | 600 | 600 | 597 | 599 | 0.50 [−1.27, 2.34] |
| 25% | 6% | 578 | 566 | 471 | 515 | **15.83 [9.18, 22.01]** |

Only the two bold cells meet the spending criterion. Their calibration gains against baseline were 34.67 [27.04, 41.41] and 17.83 [11.43, 23.73] points respectively. A non-preference can reflect saturation in opposite directions. At θ = 5% and t = 20%, all baseline decisions were already correct. At θ = 25% and t = 15%, every design remained inconclusive. There the mean interval width fell from 36.93 points at baseline to 35.93 after measuring and 32.69 after recalibrating. Narrowing the interval did not resolve the decision.

### Cost and design sensitivity

The following intervals are pointwise and exploratory. At θ = 5% and t = 15% in the original broad detector, 8,192 extra main draws left 548 questions unresolved. Alternative calibration costs give the following results.

| Calibration cost / main cost | Extra calibration | Inconclusive / 600 | Gain over measurement, pp [95% interval] |
|---:|---:|---:|---|
| 1 | 8,192 | 367 | 30.17 [21.97, 37.51] (primary simultaneous) |
| 2 | 4,096 | 485 | 10.50 [6.00, 14.84] |
| 4 | 2,048 | 545 | 0.50 [−2.85, 3.84] |
| 8 | 1,024 | 561 | −2.17 [−5.07, 0.79] |

At twice the price a calibration advantage remained visible. Neither the 4× nor the 8× comparison resolved a preference. This discrete grid cannot identify a break-even price. Setup time, drift, device downtime and preparation errors would change the economics.

With the starting sample sizes reversed at equal costs, measuring left 363 inconclusives versus 439 for calibration, a 12.67-point advantage [6.64, 18.52]. This motivated the fresh confirmation. At the original narrow-detector threshold of 8%, calibration gained 10.50 points [6.69, 14.11] for θ = 11%, while both arms resolved every case at θ = 5%. At readout threshold 43%, gains for calibration were 0.83 [−0.75, 2.35] and 2.50 [0.35, 4.54] points for θ = 39% and 47%. No universal preference follows.

[All 280 arm summaries](../results/acquisition/summary.csv) · [360 contrasts including paired widths](../results/acquisition/contrasts.csv) · [Primary decisions](../results/acquisition/primary.csv)

## Statistical and numerical checks

For each pair A, B, let D = 1[A inconclusive] − 1[B inconclusive]. A win for B is D = +1 and a loss is D = −1. Estimate the gain with (wins − losses)/n and its Monte Carlo SE with the sample standard deviation of D divided by √n. The paired width contrast uses the same subtraction order. Gains use the full paired denominator, including ties. Neither interval width nor correct decisions alone determine the preference if failures or wrong decisions occur.

The two discordance counts each have a marginal binomial distribution across independent replicates. Compute Clopper–Pearson intervals for their rates p₊ and p₋ at tail 0.05/(4F), then take [L₊−U₋, U₊−L₋]. The union bound over four tails and F comparisons gives simultaneous coverage of at least 95% without requiring independence between rates or thresholds. F is 30 in the initial primary family, four in the new confirmation, and one for descriptive comparisons. These guarantees are separate for the two families. Endpoints are rounded outward on the 10⁻¹⁰ grid by integer binomial inversion. The five-point criterion is applied before display rounding. Monte Carlo intervals describe repeated simulations. The event-level proofs use their own α = 0.05 in the [original model](mathematics.md).

There were 33,600 initial and 8,000 confirmation certificates. Every one passed the standard-library audit and contained its generating truth. No solver failures or false decisions were observed. Zero observed errors do not imply zero risk. With 600 independent trials and zero errors, the one-sided pointwise 95% upper bound for one cell is about 0.50%, or 0.19% for 1,600. Paired arms and repeated margins must not be counted as independent trials.

### Would more accurate optimization help?

For outer proof [L,U] and two exactly feasible targets a ≤ b, the true LP extrema satisfy L ≤ min ≤ a ≤ b ≤ max ≤ U. Thus (a−L)+(U−b) is an upper bound on remaining width from optimization. Generate the inner points by attempting rounded numerical extrema, interpolating toward a verified interior witness when needed. Only exact integer feasibility authorizes a point. The original proof format is unchanged.

For a strict threshold, **a ≤ t < b proves that both answers are compatible with the same boxes**. In the initial study all 83,679 inconclusive evaluations among 168,000 met this condition. So did all 6,488 inconclusives in the 8,000 confirmation evaluations. No improvement to the LP solver alone can resolve any of those cases on unchanged boxes. Changes in the statistical model or additional data remain possible.

The largest certified width gap was 6.24 × 10⁻⁵ in probability units. A post hoc [numerical diagnostic](../results/acquisition/refinement.csv) tightened primal and dual tolerances to 10⁻⁹ for the 132 intervals above 10⁻⁶, all readout cases. Rechecking the new proofs reduced their maximum gap to 6.19 × 10⁻⁸. The largest change to an outer endpoint was 9.52 × 10⁻⁸ or less. None of 660 decisions changed. The published study uses the original proofs throughout.

## Reproduction and scope

CPython 3.12.10, NumPy 2.3.5, SciPy 1.17.0 and four local processes on Windows produced the study in 147.57 s and confirmation in 62.11 s, excluding the separate audits. Confirmation overlapped other work. Elapsed times are machine and load dependent. No acquisition latency is inferred. [Main replay](../results/acquisition/replay.json) and [confirmation replay](../results/acquisition/confirmation/replay.json) matched every decompressed proof record, including both inner witnesses. These replays add no independent statistical evidence.

Each gzip JSON Lines stream stores a cell ordered by replicate then arm. Its proof object is a portable AXIOM certificate, accompanied by exact limits and two feasible matrices. The isolated audit validates cell identity, budgets, shared prefixes, all bounds and feasibility, then writes per-cell CSV streams with exact outer and inner endpoints. The standard-library summaries use those rational values for every comparison. The four confirmation contrasts use a single common balanced outcome. Protocol digests and stream hashes detect changes but cannot establish experimental provenance.

**Next question.** At θ = 25% and t = 15%, how much of the unresolved region is caused by finite sample size versus conservatism of the box construction? Prespecify a budget ladder and compare with a separately validated joint confidence region under the same generative model. Use fixed final designs or justify time-uniform coverage before introducing adaptive stopping. The truth is unknown in a real analysis, so these results alone cannot authorize a data-dependent acquisition policy.
