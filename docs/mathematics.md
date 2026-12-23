# Statistical model and proof contract

## What is random

Let x be an n-state probability vector, R an m by n column-stochastic matrix and q = R x. A measured event is recorded in exactly one outcome. The main counts Y have distribution Multinomial(N,q). Column j of the calibration has distribution Multinomial(N_j,R[:,j]). Preparation labels must be known. Response must be stable and transferable from calibration to the main population. Efficiency must be total, or all losses must enter the observation model as outcomes with known trial denominators. Unmodeled drift, preparation errors, backgrounds, weighted events or selection effects can invalidate the result.

For fixed sampling the sizes are fixed in advance. For fresh sampling a plan may depend on the pilot and Y. Conditional on those planning data, each **new** column must follow its stated multinomial law with its planned size. Discard the pilot in this branch. The main sample still has its unconditional guarantee. There is no claim of conditional coverage for Y given the plan. Repeated looks, post-selection across policies and stopping on the reported decision require separate error control.

## Fixed two-state, two-outcome designs

For this shape `infer` and `analyze` default to the [binary construction](binary.md). Use three row-zero intervals with δ = α/6 and obtain row one by exact reflection. Intersect two linear inequalities on [0,1] to obtain the sharp projection of those intervals. The `axiom/binary` certificate has the fields below except `dual` and `witness`, uses `fixed_multinomial` only, and requires the tightest admissible grid endpoints. The checker derives feasibility and both endpoints directly. The following uniform construction remains available via `--region uniform`.

## Simultaneous boxes for the uniform construction

Put δ = α / [2(mn + m)]. Each entry marginally has binomial counts. Given k successes in N trials, the lower endpoint is 0 for k = 0 and otherwise solves P_p(X ≥ k) = δ. The upper endpoint is 1 for k = N and otherwise uses the same equation at N−k failures with parameter 1−p. These are the Clopper–Pearson beta quantiles used as numerical proposals.

For a true p, a lower endpoint above p requires an observed k whose upper-tail probability at p is below δ. Such counts form an upper set whose probability is at most δ. Reflection proves the other side. Moving either endpoint outward preserves this containment even with data-dependent widening. Apply the conditional bound to each fresh calibration entry, integrate over the design, then union bound all 2(mn+m) events including the main sample. Dependence between categories poses no problem. At least 1−α is a repeated-sampling simultaneous coverage guarantee under the model. It is not a posterior probability or a guarantee conditional on solver success.

The generator floors lower and ceils upper proposals on a grid D = 10¹⁰. If a proposed lower integer a fails the exact tail inequality, monotonicity permits binary search down to zero. Reflect this procedure for upper endpoints. Rebuild the LP from the repaired boxes. Planning-only solves skip this proof step and cannot authorize decisions.

### Integer tail test

The [Lean 4 proof and validation record](binomial-tails.md) cover the integer arithmetic below and the transfer to fixed-design decision risk. The adaptive sampling arguments remain separate.

For 0 < a < D put b = D−a. Unnormalized binomial masses are w_j = C(N,j) a^j b^(N−j). A mode is floor((N+1)a/D). Scale that mass to 2^112 and propagate outward using

```text
w_(j+1) / w_j = (N−j) a / ((j+1) b)
w_(j−1) / w_j = j b / ((N−j+1) a)
```

Floor at each lower update and ceil at each upper update. Positive ratios preserve the enclosures by induction. When an upper weight falls to 2^24 or below, every further weight in that direction is at most that large. Add the current upper weight times the remaining count to both upper sums, and zero to the lower sums. For tail sum A and total B, accept if A_hi ≤ δ B_lo, reject if A_lo > δ B_hi. Otherwise sum the shorter side exactly with integers and denominator D^N, including equality. This is an integer proof even on the early-exit path. A zero lower endpoint always passes by convention. Positive endpoints at k = 0 fail. Tests compare against direct binomial sums including exact equalities.

## Primal feasibility and the two bounds

