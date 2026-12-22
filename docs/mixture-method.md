# Non-target composition, calibration and the transition

[Experiment and limitations](mixture-study.md) · [Frozen grid](../experiments/mixture/PROTOCOL.md) · [Independent test](../experiments/mixture/CONFIRMATION.md)

## What changes when the target stays fixed?

Let R be column-stochastic and q = R x. Before permuting rows, row 3 is the outcome closest to a direct target reading. Write x = ((1−θ)u, θ), where u sums to one, and define ℓ(u) = Σⱼ₌₀² R₃ⱼ uⱼ. Then

    q₃ = θ R₃₃ + (1−θ) ℓ(u)
    q₃(high) − q₃(low) = (1−θ) (17/20) (R₃₁ − R₃₀).

Only states 0 and 1 exchange mass between the extremes. Their other observed probabilities change as well. The label “leakage” describes one row of this model. Holding the target and response fixed does not hold the distribution of the observations fixed.

For E, ℓ is 47/2000 at low and 37/200 at high. With the same R and q₃ = 4771/16000, solving θ = (q₃−ℓ)/(R₃₃−ℓ) gives **1465/4568** at low and **1811/11120** at high. One is above 1/4, the other below. Even an infinite sample of that binary marginal would leave an ambiguity when u is unknown. This population witness uses continuous θ, outside the discrete simulation grid. The four full matrices are invertible. The [exact calculation](../results/mixture/exact.json) verifies each inverse row and constructs one such witness per matrix, plus all 48 high versus low shifts on the sampled margins.

## Why calibration can matter more

Here is a local calculation for understanding the mechanism, added after the initial design. It is separate from both decision rules and significance tests. Put vᵀ = e₃ᵀ R⁻¹. Differentiating R x = q gives

    dθ = vᵀ dq − Σⱼ xⱼ vᵀ dR·ⱼ.

One observation with distribution p contributes vᵢ with probability pᵢ. Write V(p) = Σᵢ pᵢ(vᵢ−vᵀp)². Variances of independent sample averages add with the squares of their coefficients. For the linearized inverse estimate with K/4 observations per calibration column,

    Var(linear term) = A/N + D/K
    A = V(q),     D = 4 Σⱼ xⱼ² V(R·ⱼ).
    reduction from measuring / reduction from calibrating
        = A K(K+B) / [D N(N+B)].

These variance reductions refer to fresh fixed designs before looking at data. The identity for the linear term is exact. Nonlinear estimation, bounded confidence regions, reuse of the baseline and selection into pending can all change which action succeeds. There is no theorem equating this ratio to the probability of a decisive answer.

For B = 16,384, the reduction ratio exceeds one for all 48 responses and signed margins under low and equal composition at all three N/K values. Under high composition the counts are 45, 25 and 8 of 48 as N/K increases. Those counts compare a deterministic local variance proxy, with each design weighted once. The simulation uses realized decisions among pending cases. For example at 7/13 under high composition, the local calculation often favors measurement while the original observed discordances split 31 to 31.

## A baseline-only candidate

The [v0.10 geometry](transition-method.md) supplies a cofactor direction w and exact range widths W for w projected on each box intersected with the simplex. All four calibration columns have the same initial sample size. For the new score solve

    (cal / (K/4)) z = y/N
    x̂ⱼ = max(zⱼ, 0) / Σₖ max(zₖ, 0).

Cramer's rule uses arbitrary precision integers and rational arithmetic. Since the columns are stochastic, Σ zⱼ = 1 for an invertible system, so the denominator is positive. Truncation and normalization are heuristic and are not a constrained likelihood fit. At singularity use triage. Freeze w and x̂ before collecting data. Compare the main contraction W(q initial) − W(q projected) with the sum of the four calibration contractions weighted by x̂. Keep negative contractions, choose the larger and defer ties to triage. A common rescaling of w cancels. The entire rule uses observed counts and the plan's projections. The generator's composition, true response and future samples remain hidden.

This is a width score, hence the linear weights. Squared weights belong to the independent variance calculation. Neither heuristic can certify a threshold. The [original two-branch protection](adaptive-method.md#simultaneous-proof) is unchanged. Each potential branch has error budget 0.025. A union bound protects a baseline-dependent choice under the stated sampling model. Conditional coverage among pending subjects is not promised. A final proof remains tied to its own predeclared plan and increment.

## Main performance intervals

For a subject passing the common gate, X is the difference of two success indicators. Let p = Pr(X ≠ 0) and q* = Pr(X = 1 | X ≠ 0). The mean gain is p(2q*−1). Conditional on the pending count in each design cell, the retained cases have the conditional population law. Discordances have a binomial count, and wins given discordances are binomial. Independent subjects and randomized independent indices are essential here. A cell pooled over budgets estimates the pending-weighted mixture.

The [summary](../experiments/mixture/summarize.py) reuses the exact binomial tail checks from v0.10. For each of 30 prespecified gains use tail probability 0.05/120 for each endpoint of p and q*. Take the extrema over the four corners, using [0,1] for q* without discordances. An empty cell supports no claim. The union bound permits overlap across comparisons. Subtract opposite endpoints for differences of simultaneous gains. This conservative step makes a supported effect in one cell and an unresolved result in another insufficient to demonstrate a change. The performance intervals quantify Monte Carlo uncertainty separately from each inference certificate.

## Independent focused interval

The point chosen after the grid uses entirely new subjects. Write n and m for pending counts at low and high composition. Conditional on these counts, each retained sequence is iid from its own pending distribution. This follows by conditioning first on the exact set of retained indices, whose identities do not enter the resulting product law. The two sequences are independent. Their mean difference is d = μₗ − μₕ.

For L = min(n,m)/5 and s = ±1 form

    Pₛ = ∏low (1 + s L Xᵢ/n) ∏high (1 − s L Xⱼ/m).

All factors lie in [0.8,1.2]. By independence and 1+t ≤ exp(t),

    E[Pₛ | n,m] = (1+sLμₗ/n)ⁿ (1−sLμₕ/m)ᵐ ≤ exp(s L d).

Thus Pr(Pₛ ≥ 40 exp(s L d) | n,m) ≤ 1/40. Invert both inequalities and use a union bound. The interval from log(P₊/40)/L to −log(P₋/40)/L has coverage at least 95%. Its tuning depends only on pending counts. This is one fixed-sample interval for a separate question. It does not confer joint 95% coverage across both experiments.

The [implementation](../experiments/mixture/confirm.py) evaluates lower bounds for log(x) by summing 16 terms of 2 Σ z²ᵏ⁺¹/(2k+1) with z = (x−1)/(x+1), obtained by integrating the geometric series. Subtract 2|z|³³/[33(1−z²)] to bound the remainder and write 1/40 = (1/2)⁵(4/5). All |z| ≤ 1/3. Round each signed lower endpoint down on a 10⁻¹² grid before negating the second one. A separate calculation sums floating point log1p values subject by subject. The tests also enumerate the rejection probability for a small independent binary model.
