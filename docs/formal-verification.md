# AXIOM 0.19 · Formal certificate verification

The [0.20 extension](binomial-tails.md) proves the integer binomial test and discharges the statistical tail hypotheses for fixed designs under specified marginal laws. The counts below describe the original 0.19 run. The [0.21 proof](adaptive-verification.md) extends the result to the precommitted adaptive menu. The linked inventory and reproduction commands include subsequent stages.

[Lean project](../formal) · [Certificate data](../results/formal/fixtures.json) · [Proof inventory](../results/formal/audit.json) · [Statistical model](mathematics.md)

## What is proved

[Ordinary-event verification](verification.md) adds [posterior projection and incomplete-reference bounds](../formal/Axiom/Verification.lean). These cover the mixture and response formulas, signed contrasts, the maximum absolute gap, a hypergeometric inversion implication given the tail law and integer rejection inequality, and joint accounting given 14 tail bounds. The sampling law, the Python inversion search and acquisition integrity remain external to these proofs.

The [calibration guard](guard.md) adds a [two-look theorem](../formal/Axiom/CalibrationGuard.lean) for seven marginal count laws. It bounds both the uncertainty in historical response changes and threshold errors under an externally justified source-to-control gap.

The main result is `Axiom.Certificate.sound`. For arbitrary finite numbers of measured outcomes and prepared states, consider a certificate accepted by the Lean predicate `Valid`, a physical response and state distribution satisfying `Covered`, and any rational threshold p/q with q positive. An `above` conclusion implies that the true target fraction exceeds p/q. An `atOrBelow` conclusion implies that the true target fraction is at most p/q. An inconclusive report asserts neither inequality. The proof uses real unknowns and integer certificate data. There is no rationality assumption on the unknown population.

There are three separate questions.

1. Does at least one physical population fit the boxes? `Certificate.realizable` constructs one from the checked witness and support columns.
2. Is every compatible target fraction enclosed? `Certificate.physical` proves both endpoints from inequalities for the two signed objectives. It does not assume optimality or trust a floating-point solution.
3. How often is the true physical population covered? `false_decision_bound` proves a finite-space transfer from specified failure events and their budgets to an unconditional false-decision bound. Establishing the statistical premises of this implication remains separate work.

The [portable verifier](../standalone/verify.py) is unchanged. It parses and validates the data, checks exact tail inequalities and sampling metadata, and computes rational limits. The [bridge](../scripts/formal.py) calls this verifier before exporting a fixed collection of integers. Lean checks the mathematical statements about those integers independently. It does not parse the source JSON or verify that Python copied each field correctly. That translation is tested and must be included in the trust boundary when attributing a theorem to an external input.

## Construction

Let D be the integer probability grid, t the target column, and z a nonnegative joint table with total M > 0. Write Xⱼ and Yᵢ for its column and row totals. The conditions are homogeneous.

~~~text
Lᵢⱼ Xⱼ ≤ D zᵢⱼ ≤ Uᵢⱼ Xⱼ
lᵢ M   ≤ D Yᵢ  ≤ uᵢ M
~~~

[Model.lean](../formal/Axiom/Model.lean) shows that zᵢⱼ = Rᵢⱼ xⱼ for a covered population satisfies these inequalities with M = 1. Integer witness checks use the actual witness mass. No implicit power-of-ten normalization is needed.

[Realize.lean](../formal/Axiom/Realize.lean) handles the reverse construction. Set xⱼ = Xⱼ/M. For Xⱼ positive use Rᵢⱼ = zᵢⱼ/Xⱼ. At zero mass nonnegativity forces every entry of the column to vanish. Use a separately checked stochastic column inside the response box. The bridge builds this column starting at the lower bounds and distributing the remaining integer mass up to the upper bounds. Lean checks the result. Without this condition the lifted constraints alone could accept an impossible response column. The [counterexample](../formal/Axiom/Adversarial.lean) has an unused column whose upper bounds are all zero. The existing portable verifier already rejects it.

### Signed dual bounds

The bridge takes the least common multiple H of all multiplier denominators across the two signs. The integer tables a,b and vectors c,d encode H times the multipliers in the portable order, respectively response lower, response upper, measured lower and measured upper. Let S = HD. For a signed objective s in {S, −S} define

