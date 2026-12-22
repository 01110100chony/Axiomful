# AXIOM 0.17 · Does simulating the next block improve triage?

**Retain triage.** More internal worlds made the empirical choice more reproducible, but 256 worlds produced exactly as many additional successes as losses. Requiring stronger internal evidence changed only six choices and lost one correct decision on balance. The simultaneous upper bound for this guarded rule was below the prespecified one percentage point improvement over triage.

[Design frozen before test](../experiments/futures/PROTOCOL.md) · [Mathematics and commands](futures-method.md) · [Results](../results/futures/summary.json) · [Examples](../examples/futures/index.json)

![Paired effects and stability](../results/futures/effects.svg)

## What was tested

One new block, two possible acquisitions. We sampled 4,800 independent synthetic subjects across four response families, two baseline allocations, three budgets and three prices, varying the non-target composition, row order and side of 0.25. Every baseline used 20,480 observations. The 1,958 conclusive baselines stopped in every arm. Triage chose a measurement for 1,589 and a recalibration for 1,253 of the 2,842 pending cases.

A fixed risk threshold of 0.08 selected 948 pending baselines for internal simulation. It captured 166 of the 194 pending cases in which only the rejected action succeeded. Within that gate, there were also 213 cases in which only triage succeeded, 308 in which both succeeded and 261 in which neither succeeded. A forecast of an avoidable loss must be weighed against the risk of losing an existing win.

For each eligible subject, draw latent populations compatible with the observed counts under the truncated Dirichlet model. Simulate the next block under both actions in each world. Use the first bank to make decisions. An independent bank is diagnostic only. External samples use separate random streams and the original hidden population. Every comparison below uses the same first external pair for the subject. Abstention preserves the original request.

## Prespecified decision contrasts

Gain is the difference in correct decisive answers per 100 pending subjects. Intervals have at least 95% simultaneous coverage across the family of twelve under the design. Bounds in this table are rounded outward. “Helped” means the candidate alone succeeded. “Hurt” means only the comparator succeeded.

| Candidate vs comparator | Helped | Hurt | Gain (pp) | Simultaneous interval (pp) |
|---|---:|---:|---:|---:|
| Guarded vs triage | 1 | 2 | −0.035 | [−0.457, +0.440] |
| Guarded vs 32 | 40 | 39 | +0.035 | [−1.295, +1.384] |
| Guarded vs 256 | 16 | 17 | −0.035 | [−1.047, +0.954] |
| Guarded vs always measure | 150 | 97 | +1.865 | [+0.110, +4.194] |
| Guarded vs always recalibrate | 171 | 98 | +2.569 | [+0.643, +5.039] |
| 32 vs triage | 40 | 42 | −0.070 | [−1.447, +1.268] |
| 256 vs triage | 18 | 18 | 0.000 | [−1.029, +1.029] |

The primary rule inherits triage on 2,836 of 2,842 cases. Its advantage over the two fixed actions cannot be attributed to simulation. Against triage, three discordances leave the conditional direction poorly determined. The small change rate limits the population gain. Under the tested design, the guarded rule missed the adoption threshold. For both unguarded rules the intervals still admit gains above one point.

Among the 948 eligible subjects, the paired contrasts against triage were −0.211 pp [−4.286, +3.757] for 32, 0.000 pp [−3.059, +3.059] for 256 and −0.105 pp [−1.365, +1.314] for guarded. These wider limits matter if the intended use is restricted to difficult cases.

## Two sources of instability

Holding the baseline fixed and changing only the internal bank changed the 32-world choice on 257/948 cases (27.1%, simultaneous interval 22.78% to 31.76%) and the 256-world choice on 130/948 (13.7%, 10.48% to 17.46%). The first bank proposed 191 and 95 switches respectively. Of the 95, just 26 recurred. Of six guarded switches, one recurred. The two simultaneous intervals measure each rate separately. The study did not register a test of their difference.

Holding the forecast fixed and drawing a second external pair gave net changes of 0, −6 and −1 correct decisions versus triage for 32, 256 and guarded. Among 166 first-pair losses inside the gate, 63 recurred, 82 became ties and 21 reversed. A realized missed opportunity is a noisy label for the better action.

An [exploratory decomposition](../results/futures/diagnostics.json) on the 947 complete pairs of banks estimates the root mean squared simulation noise of the predicted gain by the square root of half the mean squared difference between banks. It fell from 10.61 to 3.66 percentage points. Even in the 26 cases where both 256-world banks recommended a switch, the mean predicted gain of 2.82 points accompanied net external counts of −2 and −8. This small selected subset cannot establish a systematic bias. Using bank agreement as a new rule would require a fresh study.

### One forecast that reversed