Flatten z_ij = R_ij x_j at index i n + j. Require nonnegative entries summing to one. Define x_j = Σ_i z_ij and q_i = Σ_j z_ij. In the order below, the rows of Gz ≤ h use real probabilities obtained by dividing stored box endpoints by D. The first two blocks are row-major and each has mn entries. The next two each have m entries.

```text
L_ij x_j − z_ij ≤ 0
z_ij − U_ij x_j ≤ 0
−Σ_j z_ij ≤ −l_i
 Σ_j z_ij ≤  u_i
```

The true joint distribution is feasible on simultaneous coverage. Conversely, divide positive columns by x_j. At zero mass, a stochastic column exists exactly when Σ_i L_ij ≤ 1 ≤ Σ_i U_ij, which the checker also tests. Thus the lifted constraints describe the box model without a bilinear relaxation gap.

HiGHS supplies approximate optimizers for c and −c, where c_ij = 1[j = target]. A third LP maximizes a common nonnegative slack in the displayed inequalities. Its z is rounded to integer weights near 10^14 z. The portable proof uses these weights divided by their **actual positive sum**, checking every inequality by cross multiplication. A failed witness blocks the result even if numerical optimization reported success. Thin feasible sets may therefore be rejected. Failure to find a witness does not prove emptiness.

For any λ ≥ 0 and any feasible z,

```text
cᵀz ≥ cᵀz + λᵀ(Gz − h)
    = (c + Gᵀλ)ᵀz − hᵀλ
    ≥ min_k (c + Gᵀλ)_k − hᵀλ = B(c,λ).
```

Negate SciPy inequality marginals and clip at zero before export. Store each finite binary multiplier as its exact rational pair. There is no additional grid factor on λ. The checker reconstructs coefficients by column shifts and cell corrections, independently of the optimizer's matrix builder. It returns L = max(0,B(c,λ⁺)) and U = min(1,−B(−c,λ⁻)). Bounds can be conservative, even [0,1] for a genuine uninformative proof. The checker establishes feasibility and enclosure. It does not certify optimality, model adequacy or the honesty of a sampling claim.

For a strict hypothesis θ > t use `above` exactly when L > t and `at_or_below` exactly when U ≤ t. All other verified cases are `inconclusive`. Only display uses outward rounding. A false decision implies failure of simultaneous coverage, hence its **unconditional** probability per valid analysis is at most α. No bound on the error fraction among decisive reports follows.

## Portable JSON v1

All fields are mandatory. Unknown fields and duplicate keys are rejected. UTF-8 JSON files are capped at 262,144 bytes each. Numeric tokens must be integers, excluding booleans, floats and nonfinite literals.

| Field | Meaning and limit |
|---|---|
| version, grid | `axiom/1`, 10000000000 |
| counts | Exactly `y` (length m) and `cal` (m rows of n). Each dimension 2 through 8. Nonnegative counts. Main total and each column total 1 through 32768. |
| sha256 | Lowercase hex SHA-256 of the UTF-8 encoding of `json.dumps(counts,sort_keys=True,separators=(",",":"))`. No newline. External counts are validated and compared structurally. |
| target, alpha | Zero-based column and [numerator, denominator] with 10⁻⁹ ≤ α < 1. |
| design | `fixed_multinomial` or `fresh_after_pilot`. Only inference counts enter the proof. |
| R, q | [lower, upper], each side shaped like cal or y respectively. Integer grid units in [0,D]. |
| dual | Two arrays for +c then −c, each with 2(mn+m) rational pairs. For all pairs including alpha, numerator 0 through 2^128 and denominator 1 through 2^128. |
| witness | Nonnegative integer matrix shaped like cal with total 1 through 10^15. |

Thresholds use plain decimal strings in [0,1] with a leading digit and up to 80 fractional digits. The alpha CLI uses the same syntax subject to its stricter rational limits. Supplying a matching hash does not authenticate the counts, protocol, target or alpha. Check the printed metadata against the intended question. Resource caps bound dimensions and sizes, not elapsed time for arbitrary hostile inputs.
