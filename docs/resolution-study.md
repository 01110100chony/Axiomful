# Does forecasting a decision improve acquisition?

**The new rule recovered the loss at four times the calibration price under weighted protection.** It passed all six prespecified criteria. In the three primary settings the same actions could be chosen from starting sizes and prices alone. The experiment gives no evidence of added value from sample frequencies in those settings. The rule remains experimental. The CLI defaults are unchanged.

[Method and assumptions](resolution-method.md) · [Protocol](../experiments/resolution/PROTOCOL.md) · [Design and seed](../experiments/resolution/protocol.json) · [All results](../results/resolution) · [Qualification](../results/resolution/criteria.json)

## Primary results

We simulated a four-state detector with Gaussian response weights of scale 1.05 on bin indices, normalized within each column. The true probabilities were (0.50, 0.30, 0.15, 0.05). The question was whether the last component exceeded 0.15. Original and 4× started with 16,384 main draws and 8,192 calibration draws, equally distributed across the four columns. Reversed swapped the two totals. The additional budget was 8,192. At unit price both actions bought 8,192 observations. At price four the calibration action bought 2,048. In all three primary settings **the two possible bills were equal**.

Each setting had 400 new paired trials. The adaptive policies shared the same initial interval and weighted error protection. The branch with smaller prior investment received 0.049 and the other received 0.001. The fixed choices used the full 0.05 on a single precommitted analysis. The pilot control planned on a disjoint 1/16 sample, then discarded it and used the full 0.05 on the remaining observations plus its chosen block.

| Setting | New action on all 400 | New decisions | Sensitivity | Cost balance | Fixed measure | Fixed calibrate | Pilot |
|---|---|---:|---:|---:|---:|---:|---:|
| 4× price | Measure | 46 | 0 | 46 | 46 | 41 | 29 |
| Original | Calibrate | 151 | 151 | 151 | 35 | 154 | 130 |
| Reversed | Measure | 143 | 143 | 143 | 144 | 113 | 126 |

All entries are correct decisions. No baseline stopped in these settings. The full-alpha fixed comparator specified in the protocol was measurement for 4× and reversed, calibration for original. At 4× the sensitivity rule chose calibration 317 times. Its 83 measurement choices missed all 46 trials resolved by protected measurement. None of the protected calibration outcomes resolved. The new policy recovered 11.50 percentage points against sensitivity, with paired Monte Carlo SE 1.60 points and simultaneous interval [5.86, 16.76] points. The lower endpoint clears the required five points. Comparing the two policies changes the scoring mechanism, including how it handles terminal confidence levels. The study cannot attribute the gain to one component of that change.

![Six prespecified paired gains with simultaneous intervals and required margins](../results/resolution/primary.svg)

Each other requirement was a simultaneous lower endpoint strictly above −5 percentage points. Relative to the designated fixed choice, the new policy had zero net gain at 4×, lost three decisions in original and one in reversed. The interpretation is noninferiority within the chosen margin in these populations. Claims of superior performance over fixed acquisition or of equivalent operating characteristics would exceed the data.

For each contrast we used D = comparator inconclusive indicator − candidate inconclusive indicator. The estimated gain is mean(D), with Monte Carlo SE equal to the sample standard deviation divided by √400. We bounded Pr(D=1) and Pr(D=−1) separately by Clopper–Pearson inversion with tail 0.05/(4F). Subtraction of opposite endpoints and a union bound give simultaneous coverage of at least 95% for the family of F=6. Exact rational comparisons on an outward 10⁻¹⁰ grid determined passage. Displayed percentages are rounded to the nearest 0.01 point. The other comparisons use F=1 and are exploratory. The reported family concerns Monte Carlo uncertainty, separate from the scientific interval within each trial.

[All paired contrasts, discordances and SEs](../results/resolution/contrasts.csv) · [Actions, costs, widths, coverage and missed decisions](../results/resolution/summary.csv)

## What changes when the prices of the blocks differ?

Three symmetric-protection settings capped total calibration spending at 4,096. Measurement still cost 8,192. The ablation maximized predicted probability with the same forecasts and tie rules. We excluded initial stops from both efficiency numerators and denominators. Each rate is 8,192 times the sum of correct continuation decisions divided by the sum of actual additional spending. Positive differences favor dividing the forecasts by price.

| Setting | Pending | Actions changed | Correct decisions, probability → per cost | Spend saved | Rate, probability → per cost | Rate difference ± paired SE |
|---|---:|---:|---:|---:|---:|---:|
| Broad detector | 389 | 0 | 35 → 35 | 0 | 0.1799 → 0.1799 | 0.0000 ± 0.0000 |
| Narrow detector | 348 | 20 | 81 → 81 | 81,920 | 0.4060 → 0.4274 | +0.0214 ± 0.0048 |
| Readout | 183 | 59 | 105 → 87 | 241,664 | 0.5738 → 0.5668 | −0.0070 ± 0.0265 |

