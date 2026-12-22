# Choosing between computation and more observations

The [0.21 Lean proof](adaptive-verification.md) covers the fixed two-prefix adaptive menu, including the conditions on cross-selected priorities. The results and counts below describe the original stage.

AXIOM 0.6 adds an opt-in `triage` policy. It asks a narrow question. Could a tighter optimization certificate establish the answer on the **current confidence boxes**? If two feasible points already answer the question in opposite ways, no exact solution of that same optimization can settle it.

## Operating contract

Use `plan(counts, target, threshold, budget, policy="triage")`. Precommit to the design, target, threshold, family error, protection, acquisition prices and sizes, including any calibration cap. Use one fixed baseline. Retain the [stationarity and sampling assumptions](mathematics.md) and the [two-prefix protection](adaptive-method.md#simultaneous-proof). Recalibration appends observations of the existing response. Changing the device would invalidate this interpretation.

The decision rule gives priority to one bounded local attempt over an extra experimental block when there is a numerical opportunity. It treats computation separately from acquisition spend. This choice is suitable only if the attempt is affordable. It does not optimize a combined time or money objective. If the attempt leaves the verdict open, both observation blocks keep their original sizes and prices.

| Verified condition | Local operation | Returned action |
|---|---|---|
| Initial proof decides | None | `stop` |
| Two feasible points straddle the threshold | Skip the extra solve | `measure` or `calibrate` |
| One endpoint could decide and a new bound does decide | Refine that endpoint | `refine` |
| One endpoint could decide but its new bound still leaves ambiguity | Retain any improvement | `measure` or `calibrate` |

In both acquisition rows use the [resolution-per-cost policy](resolution-method.md). A projection ranks options. It cannot certify a scientific answer. Only the measured counts enter a decision. The default policy remains `sensitivity`.

## Why the gate works

For a feasible joint table z, let θ be its target column sum. Write ℓ and u for the extrema of θ on the verified box polytope. Let L and U be certified outer bounds and a ≤ b the target masses of two certified feasible tables. Exact feasibility and weak duality imply

```text
L ≤ ℓ ≤ a ≤ b ≤ u ≤ U
0 ≤ (U − L) − (u − ℓ) ≤ (a − L) + (U − b).
```

The last expression is the reported `gap`. It bounds remaining optimization slack. Loose primal witnesses can inflate it. It is neither a measured solver error nor an estimate of sampling variance.

For the strict hypothesis θ > t, stop if L > t or U ≤ t. Otherwise L ≤ t < U.

* If a ≤ t < b, one feasible table refutes the strict inequality and another supports it. No tighter valid enclosure of this polytope can decide.
* If t < a, the point a rules out u ≤ t. Only a better lower bound could decide.
* If b ≤ t, the point b rules out ℓ > t. Only a better upper bound could decide.

The second and third cases identify an opportunity, with no guarantee of success. The asymmetry at equality follows directly from the strict hypothesis. All comparisons use fractions and the exact decimal threshold.

## Refining the certificate

The [generator](../src/axiom/refinement.py) preserves the original grid, confidence boxes, counts, design, target, error allocation and threshold. The initial solution and its multipliers use binary64. The generator re-solves **one** signed endpoint with HiGHS dual simplex and primal and dual feasibility tolerances of 10⁻⁹. The tighter tolerance alone carries no proof.

For signed objective d = c or −c, inequalities Gz ≤ h and z on the unit simplex, any nonnegative multiplier λ gives

```text
min dᵀz ≥ min_j (d + Gᵀλ)_j − hᵀλ.
```

Use the new solve to propose a support I of strictly positive multipliers. Select cells whose estimated reduced costs are within 10⁻⁸ of the smallest, in decreasing order of primal weight. On the first full-rank subset solve the equations

```text
d_j + Σ_{i∈I} G_ij λ_i = β
```

for the supported multipliers and a common level β. The [constraint builder](../src/axiom/lp.py) exposes the original integer coefficients before scaling. Elimination uses exact fractions. Tied cells with zero weight can complete a degenerate basis. If rank is insufficient or a proposed multiplier is negative, discard the reconstruction. If a rational exceeds the format's 128-bit magnitude limit, try rounding to a multiple of 2⁻⁹⁶ and discard unrepresentable proposals. The solve and support heuristics cannot override the checker.

Evaluate the new floating export and any recovered vector by exact weak duality across **all** cells. Keep the larger signed bound and intersect with the original enclosure. The upper objective uses the negative of the signed bound. A feasible point can never be excluded. On a solver failure, nonfinite result or rejected proof, abort without a scientific verdict. An accepted but weak bound can still lead to a valid collection request.

## Sampling validity and replay

The simultaneous event in the [existing proof](adaptive-method.md#simultaneous-proof) contains the true joint table at all permitted prefixes. Every refined inequality is valid for every feasible table on that same event. Data-dependent selection of a dual vector, its sign and whether to attempt it adds no sample size or new box. Consequently it needs no further allocation of α. This is an unconditional guarantee under the model. It does not establish conditional reliability among refined results or cover repeated collection, changed calibration targets or drift.

The portable versions are `axiom/triage-1` and `axiom/triage-weighted-1`. The proof contains an initial prefix, two integer witnesses, one candidate vector or null, and projections only when acquisition is requested. The [standalone checker](../standalone/verify.py) derives the gate, validates the vector, recomputes the intersection, replays the acquisition scores when needed and checks the entire request. The `request.numerical` object contains exact `outer`, `inner`, `gap`, `gate`, `attempted` and `after` values. Only verified outer bounds determine the verdict. A third party can check the mathematics without trusting the solver. The proof cannot authenticate the provenance of observations, show that a particular algorithm ran or guarantee optimality.

Both `stop` and `refine` are complete results with zero new draws. The extra computation has already run when `refine` is returned. Both the library and the standalone verifier reject a further collection under that plan. For `measure` and `calibrate`, save the plan before collecting the requested increment, then call `finish` exactly once. A final proof retains the plan digest and the diagnostics of the initial stage. Its reported decision uses the selected terminal prefix.

## Independent two-state calculation

For a binary response, intersect the outcome-zero range of each column with the complement of its second row, obtaining [a₀,b₀] and [a₁,b₁]. Intersect the measured rows analogously to obtain [u,v]. At state-one mass x the possible outcome-zero probabilities span the interval from a₀ + (a₁−a₀)x to b₀ + (b₁−b₀)x. Its intersection with [u,v] is nonempty exactly when

```text
(a₁ − a₀)x ≤ v − a₀
(b₀ − b₁)x ≤ b₀ − u
0 ≤ x ≤ 1.
```

[Exact elimination](../experiments/refinement/analytic.py) handles positive, zero and negative slopes without an LP solver. This check shares the verified input boxes and independently checks optimization on them. The [study](triage-study.md) reports the complete grid and its limitations.