~~~text
shiftⱼ   = Σᵢ (aᵢⱼ Lᵢⱼ − bᵢⱼ Uᵢⱼ)
offset   = Σᵢ (cᵢ lᵢ − dᵢ uᵢ)
coeffᵢⱼ  = s 1[j=t] + shiftⱼ + D (bᵢⱼ − aᵢⱼ) + D (dᵢ − cᵢ)
~~~

[Dual.lean](../formal/Axiom/Dual.lean) requires nonnegative multipliers and k ≤ coeffᵢⱼ + offset separately for each cell. This allows conservative bounds. Multiplying by zᵢⱼ and summing gives kM ≤ Σ coeffᵢⱼ zᵢⱼ + offset M. The response penalty in each column is nonpositive by the two response inequalities. The measured penalty summed over rows is nonpositive by the two measured inequalities. The remainder is sXₜ. Hence kM ≤ sXₜ. The proof covers both signs and any table size.

[Certificate.lean](../formal/Axiom/Certificate.lean) clips the two certified numerators to L = max(0,k₊) and U = min(S,−k₋). It proves L ≤ U using the witness and L/S ≤ xₜ ≤ U/S using physical coverage. Decisions compare pS with Lq and Uq using unbounded integers. `undecided_iff` gives the exact half-open condition Lq ≤ pS < Uq. At a singleton equal to the threshold the negative conclusion takes precedence.

### Statistical boundary

[Risk.lean](../formal/Axiom/Risk.lean) sums nonnegative weights over a finite space of data outcomes. The hypotheses say that each issued certificate is valid, that simultaneous avoidance of specified bad events gives coverage, and that their masses have upper bounds summing to at most α. Every erroneous issued conclusion must lie in at least one bad event. Summing that pointwise inequality proves the bound. With weights summing to one this is an unconditional probability guarantee. It needs no independence between failure events. It gives no bound on the conditional error rate among decisive reports.

The auxiliary theorem `tail_inversion` supplies a sufficient condition for each event budget. If failure implies that the inclusive upper tail of a natural-valued statistic at the observed count has mass at most δ, the entire failure event has mass at most δ. The proof chooses the least count among failures and covers all of them with its tail. This argument allows ties and can also use reflected counts.

The theorem leaves the construction and calibration of the events to the caller. The present formalization does not prove the Clopper–Pearson tail calculation, the integer tail shortcut, adaptive spending, correctness of the Python or C implementations, optimality, calibration transfer or hardware stationarity. No learning or acquisition policy was changed. No new empirical population study was conducted.

## Reproduce

At the repository root, use the pinned Lean 4 toolchain in [lean-toolchain](../formal/lean-toolchain) with Lake and Git. The first build needs access to the pinned dependencies. Mathlib is pinned by commit and the Lake manifest also records the transitive packages. The following commands request only the Mathlib modules used here and their dependencies. With elan, run Lake from inside the formal directory so the correct toolchain is selected.

~~~sh
cd formal
lake exe cache get Mathlib.Basic.Real.Basic Mathlib.Algebra.BigOperators.Fin Mathlib.Algebra.Order.BigOperators.Group.Finset Mathlib.Tactic.Linarith Mathlib.Tactic.Ring Mathlib.Tactic.Positivity Mathlib.Algebra.BigOperators.Field Mathlib.Data.Nat.Find Mathlib.Data.Nat.Choose.Sum Mathlib.Data.Fintype.Prod Mathlib.Data.Fintype.Sum
lake build Axiom
lake env lean -DwarningAsError=true Audit.lean
cd ..
python -I -S scripts/check_formal.py
~~~

The final command checks the saved Lean instances against regenerated input, builds the project, checks named proof dependencies and compares the source inventory. The audit accepts only the standard foundations `propext`, `Classical.choice` and `Quot.sound`. Concrete acceptance and exact endpoint identities use kernel reduction. The source guard also rejects placeholders, native decision shortcuts, local axioms and unsafe definitions. This check is supplementary to kernel validation. It is not a security sandbox for third-party Lean code.

For a fresh copy of an existing proof, choose a new output path in an existing directory and run

