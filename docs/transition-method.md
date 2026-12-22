# AXIOM 0.10 · Finding a transition on a finite grid

## Quantity being estimated

Let N count the initial main observations and K all calibration observations, K/4 per prepared state. Each subject can receive B extra main observations (M) or B/4 extra observations of each prepared state (C). Prices are equal. The [frozen design](../experiments/transition/protocol.json) fixes N + K = 20,480 and B = 16,384. Both actions and all selectors use the same initial interval, stopping criterion and [same-data refinement](triage-method.md). A pending case still requires acquisition after those checks.

Write Yₐ = 1 for a correct decisive result after action a, and zero for a wrong answer, inconclusive result or failed path. At a given ratio r and optional geometry g, the action advantage is

```text
Δ(r,g) = E[Y_M − Y_C | pending, N/K = r, geometry = g].
```

We also estimate the pooled quantity by omitting g from the conditioning event. The two geometry groups have equal sampling probability before the initial gate. Their conditional weights among pending cases may differ. In particular the pooled effect is generally not a simple average of the two group effects. The paired outcomes for a subject use the same baseline. Both potential increments are generated after selecting all actions.

## Matched geometry

Each of four new families supplies a flat and a tilted matrix. In the flat member the three nuisance columns have identical probabilities in the final measured row. In the tilted member the first two entries of that row change in opposite directions. An opposite change in another row preserves the column sums. The observed labels are uniformly permuted. All column indices run from 0 to 3.

Let R be the response and rⱼ its columns. Each matched pair preserves r₃ and the sum r₀ + r₁ + r₂. The nuisance masses are equal, xⱼ = (1 − θ)/3 for j < 3. Hence both the measured law and the entire population contrast vector agree within each pair, up to the same row permutation.

```text
q = θ r₃ + (1 − θ)(r₀ + r₁ + r₂)/3
z = r₃ − (r₀ + r₁ + r₂)/3
```

The maximum absolute contrast is respectively 0.83, 0.70, 0.57 and 0.53 in families A through D. A scalar contrast cannot identify the pair member. The empirical contrasts still fluctuate. The nuisance columns have different calibration sampling laws. In the tilted member, several measured rows are relevant to separating target mass from nuisance variation. The [exact check](../results/transition/exact.json) reconstructs all 40 pair comparisons across families, sides and margins. It verifies the target inverse row against each true mixture.

Families, geometries, initial ratios, threshold sides and margins are sampled independently. The same five absolute margins apply to every matrix. Subjects from different geometries have independent random draws. Conditioning on an inconclusive baseline can change the distribution of families and margins. A geometry difference among pending cases is a conditional performance contrast. It does not identify a pure individual effect of changing an instrument.

### What one row can miss

A separate exact example uses the tilted member of B before relabeling. This is an identifiability check with a known response and arbitrary nuisance masses, outside the simulation's equal nuisance mixture. It was constructed after the protocol was fixed. Its fourth measured category has probability

```text
q₃ = 0.10 + 0.70 θ + 0.08 (x₁ − x₀).
```

The mixtures (0.175, 0.350, 0.245, 0.230) and (0.325, 0.150, 0.255, 0.270) both give q₃ = 0.275. They answer the strict threshold question differently. Even perfect knowledge of that one row and its observed frequency would leave the target unidentified in this example. The full measured laws differ. The inverse target row (113, −687, −287, 2663)/2081 applied to each measured law recovers 0.23 and 0.27 exactly. The [rational calculation](../experiments/transition/exact.py) checks both. This example establishes the possible value of multiple rows for inference. It gives no guarantee that a particular acquisition heuristic is better.

## Directional width contraction

The [new scores](../experiments/transition/design.py) use the original and projected boxes already checked in a pending triage plan. Let A be the raw calibration count matrix and R̂ = 4A/K. Use wᵢ equal to the cofactor of A at position (i,3). Expansion of a determinant along column 3 gives

```text
wᵀ A = det(A) e₃ᵀ.
```

The first three coordinates vanish because replacing the target column by a nuisance column repeats a column. For nonzero determinant, w is a common multiple of the target inverse direction, wᵀ = (4 det(A)/K) e₃ᵀ R̂⁻¹. This construction uses integer arithmetic and needs no floating-point inverse. When det(A) = 0 the full selector falls back to triage. Near singularity can still destabilize the estimated direction.

For a nonsingular response the first variation of q = R x gives

```text
dθ = e₃ᵀ R⁻¹ (dq − Σⱼ xⱼ drⱼ).
```

