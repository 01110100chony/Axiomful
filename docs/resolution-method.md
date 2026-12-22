# Forecasting a decision per unit of additional spend

The question is whether a particular component of the true distribution strictly exceeds a fixed threshold t. A decision occurs if the certified lower limit L exceeds t or the upper limit U is at most t. A plan can estimate how often an acquisition would yield either answer without knowing the simulated truth. The estimate is a selection heuristic. Only a verified interval on observed counts can give an answer.

## Design and validity

Precommit all inputs to the [two-prefix design](adaptive-method.md#simultaneous-proof), including the policy and a calibration spending cap H between 1 and the full budget B. With n prepared states and integer cost c per calibration draw, the options are B additional main draws at price B, or h = floor(H/(nc)) additional draws per state at total price nch. Require h ≥ 1. The full budget is the default cap. A partial remainder stays unspent. Recalibration here collects additional calibration counts under the same response. Actually adjusting the detector could invalidate pooling.

Assign terminal error budgets α_M and α_C using the chosen [protection mode](adaptive-method.md#family-error-allocation). Their sum is α. The baseline uses their minimum. For each scalar probability there are still only two possible sample sizes. Substituting h above in the simultaneous coverage argument leaves its error sum unchanged. The hypothetical blocks are functions of baseline data and introduce no actual observation times. No error probability is allocated to an LP on hypothetical counts. Projecting at a given α just reproduces the interval construction the action would face.

The baseline can stop if decisive. Otherwise the policy must choose one action. It cannot abandon an unpromising trial or request a second extension. Failure to generate or check a required proof aborts the procedure. Unconditional wrong-decision probability remains at most α under the original stationary fixed-stream model. This statement does not bound forecast error, conditional error after selection, or expected spend under a changed device.

## Derivation

For each changed stream with counts k of length m and total s, let r be its increment size. Set A = s + m/2 and pᵢ = (kᵢ + 1/2)/A. Start at floor(rpᵢ) and distribute the remaining observations by descending fractional remainder, breaking ties by smaller index. Write b for these integer additions. Keep every other stream unchanged. Solve the lifted LP on this projected table at the action's own α. Obtain feasible inner matrices for the two objectives and rational outer endpoints from their duals.

For the lower decision use the margin L − t. For the upper decision use t − U. Both use a minimization dual, with objectives x_target and −x_target respectively. At a stable optimum the first-order sensitivity to a shift of both edges of a frequency box is

```text
gᵢ(main)     = λᵢ,lower − λᵢ,upper
gᵢ(column j) = xⱼ (λᵢⱼ,lower − λᵢⱼ,upper).
```

Indeed, for a measured marginal the additive Lagrangian terms are λ_lower(l−q) + λ_upper(q−u). Translating l and u by the same amount gives the first line. The response constraints are l xⱼ − zᵢⱼ and zᵢⱼ − u xⱼ, giving the second line. Use each side's own feasible column masses. These derivatives approximate the optimum at the projected table. They freeze the radii and the active constraints. An arbitrary feasible point or dual may be far from optimal. The verifier establishes the enclosure and feasibility, with no claim of optimality or differentiability.

For prediction only, take a latent stream probability P with Dirichlet parameters kᵢ+1/2. Given P, the increment X has multinomial law with r draws. Then E[X] = rp. The law of total covariance gives r E[diag(P)−PPᵀ] + r² Cov(P). Using Cov(P) = (diag(p)−ppᵀ)/(A+1) yields

```text
D = gᵀ(X−b)/(s+r)
E[D] = (r gᵀp − gᵀb)/(s+r)
Var(D) = r(A+r) Σᵢ pᵢ(gᵢ − gᵀp)² / ((A+1)(s+r)²).
```

Sum the means and variances over changed streams, treating the columns as independent for prediction. The mean corrects integer rounding. This working distribution ignores joint physical constraints coupling q and R. It can misrepresent sparse outcomes, changing active sets, clipping at 0 or 1, and the sampling variation of interval radii. It is separate from the frequentist coverage proof.

For a projected signed margin d, approximate the crossing probability by Φ((d+ΣE[D])/√ΣVar(D)). For zero variance evaluate the strict lower or inclusive upper event directly. The actual events are disjoint for ordered limits. The two marginal approximations may fail to respect ordering, so sum them and cap at one. Quantize each marginal on a 10⁻¹² grid with half-even rounding. The portable checker uses 60-digit decimal arithmetic and a finite integral series with saturation beyond nine standard deviations. The grid is for deterministic comparisons. It supplies no statement about predictive accuracy.

## Replaying the choice

Compare integer probability ticks divided by actual spend as exact fractions. Ties favor lower spend, then larger terminal α, then the smaller investment already made, measuring at equality. For equal total spending, ranking by forecast alone gives the identical action. A higher score at one baseline need not maximize the ratio of total decisions to total spend across heterogeneous baselines.

The two plan versions are `axiom/resolution-1` and `axiom/resolution-weighted-1`. Each stores the observed prefix and, if pending, two `axiom/projection-1` objects with design `hypothetical` and two feasible points per projection. The checker reconstructs the projected counts from scratch, checks both LP enclosures and points under the specified rates, recomputes the complete request, and rejects projections as standalone or terminal evidence. The generator and checker share the deterministic scoring code. The independent tests check moments by enumeration, both signed gradients by finite differences and Gaussian values against the complementary error function. Neither a tag nor a digest can detect a fabricated observation file. Preserve trusted independent copies of the baseline, the plan fixed before acquisition and the actual increment.

[Experiment and limitations](resolution-study.md) · [Frozen design](../experiments/resolution/PROTOCOL.md) · [Verifier](../standalone/verify.py)