~~~sh
python -I -S scripts/formal.py examples/certificate.json --counts examples/counts.json --threshold 0.44 --out Pilot.lean
cd formal
lake env lean -DwarningAsError=true ../Pilot.lean
cd ..
~~~

Export alone writes a claim. A successful Lean check is required to establish the claim. For an `axiom/adaptive-1` result, provide `--plan`, `--initial` and `--increment` together. The threshold is taken from the verified plan. Only the terminal certificate enters the formal enclosure proof. Since 0.21, a standalone plan that stops or refines successfully is accepted with external counts and threshold. A plan that still requires an increment is rejected. The Lean proof budget is finite and unusually large valid inputs may require more resources. A timeout is an unverified result.

### Regression records

The suite contains the original 4×4 pilot, 2×2, 3×2 and 2×3 cases, an uninformative 2×2 case and two completed adaptive examples. The pilot includes the two exact rational endpoints as thresholds and the three decimal thresholds 0.44, 0.45 and 0.51. The test at the lower endpoint is inconclusive and the upper endpoint gives at or below. Source file hashes in the bridge normalize line endings to LF. The proof digest is computed over canonical JSON.

Run `python -I -S scripts/formal.py` for a Python-only check of the generated sources, and `python -m pytest -q tests/test_formal.py` for differential and adversarial tests. The tests rebuild the residual at every simplex vertex independently of the column-shift implementation. The maintainer commands `python -I -S scripts/formal.py --regenerate` and `python -I -S scripts/check_formal.py --record` intentionally update the fixtures and proof inventory after a reviewed change.

### Validation on 2026-12-22

The local run used Windows x86-64, CPython 3.12.10, NumPy 2.3.5, SciPy 1.17.0, Lean 4.37.1 (commit `6be762c4573d467cf3159beda61a8e74cc269a36`) and Mathlib commit `58f6e1abecd1dd1ec62c854c5c1d0aa266502bcf`. The Python wheel and the development environment were installed separately. Lean sources and the export scripts live in the repository. Checking an ordinary JSON proof still requires only Python.

* Lake built the project with warnings treated as errors. A second run of `python -I -S scripts/check_formal.py` matched the saved inventory. The [audit](../formal/Audit.lean) covers 22 general theorems, 64 declarations about the seven instances and 11 adversarial or boundary declarations. All 97 used only the allowed foundations. The number of declarations measures audit scope. It has no statistical interpretation.
* The wheel reproduced the pilot and all four added fixed certificates field for field. To reproduce the latter from [their counts](../examples/formal), use `python -m axiom infer examples/formal/Square-counts.json --target 0 --alpha 0.1 --out Square-recomputed.json` and substitute Tall, Wide and Edge with targets 1, 2 and 1. Wide and Edge both give [0, 1] and an inconclusive decision at 0.5. The complete interval reflects limited information in these examples. Both witnesses passed verification.
* Separate Lean checks accepted a fresh pilot export and the completed `examples/futures/override-result.json` export. As a negative control, replacing the pilot's `lowerRaw` value 19008664306507491104 by 19008664306507491105 after export caused Lean to refute both `cert.Valid` and the exact lower endpoint identity. This change leaves the displayed six decimals unchanged. It tests an overstatement relative to the supplied dual multipliers. It does not establish the optimality of the original lower limit.
* `ruff format --check .` and `ruff check .` passed. `python -m pytest -q --tb=short -W error` passed all 549 tests, including 16 for the bridge and audit. These Python tests do not invoke Lean. Run the proof audit separately.

### Claim investigated in [0.20](binomial-tails.md)

For 1 ≤ k ≤ n and each permitted grid endpoint, the integer shortcut in the [tail test](mathematics.md#integer-tail-test) accepts only if the exact inclusive binomial tail is at most the rational error budget. At k = 0 the only accepted lower endpoint is zero. This follows from the boundary convention, since the inclusive tail there equals one. A proof for positive k needs the recurrence invariant, the bound on both truncated remainders and the exact fallback, including equality. A counterexample would be an accepted endpoint whose direct binomial sum exceeds the budget. Connecting this check to `tail_inversion` also requires monotonicity and the correct sampling law.