This motivates a surrogate for how much of the uncertainty lies in the main or calibration streams. We use nominal weights xⱼ = 1/4 at the threshold. We keep the direction fixed while comparing possible extensions. The row control substitutes a unit vector at the baseline main priority row. It models contraction on a single category. Both scores use the same nominal weights and the same protected projections. The incumbent triage already uses multivariate LP information. Comparing full against row tests the use of the inverse direction in this particular surrogate.

For lower and upper box endpoints l,u, define W(w;l,u) as the difference between the maximum and minimum of wᵀp under l ≤ p ≤ u and Σpᵢ = 1. Compute both extrema by starting at l and assigning residual mass up to u in descending and ascending order of w. An exchange from a lower weight to an unsaturated higher weight can only increase the objective. The common starting value cancels. The integer calculation uses the proof grid, so no division or geometric approximation enters this width computation.

An independent implementation sums over gaps between successive distinct weights. At each next level t, let H contain coordinates with weights at least t and L the others. The feasible range of the mass of H is

```text
[max(Σ_H l, 1 − Σ_L u), min(Σ_H u, 1 − Σ_L l)].
```

The upper sets are nested. The same sorted fill attains all their maxima together and the opposite fill attains all minima. Multiply each mass range width by the corresponding weight gap and sum. The [cross-check](../experiments/transition/check.py) uses this identity and a separate determinant expansion. Tests also compare the result with exhaustive feasible grid points.

The scores in each direction are

```text
M = 4 [W(initial q) − W(projected q after M)]
C = Σⱼ [W(initial rⱼ) − W(projected rⱼ after C)].
```

Choose the larger contraction and use triage on exact ties. Width scales by the absolute value of a common multiplier on w, leaving the comparison unchanged. Scores from different directions have different units and should never be compared directly. The derivative, nominal masses and hypothetical extensions are planning approximations. They omit nonlinear changes of the active constraints and movement relative to the threshold. Only actual data and verified endpoints can determine a scientific answer.

## Paired intervals and support for a transition

For a fixed comparison within the prespecified eligible population let W and L count wins and losses, n count all eligible subjects and d = W + L. Write p for the chance of discordance and q₊ for the conditional probability that the first action wins when discordant. Then

```text
Δ = p (2q₊ − 1)
d | n ~ Binomial(n,p)
W | d,n ~ Binomial(d,q₊).
```

Under the independent sampling design, the same conditional sampling law applies within each group given its size. We compute exact Clopper–Pearson bounds for p and for q₊ given d, using [integer binomial tests](../experiments/acquisition/summarize.py) and outward rounding to a grid of 10⁻¹⁰. For d = 0, q₊ is unconstrained, so its interval is [0,1]. For n = 0 there is no claim. The [projection](../experiments/transition/summarize.py) evaluates the product at all four rectangle corners. Its extrema are sharp over that rectangle because the product is affine separately in each coordinate.

The family contains nine pooled action contrasts, 18 geometry-specific action contrasts and six selector comparisons. A per-tail probability of 0.05/(4 × 33) controls the union of the 132 one-sided errors. Conditional coverage for q₊ also bounds its unconditional error after integrating over d. No independence across the 33 contrasts is required. The [finite test](../experiments/transition/exact.py) enumerates the 231 possible win/loss pairs at n = 20 and 66 probability pairs on a tenths grid. The largest miss rate was 211/524288 (about 0.0402%), below the per-comparison allocation 1/660. This small check complements the argument and is limited to that grid.

Positive lower endpoints favor measurement. Negative upper endpoints favor recalibration. All other groups stay unresolved. The last supported measurement ratio and first supported recalibration ratio describe the tested grid only. Missing support on one side is reported explicitly. A supported reversal prevents an ordered summary. Neither continuity nor monotonicity is assumed. A numerical root obtained by interpolation would require extra assumptions. For simultaneous intervals [L₁,U₁] and [L₂,U₂], the difference lies in [L₁ − U₂,U₁ − L₂] on the same joint coverage event. One supported and one inconclusive comparison alone cannot establish a difference.

## Scope of the guarantees

The [cross allocation proof](regions-method.md#finite-sample-argument) remains in force for stationary independent streams, representative calibration, fixed sizes and the predeclared two-prefix menu. The symmetric branches each receive error level 0.025. The gate, directions and selectors do not alter those boxes. This unconditional scientific guarantee is separate from the simultaneous simulation-performance intervals. It does not imply conditional coverage after selecting a decision.

This is a controlled simulation at a single budget and threshold. The equal nuisance masses permit exact matching but also align with the nominal weights used by both new rules. Different mixtures need their own evaluation. The [study report](transition-study.md) contains the results, exceptions and reproduction commands.
