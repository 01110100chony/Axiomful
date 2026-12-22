# Estimating a non-target contribution from observations

[Study and commands](observable-study.md) · [Protocol](../experiments/observable/PROTOCOL.md) · [Portable implementation](../standalone/leakage.py)

## Two related quantities

Let x be a distribution on four true states, θ = x₃, R a column-stochastic response and q = R x. Fix the rule for selecting the measured row before collecting any data. We use the main priority row i from a verified [cross plan](regions-method.md). It maximizes the absolute empirical contrast between column 3 and the mean of columns 0–2, with deterministic tie breaking. The index can be random. The estimands are for the row actually selected.

Write rⱼ = Rᵢⱼ, μ = (r₀+r₁+r₂)/3 and c = r₃. Define

    L = Σⱼ<₃ xⱼ rⱼ = qᵢ − θ c
    D = L − (1−θ) μ = Σⱼ<₃ [xⱼ − (1−θ)/3] rⱼ.

L is the joint probability of a non-target state and observed row i. For example L = 0.12 means 12% of all observations, not 12% of that row. D is the change in qᵢ from reallocating the same non-target mass from equal shares to the actual shares at fixed R and θ. It is a signed probability difference, distinct from the gain in correct answers from selecting an action. It can vanish even with unequal shares.

A single-row residual computed at the decision threshold t satisfies

    qᵢ − t c − (1−t) μ = D + (θ−t)(c−μ).

Thus this proxy can have a large structural error even with exact frequencies. Its poor performance in this study partly reflects the deliberate exclusion of θ very close to t. The equal-share predictor returns zero for D.

## Point estimate and non-identifiability

Normalize main and calibration counts by their respective totals. Solve R̂ z = q̂ by Cramer's rule in exact arithmetic. Each component is the projected main count divided by the projected calibration count for that column, multiplied by the column-total to main-total ratio. The same cofactor vector appears in numerator and denominator. With invertible R̂ the components sum to one. Take the positive part and divide by its sum, then substitute these masses and R̂ into L and D. This is a constrained heuristic, with possible bias from clipping and sensitivity to response uncertainty. On a singular empirical response the portable diagnostic marks the fallback, returns no mass estimate, uses D̂ = 0 and L̂ = (1−t) μ̂ for scoring, and the experimental policies defer to triage. The uncertainty calculation remains applicable.

For an exact obstruction, take the following matrix in units of 1/200.

    60   30   64   45
    60   30   60   45
    60   20   56   40
    20  120   20   70

Column 3 is the midpoint of columns 0 and 1. The populations (15,15,6,4)/40 and (3,3,6,28)/40 give exactly the same q = (957,945,848,1250)/4000. They also have identical calibration laws. In the population priority row 3, the respective shifts are +3/80 and −1/80. No amount of sampling from those streams distinguishes those two laws. This is an analytic counterexample outside the simulated full-rank matrices. [Recompute the witness](../experiments/observable/exact.py) or inspect the [rational output](../results/observable/exact.json).

## Conservative bounds without another solver

The [portable program](../standalone/leakage.py) first verifies the triage plan against external baseline counts. It uses the existing simultaneous boxes for q and every column of R, each intersected with the simplex, and the original verified outer interval for θ. The bounds depend on neither a fitted model nor the point estimate. All products, divisions, extrema and outward roundings use integers or rational numbers.

**Step 1.** For an empirical column j, orient its cofactor direction w to have positive dot product with that column. For each response column k let [aₖ,bₖ] be the range of wᵀR·ₖ on its box and let [l,u] be the corresponding range of wᵀq. Start at the lower box corner and distribute remaining mass in increasing order of w for the minimum and decreasing order for the maximum. Exchanging mass between two out-of-order coordinates proves optimality. Write A = minₖ≠ⱼ aₖ and B = maxₖ≠ⱼ bₖ. Since q = R x,

    l ≤ xⱼ bⱼ + (1−xⱼ) B
    u ≥ xⱼ aⱼ + (1−xⱼ) A.

Use xⱼ ≥ (l−B)/(bⱼ−B) if bⱼ > B and xⱼ ≤ (u−A)/(aⱼ−A) if aⱼ > A. Ignore a constraint when its positivity test fails. Round outwards to the probability grid, intersect with [0,1] and the verified target interval, and retain the unit sum. For a singular matrix skip the cofactor constraints. The bounds hold for every direction on the same simultaneous event, so their data-dependent choice adds no error allocation.

**Step 2.** Over this outer mass region, minimize L at the lower nuisance response entries and maximize at the upper entries. For D enumerate all eight corners of the three nuisance row intervals. For fixed masses D is linear in those entries, and at a fixed corner it is linear in x with coefficients (r₀−μ,r₁−μ,r₂−μ,0). The same greedy simplex routine gives extrema. Dropping dependencies can only widen this enclosure.

**Step 3.** Independently bound L = qᵢ − θ c and D = qᵢ − θ c − (1−θ) μ using endpoints of the qᵢ, θ and response intervals. For fixed θ the subtracted expression increases in both c and μ. With those entries fixed it is affine in θ. Intersect the two enclosures. Reject an empty intersection. Declare a sign only if the entire D interval lies strictly on one side of zero.

Both quantities for the selected row are covered simultaneously whenever the original boxes cover all their parameters. For these symmetric triage plans the baseline error budget is 1/40, giving at least 97.5% unconditional coverage under the cross assumptions. This argument does not give conditional coverage among pending cases or conditional error control given a resolved sign. The separate 95% Monte Carlo intervals below concern study performance. No confidence statement applies to the fitted gain score on an individual case.

## Prediction and paired evaluation

Use the 3,027 pending large-block cases from the [v0.11 grid](../results/mixture/summary.json) only. Each paired training label X equals the measurement success indicator minus the recalibration success indicator. Predictions are scores on the scale of this difference. For the base model define

    s = (N−8192)/768
    v = 12 (x̂₃−0.25)
    c* = 8 (r̂₃−μ̂−2/3)
    g = 10 (triage resolution for measurement − resolution for recalibration)
    base = (1, s, v, |v|, c*, g).

The augmented model appends 15 D̂ times (1,s,v,|v|,g). As both models already use information from all columns, the comparison measures the **incremental** value of explicitly supplying the estimated shift and these interactions. It cannot measure the total value of calibration information. Round each final feature to thousandths, with ties to even. Minimize the sum of squared errors plus 64 times the sum of squared non-intercept coefficients. Solve the integer-scaled normal equations exactly, rounding final coefficients to multiples of 10⁻¹². The separate check solves an augmented least-squares system using floating point arithmetic. A score above zero requests measurement, a negative score requests recalibration, and ties use triage.

Use the [v0.11 paired method](mixture-method.md#main-performance-intervals) with 12 prespecified comparisons and per-tail level 0.05/48. The two accuracy contrasts compare success within 0.02 in D over all test subjects. The seven policy comparisons and three observable-band comparisons condition on the common pending gate. The 95% simultaneous guarantee is over fresh subjects conditional on the frozen models. It excludes training-set variability and external distribution shift. Difference intervals subtract opposite endpoints. Observable bands use the estimated shift, not a randomized intervention. Variation between them can reflect the response family, baseline difficulty and selection into pending.
