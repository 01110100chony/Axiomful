# One autonomous acquisition with finite-sample protection

The [0.21 Lean proof](adaptive-verification.md) covers the fixed two-prefix adaptive menu, including the conditions on cross-selected priorities. The results and counts below describe the original stage.

## Operating contract

Fix the baseline sizes N and K₁,…,Kₙ, target, threshold t, total error α, integer budget B, integer calibration price c and protection mode **before seeing outcomes**. All counts obey the [original stationary multinomial assumptions](mathematics.md). A main draw costs one. For every stream assume an independently generated sequence of observations from the same response throughout. The procedure may use either the initial prefix or the initial prefix plus its fixed extension. It can stop immediately. There is one acquisition decision and at most one additional block.

1. `plan` consumes the initial counts. It checks a protected interval and two feasible inner matrices. If the answer is decisive, it returns a complete result with zero additional spend.
2. Otherwise, compute scores from the initial proof alone. `measure` requests B new main draws. `calibrate` requests h = floor(B/(nc)) independent preparations per state. Any remainder stays unspent. Recalibration means appending stationary calibration observations without changing the device. Both extensions must fit the original size limits and h must be positive.
3. Freeze the plan, then collect only the chosen block. `finish` checks the plan, increment and exact sample sizes, pools the two prefixes, and produces one terminal result. No further extension is authorized, even when the result is inconclusive. The input to `finish` contains only new data. A measurement file has exactly `y`, and a calibration file exactly `cal`, using the original row and column orientation.

A pending plan reports the baseline as inconclusive with stage `collect`. A stopped plan or final certificate reports stage `complete`. The selection is local and automatic. The code does not operate an instrument. A failed solve or failed verification is an error. It does not authorize another look or a claim about θ.

## Why a correction is needed

For a single fair Bernoulli stream, test p > 1/2 by rejecting when the exact upper-tail probability is ≤ 0.05. At five observations the rule rejects on five successes. At eleven it rejects on at least nine successes. Looking twice and keeping any rejection gives probability (64 + 67 − 22)/2048 = 109/2048 ≈ 5.32% at the null. With 0.025 at each look the probability is 12/2048. The tests enumerate every binary path. This illustrates the flaw in naively reusing fixed-time guarantees. It is not a measured failure rate of the AXIOM model.

### Simultaneous proof

Let d = m(n+1) be the number of scalar probabilities in q and R. Imagine generating both potential independent extensions even when only one will be used. The event of simultaneous coverage is defined on these fixed streams, before applying the selector. Let α_M + α_C = α. For a terminal design with parameter β, use the ordinary Clopper–Pearson construction with error β/(2d) per tail. The two designs cover these scalar prefixes:

| Scalar | Main extension M | Calibration extension C |
|---|---|---|
| qᵢ | N+B at α_M | N at α_C |
| Rᵢⱼ | Kⱼ at α_M | Kⱼ+h at α_C |

For a fixed scalar and sample size the exact CP interval fails with probability at most the specified two-tail error. Union bounding every scalar prefix in both columns costs d α_M/d + d α_C/d = α. An early look uses β₀ = min(α_M,α_C) for every entry. Its exact CP intervals contain the corresponding ideal baseline intervals in the table by monotonicity. Outward rounding or other verified widening preserves this containment relative to the ideal intervals. The early look adds no new sample size and needs no third allocation of error.

On simultaneous coverage, the true joint distribution is feasible in the LP at every permitted look. Exact dual checks enclose the true target regardless of which action is selected. Thus the unconditional probability of an incorrect strict decision is at most α. This argument remains valid for poor predictions, clipped scores and ties. It gives no guarantee conditional on the action, reaching the second stage, solver success or obtaining a decisive result. It does not cover repeated planning, data-dependent menu construction, searching thresholds or protection modes after seeing results, or drift.

### Family error allocation

The default `symmetric` mode assigns α/2 to each terminal option. The optional `weighted` mode uses the cost of the **fixed initial sample sizes**. When N ≥ 2cΣKⱼ, calibration receives 49α/50 and measurement α/50. When cΣKⱼ ≥ 2N, the shares reverse. Otherwise use equal shares. Both weighted cases start at α/50. The preferred branch is determined from the design alone. The observed counts can still select the other branch, which is then charged the smaller share. For α = 0.05 the two asymmetric shares are 0.049 and 0.001. These are probability-of-error budgets, not acquisition probabilities. Each share must fit the original rational and numerical limits.

## Action score

Let [L,U] be the verified interval and a,b the target masses of feasible witnesses near the minimizing and maximizing solutions. For L ≤ t < U take the lower side if t−L < U−t and the upper side otherwise. Use this side's multipliers and its witness column sums xⱼ. For a scalar with empirical frequency f and box [l,u], compute

```text
e = λ_lower (f−l) + λ_upper (u−f)
ρ(s,r) = 1 − floor(10^12 sqrt(s/(s+r))) / 10^12
S_M = ρ(N,B) Σ_i e(q_i)
S_C = Σ_j x_j ρ(K_j,h) Σ_i e(R_ij)
```

For a row bound, the dual weight approximates the objective change for a small inward movement. A response bound multiplies the corresponding column mass, yielding the xⱼ factor. The negative objective handles the upper endpoint. The factor ρ approximates width reduction under inverse-square-root scaling at unchanged center. It is a heuristic. CP asymmetry, shifts in active constraints, future samples and, under unequal weights, different final error budgets can all change the true gain. These scores are neither predicted probabilities nor certified improvements.

Compute the square root with integer square root of the floored squared expression. Compare floor(10¹⁵ S) for the two actions. On a tie or when (a−L)+(U−b) exceeds 10⁻⁴, choose the stream with smaller current investment, measuring on equal investment. This rule always spends on an unresolved baseline, even if neither score predicts enough gain. It cannot detect every case of futility.

## Verification and data integrity

- The ordinary `axiom/1` proof contract is unchanged. Embedded `axiom/prefix-1` objects use design `two_prefix`. The public checker rejects these in isolation.
- `axiom/plan-1` and `axiom/plan-weighted-1` include the baseline prefix, endpoint matrices, family α, decimal threshold, costs, budget and request. The portable checker validates both points, recomputes scores with integer and rational arithmetic, and checks every request field.
- `axiom/adaptive-1` carries the complete plan, its canonical SHA-256, and the final prefix. The checker enforces the branch-specific α, unchanged target, elementwise prefix inclusion, the unchanged stream and exact requested increments. Supply `--plan`, `--initial-counts`, `--increment` and optionally `--counts` for the pooled file to check independent copies. A different threshold is rejected.
- A plan digest uses the same sorted-key compact UTF-8 JSON convention as the counts digest. Preserve an external plan before acquisition. Neither a digest nor successful arithmetic proves chronology, calibration provenance, independence or absence of undisclosed retries. Files are deliberately not a stateful device lock. Replaying a plan on multiple blocks and reporting a preferred answer breaks the procedure.

See [the empirical study](adaptive-study.md) for the observed cost of protection and the limits of this selector.