The totals saved are over the 400 trials per setting. The narrow case saved resources without losing any observed decision. Fixed full-alpha calibration nevertheless resolved 216 of 400, versus 133 for the candidate including its 52 initial stops. In readout the candidate lost 20 resolutions and gained two on the paired trials. Its total resolution rate fell by 4.50 points, with pointwise interval [−7.98, −0.85]. Efficiency was also lower in the sample, with substantial uncertainty around its difference. Choosing by a local ratio can sacrifice answers even when it saves resources.

For policy j define rⱼ = ΣYⱼ/ΣCⱼ on paired continuations with correct-decision indicator Y and spend C. Compute each trial's influence value 8192(Yⱼ−rⱼCⱼ)/mean(Cⱼ). The SE is the sample standard deviation of the within-trial differences of influence values divided by the square root of the paired count. Zero empirical SE in a cell with no discordance cannot rule out population differences. [Efficiency data](../results/resolution/efficiency.csv)

## Do the forecasts match the outcomes?

We scored both potential continuations on every pending baseline, regardless of which action was chosen. Resolution means either decisive sign. The Brier score is the mean squared error of a forecast against the binary resolution event. The reference is the resolution fraction among all other pending trials of the same setting and action. It uses evaluation outcomes and cannot be deployed as a planning rule.

| Setting and action | Mean forecast | Observed | Brier | Reference |
|---|---:|---:|---:|---:|
| 4× measure | 13.71% | 11.50% | 0.0527 | 0.1023 |
| Original calibrate | 42.75% | 37.75% | 0.1364 | 0.2362 |
| Reversed measure | 42.98% | 35.75% | 0.1481 | 0.2308 |
| Capped readout measure | 45.12% | 57.38% | 0.1614 | 0.2473 |

Lower Brier scores can coexist with biased probabilities. Reversed measurement overpredicted by 7.23 points (SE 1.89). Capped readout measurement underpredicted by 12.25 points (SE 2.84). Where no event occurred, the reference can have zero empirical loss. No calibration claim follows. The ten probability bins are left-closed with 1 included in the last bin. Empty bins and undefined efficiencies stay blank.

[Forecasts, both actions and uncertainties](../results/resolution/forecasts.csv) · [Calibration bins](../results/resolution/bins.csv)

## Controls, failure modes and scope

- The pilot-only control spent 1/16 of each initial stream before choosing, with a proportionally scaled menu for scoring. The main and calibration portions of the pilot were excluded from that control's terminal proof. Only two pilots were decisive, both in the easy setting. Both triggered the prespecified balance fallback and no pilot verdict. There were no pilot solve failures. The comparison combines selection, discard and protection differences.
- With symmetric protection at 4×, the candidate resolved 16 of 400 including seven initial stops. Sensitivity resolved 18. Fixed calibration resolved 45. This independent cell used another random stream, so it cannot give a paired effect of switching protection from weighted to symmetric.
- With truth 0.25 and threshold 0.06 the candidate resolved 89 above the threshold. At truth equal to the threshold it spent the full budget 400 times without a decision. The easy control stopped all 400 times, with zero additional expense. The present rule has no way to decline a low-value continuation at an unresolved baseline.
- Across the ten cells there were 687 initial stops and 3,313 pending plans. The audit checked 28,000 LP enclosures on simulated counts, including pilots and counterfactuals, plus 6,626 hypothetical projections. All 28,000 outcomes from seven policies covered the generating value. No incorrect decision, missing pair or failed solve was observed. The policies share data. The 28,000 outcomes are dependent and cannot be treated as independent replications. Even zero errors in 400 independent trials permit an exact one-sided 95% upper bound of 1−0.05^(1/400), about 0.75%.
- Evidence is synthetic under a stationary response. No detector or QPU has been validated. For the next experiment, hold sizes, prices and protection fixed while varying the true response and threshold distance across independent populations. Compare against the cheaper-to-compute balance rule and an independently chosen fixed action. Test whether frequencies add value when neither branch has a strong design advantage. Use fresh streams and prespecified criteria.

## Reproduction

From the repository root, after [installation](../README.md#recompute-from-counts), check the archived records and regenerate the derived tables and figure using Python alone.

```sh
python -I -S experiments/resolution/audit.py results/resolution
python -I -S experiments/resolution/summarize.py results/resolution
python -I -S experiments/resolution/figure.py results/resolution
```

To run a fresh copy, choose an unused output path and compare the decompressed scientific records.

```sh
python -m experiments.resolution.simulate --out run/resolution-new
python -I -S experiments/acquisition/compare.py results/resolution run/resolution-new
```

The [first simulation](../results/resolution/environment.json) took 177.23 seconds on Windows with four workers, CPython 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. The [second simulation](../results/resolution/replay.json) took 177.25 seconds and reproduced all 4,000 records byte for byte after decompression. It adds no independent observations. The [audit](../results/resolution/audit.json) records SHA-256 for the frozen protocol, each proof stream and each derived outcome stream. These local timings include counterfactuals and compression. They do not measure instrument latency.