The [override example](../examples/futures/override-plan.json) was selected after scoring to illustrate a failure. Triage requested calibration. In the first bank, measurement alone succeeded in 31 worlds and calibration alone in 16. Both succeeded in 206 and neither in three. The resulting predicted gain of 5.86 points passed the guard, yet the independent bank favored calibration. In the first external pair only calibration resolved the question. Its verified interval was [0.259478, 0.388260] rounded outward, strictly above 0.25. In the repeat pair both actions resolved it. The released certificate follows the binding calibration request.

## Forecasting losses

Descriptive diagnostics inside the gate. The first external loss rate was 17.51%. Lower Brier loss is better. Rank AUC awards half credit for ties.

| Predictor | Mean forecast | Brier loss | AUC | Brier loss on repeat |
|---|---:|---:|---:|---:|
| Raw independence proxy | 15.43% | 0.141163 | 0.628 | 0.134597 |
| 32 worlds | 15.51% | 0.146518 | 0.555 | 0.138475 |
| 256 worlds | 15.55% | 0.142311 | 0.607 | 0.135330 |

Relative to the raw proxy, paired Brier changes were +0.00536 (descriptive SE 0.00154) and +0.00115 (SE 0.00055). The 256-world forecast improved on the smaller simulation but showed no empirical advantage over the proxy. The threshold used to enter this analysis depends on the proxy. These scores do not estimate performance outside the gate. Exploratory net gains of the 256-world rule by increasing budget were +1, +6 and −7 cases. No budget-specific policy follows from these counts.

## Physical and computational costs

Every pending action uses its entire assigned budget. Calibration purchases B/p observations, balanced over four columns. No simulated observation enters an inference sample. All six policies covered the truth on all 4,800 first-pair intervals, with zero observed false declarations. This empirical result does not imply perfect population coverage.

| Policy | Correct | Inconclusive | Mean width |
|---|---:|---:|---:|
| Triage | 3,068 | 1,732 | 0.135959 |
| 32 worlds | 3,066 | 1,734 | 0.136001 |
| 256 worlds | 3,068 | 1,732 | 0.135959 |
| Guarded | 3,067 | 1,733 | 0.135958 |
| Always measure if pending | 3,014 | 1,786 | 0.136726 |
| Always recalibrate if pending | 2,994 | 1,806 | 0.136330 |

The [historical pilot](../experiments/futures/pilot.json) measured medians over 48 eligible plans on this machine. Baseline planning took 95.63 ms, the incremental proxy 0.0021 ms, an independent 32-world forecast 1.52 ms and one 256-world forecast 5.30 ms. These measurements exclude one-time build and table setup. The [first simulation](../results/futures/environment.json) took 320.72 seconds with five workers while a second execution ran concurrently. Neither time is a portable speed guarantee.

Across both banks, 554,496 proposals yielded 485,120 retained worlds and 970,240 hypothetical branch evaluations, with zero empty hypothetical regions. Every primary bank reached its target. One diagnostic bank exhausted the 4,096 proposal cap and retained triage as prescribed. It remains in the stability denominator. There were no failed external proofs.

## Validation and limits

- The [isolated audit](../results/futures/audit.json) verified 4,800 baseline, 5,684 projected and 11,368 external terminal certificates. The 9,600 outer pairs include increments at common stops where no endpoint was needed.
- The historical pilot caught an implementation error that pooled different stream totals across actions. The corrected lookup separates the two designs before quantile evaluation. The specialized classifier agreed with 740 certified historical endpoints and all 64 prespecified inner spot checks. Only those 64 new hypothetical outcomes received full portable proof verification. Quantile lookup and the latent solve remain numerical approximations.
- A [separate calculation](../results/futures/crosscheck.json) recovered the scenarios, increments, decisions and all twelve statistical comparisons. The maximum interval endpoint discrepancy against beta quantiles was below 8×10⁻¹¹. A [three-worker rerun](../results/futures/reproduction.json) reproduced all 4,800 uncompressed records byte for byte.
- This study assumes independent blocks and a stationary four-state response. Results are specific to a synthetic population, the gate, one planning horizon and the working prior. Neither hardware performance nor general optimality follows. The public triage policy and verifier remain unchanged.

The package build passed dependency checks in the development and isolated wheel environments. All 521 tests passed, including 144 comparisons to the full transportation LP and one-grid-unit threshold cases. The installed wheel regenerated all seven example plans and final results. The standalone checker verified them against the saved initial counts, request and increment under isolated Python. Ruff lint and formatting checks passed.

## Next test

Separate finite simulation noise from model misspecification. On fresh subjects, compare equal-cost forecasts under the current prior and a prior directly on physical compositions. Use a high-precision reference on a locked subset and many independent external repeats per baseline to estimate conditional gain. Analyze at the subject level, keep repeat samples out of decision making, and retain the proxy and triage as controls. This would test whether the remaining reversals persist when simulation noise is small.
