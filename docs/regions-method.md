# Simultaneous confidence regions with unequal error allocation

The [0.21 Lean proof](adaptive-verification.md) covers the fixed two-prefix adaptive menu, including the conditions on cross-selected priorities. The results and counts below describe the original stage.

AXIOM 0.7 adds two opt-in designs to [fixed inference](mathematics.md) and [triage](triage-method.md). They retain all measured outcomes, all calibrated columns and the lifted LP. They spend more of a fixed error budget on a row expected to distinguish the target. This can shrink the target interval while widening other marginal intervals. The resulting sets need not be nested.

## Design and assumptions

A stream is either the main sample or the calibration of one prepared state. With m outcomes and n states there are n+1 streams. Fix the model, sample sizes, target column, threshold, region method, candidate increments, protection and any focus row before sampling. The original assumptions about preparation, efficiency, stable response and representative multinomial counts still apply. For **cross**, the full random streams must also be mutually independent, including potential increments. Correlation within the multinomial vector for a stream is expected.

For a prefix analyzed at error level β, assign each stream β/(n+1). Let w_si be the share for row i of stream s. Use equal tails at

```text
δ_si = β w_si / [2(n+1)].
```

* `uniform` uses 1/m throughout. The original certificates and defaults remain valid.
* `focus` uses one externally specified, zero-based measured row for every stream. The caller must commit to this row in advance. Its share is 3/4. Each other row receives 1/[4(m−1)].
* `cross` uses the same shares with a separate row for each stream, selected exclusively from other streams' baseline counts. Use this mode only when independence is defensible. The allocation fraction is a predeclared design choice with no claim of optimality.

At m = n = 4 and β = 0.025, the per-tail levels are 0.000625 under uniform allocation, 0.001875 for the prioritized row and 1/4800 elsewhere. The [generator](../src/axiom/boxes.py) proposes beta quantiles. The [checker](../standalone/verify.py) independently derives each tail budget and checks integer inequalities on the original 10⁻¹⁰ grid.

## Computing the cross assignments

Let Q denote empirical main frequencies, A the target calibration column normalized by its own total and M the unweighted mean of the other normalized calibration columns. Define f(u,v) as the lowest row index maximizing |uᵢ−vᵢ|. All ties are resolved using exact rational arithmetic.

| Stream being protected | Priority row | Data entering the choice |
|---|---|---|
| Main | f(A,M) | Calibration columns only |
| Target calibration | f(Q,M) | Main and other calibration columns |
| Each remaining calibration | f(A,Q) | Target calibration and main |

The contrasts are heuristics. No rule assumes that measured row indices equal true state indices. The lowest-index tie break can depend on labeling. Coincident or weak contrasts can lead to poor priorities. A permutation of the observed labels can also affect the fixed-row design substantially.

## Finite-sample argument

Each count for a scalar probability is marginally binomial. For a fixed tail level δ the exact interval construction of [Clopper and Pearson (1934)](https://doi.org/10.1093/biomet/26.4.404) bounds the probability of exclusion by that tail by δ. See the [direct tail argument](mathematics.md#simultaneous-boxes). Outward rounding preserves the bound. The sum of the marginal error bounds controls their union by the [Bonferroni inequality](https://www.itl.nist.gov/div898/handbook/prc/section4/prc473.htm).

For cross, fix a stream s. Condition **only on the other streams' baseline data**. This fixes its weights and preserves the entire law of s by independence. At any fixed allowed sample size, the conditional chance that any of its m cells misses is bounded by

```text
Σ_i 2δ_si = β/(n+1).
```

Integrate this inequality separately for each stream, then sum the unconditional probabilities. The weight assignments can be mutually dependent. Conditioning jointly on all assignments could reveal the observations of s and would not establish this result. The two fixed designs need no data-dependent conditioning for their row allocations.

For adaptive collection, imagine both potential extensions. In each branch, each stream has a fixed sample size. Apply the preceding argument at β_M for measurement and β_C for recalibration with β_M + β_C = α. The baseline uses β₀ = min(β_M,β_C) and the **same** row assignments. Its ideal intervals contain the baseline-size ideal intervals used in the two branches. Each baseline-size scalar occurs in one branch. The union of the two branch failure events therefore covers any failure of the ideal simultaneous guarantee at the initial or selected stage. Verified outward enclosures preserve coverage. As in the [two-prefix argument](adaptive-method.md#simultaneous-proof), no independence of the two branch verdicts is required.

On this event the true joint matrix is feasible and every checked weak-dual bound encloses the target. A same-box refinement leaves the event unchanged. The unconditional probability of an incorrect decisive answer is at most α. The bound does not describe error rates conditional on stopping, a particular action, a successful solve or a decisive answer.

## An unsafe selection rule

Take two calibrated states, four measured categories, three independent streams of 30 observations and uniform probabilities 1/4 in each stream. The main distribution is then consistent with any mixing weights. Each stream receives a budget 1/60 at α = 0.05. Suppose a stream chooses the category with the smallest of its own two binomial tail probabilities against 1/4, breaking ties at the first category. It then allocates 3/4 of its budget to that category.

[Exact enumeration](../experiments/regions/exact.py) sums all 5,456 count vectors per stream using integer multinomial masses. At every k it checks the neighboring grid points as well. The probability of any missed cell in a stream is **1.80951%**, exceeding 1.66667%. Independence gives family failure 1−(1−p)³ = **5.33089%**. Fixing the first category instead gives 0.58376% per stream and 1.74108% for the family. This counterexample concerns simultaneous box coverage. It does not claim a 5.33% error rate for decisions about the target.

The [small two-prefix check](../results/regions/exact.json) uses three outcomes, two columns with probabilities (2,6,12)/20 and (12,6,2)/20 and an equal mixture. Each stream has five baseline and five possible additional draws. There are 21⁶ = 85,766,121 joint count paths. For each baseline configuration the code sums admissible increments separately by stream, then multiplies those masses. It checks both prefixes of every stream using ideal binomial tails at branch level 0.025. This tests a finite instance of the proof. It supplies no uniform numerical bound for other models.

## Interface and evidence

Use `infer(counts, target, region="cross")`, or `plan(counts, target, threshold, budget, policy="triage", region="cross")`. For a fixed physical row use `region="focus", focus_row=i`. The corresponding CLI switches are `--region cross` and `--region focus --focus-row i`. The new designs exclude fresh-after-pilot allocation and other adaptive selectors from their public contract. `finish` takes all analysis settings from the frozen plan.

The tags `axiom/region-1`, `axiom/region-prefix-1` and `axiom/region-projection-1` distinguish fixed results, adaptive prefixes and hypothetical projections. Each records `region.mode` and `region.rows` ordered as main, column 0, …, column n−1. The checker recomputes baseline cross assignments, enforces a common row for focus and rejects changes in any forecast or terminal proof. External plan, counts and increment checks bind the analysis to user-held inputs. The proof cannot establish prior commitment, randomization, physical stationarity or stream independence.

The [study and replay details](regions-study.md) report both improvement and failure cases. Choose a region before collecting data. Running all three and selecting the most favorable decision lacks the stated guarantee.
