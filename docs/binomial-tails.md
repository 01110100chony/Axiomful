# AXIOM 0.20 · Binomial tail verification

The [0.21 Lean proof](adaptive-verification.md) covers the fixed two-prefix adaptive menu, including the conditions on cross-selected priorities. The results and counts below describe the original stage.

[Proof inventory](../results/formal/audit.json) · [Differential checks](../results/formal/tails.json) · [Certificate proofs](formal-verification.md) · [Model assumptions](mathematics.md)

## Result

For a fixed sample size n, observed successes k from 0 through n, a grid point a/D with 0 ≤ a ≤ D, D > 0, and a rational allowance δ = u/v with 0 ≤ u < v, define b = D − a. The probability of observing at least k successes at this grid point is

~~~text
wⱼ = choose(n,j) aʲ bⁿ⁻ʲ
T  = Σⱼ₌ₖ…ₙ wⱼ
P  = T / Dⁿ.
~~~

[Grid.lean](../formal/Axiom/Grid.lean) proves `portable_iff` for the executable Lean test. It accepts exactly when

* k = 0 and a = 0, or
* k > 0 and T v ≤ Dⁿ u.

Equality passes. The first branch matters. With k = 0 the inclusive tail is one even at a = 0. The zero lower bound can never exceed a physical probability. This boundary convention was already correct in Python. For k > 0 the tail at a = 0 is zero. At a = D it is one. For an upper endpoint H/D the verifier tests n − k successes and (D − H)/D, including the all-successes boundary.

The theorem uses the portable constants 2¹¹² and 2²⁴. The underlying equivalences `check_iff` and `grid_iff` hold for arbitrary positive normalization and any natural cutoff. The certificate check compares exact rational probabilities. Floating-point quantiles can suggest endpoint candidates but have no authority to establish the inequality.

## How the proof works

1. [Binomial.lean](../formal/Axiom/Binomial.lean) proves normalization by the binomial theorem, symmetry under j ↦ n − j, the complement at n − k + 1 and the adjacent-weight identity. That shift by one keeps the observed count inside the inclusive tail.
2. [Sweep.lean](../formal/Axiom/Sweep.lean) proves directed integer rounding and a bound on omitted weights. The recurrence starts at mode m = floor((n + 1)a/D). On the ascending index sweep, let t = (n − j)a and s = (j + 1)b. Then wⱼ₊₁ s = wⱼ t. The lower update is floor(lo t/s) and the upper update is floor((hi t + s − 1)/s). For W = wₘ and scale S the invariant is lo W ≤ S wⱼ ≤ hi W. It avoids division by a real mass. On either outward sweep t ≤ s, including ties. Once hi is at or below the cutoff, r unvisited entries contribute between zero and r hi in scaled units. Charging all of this allowance to the tail is safe even if some omitted counts are outside it.
3. [TailCheck.lean](../formal/Axiom/TailCheck.lean) proves both sweeps start on the decreasing side, using n − m and swapped probabilities for the reflected side. Each estimate includes the central entry exactly once. The proof bounds the total Z and tail T with the same scale. If T_hi v ≤ Z_lo u, acceptance is sound. If Z_hi u < T_lo v, rejection is sound. Otherwise the shorter exact sum decides. The adjacent identity proves the integer divisions in this fallback have no remainder. The direct and reflected routes agree for all allowed counts.
4. [BinomialLaw.lean](../formal/Axiom/BinomialLaw.lean) connects the integer polynomial to the probability mass function over real parameters. Pascal's identity decomposes the next tail into two neighbouring tails. The lower threshold has the larger tail. Induction therefore gives monotonicity in the success probability on [0,1].
5. [Sampling.lean](../formal/Axiom/Sampling.lean) starts with binomial point masses on a finite sample space. It derives the tail law and the law for the reflected statistic. If the reported lower endpoint exceeds the truth p, monotonicity implies the observed inclusive tail at p is at most δ. The existing [tail inversion proof](../formal/Axiom/Risk.lean) bounds the mass of all such failures by δ, allowing ties. The argument also covers endpoints widened using other observations.
6. [Coverage.lean](../formal/Axiom/Coverage.lean) combines the two failures per coordinate and calls the existing certificate soundness theorem. With m outcomes and d states, `uniform_budget` proves that assigning α / [2(md + m)] per side spends α in total. Fixed unequal allocations are also possible if their sum is within budget.

## What the statistical guarantee covers

`Axiom.Binomial.fixed_design` bounds the weight of outcomes on which an issued decision contradicts the true threshold statement. Take nonnegative weights summing to one for a probability interpretation. It requires a physical response and state distribution, fixed trial counts and error budgets, and the binomial marginal law of each measured count and calibration count. For each issued outcome it requires a valid certificate and the two checked endpoints per coordinate. Under those premises the probability of a false issued decision is at most α. No independence between categories is used. The theorem allows abstention and makes no guarantee about the error fraction conditional on deciding.

The proof does not infer a sampling law from a JSON file or prove instrument stability. The theorem has no data-dependent choice of budgets or sample sizes. Adaptive stopping, spending over repeated looks and cross-selected regions need additional arguments. A check of all terminal tail values in an adaptive example is an arithmetic check only. No acquisition policy changed.

## Evidence and limits of the implementation comparison

The kernel checks the Lean definitions and proofs. The Lean implementation computes the total and selected sums in two applications of the same bounded sweep. Python accumulates both in one loop. At production settings the initial scale exceeds the cutoff, so testing the cutoff before visiting the next entry agrees with testing it immediately after the previous update. Stress runs may deliberately truncate at the mode. The Lean proof covers even that case.

The [portable verifier](../standalone/verify.py) remains independent. The [comparison script](../scripts/check_tails.py) sends integer tuples to [CheckTails.lean](../formal/CheckTails.lean) and compares the executed Lean answers, portable Python answers and an independent integer polynomial evaluation. Up to n = 32 the oracle directly evaluates every term with Python's `comb`. For larger n it generates integer binomial coefficients and combines polynomial halves using powers of a and b. There is no cutoff or use of the shorter complement in this oracle. The [Python tests](../tests/test_binomial.py) check both oracle paths against direct sums and compare the exported tuples with the actual calls of `check_primal`, including the two regional examples.

These comparisons exercise the translation and executable behaviour. They do not formally verify the Python or C source, the Lean runtime, the JSON parser, or the provenance of the observations. The ten [kernel examples](../formal/Axiom/TailExamples.lean) use reduction, including a two-mode distribution, equality through both exact branches and neighbouring grid points. They are separate from the executable comparisons.

### Local validation on 2026-12-22

The toolchain was Lean 4.37.1 with pinned Mathlib, Windows x86-64 and Python 3.12.10. The [audit](../formal/Audit.lean) checks 151 named declarations, including 44 new general results and 10 new concrete propositions. Only `propext`, `Classical.choice` and `Quot.sound` are permitted. The build treats warnings as errors.

| Comparison group | Cases |
|---|---:|
| Sample sizes 1 through 12, grid extremes, equality and neighbouring rational budgets | 2,646 |
| Reduced precision and varied cutoff in Lean | 531 |
| All terminal tails of seven saved examples | 178 |
| Sample size 32,768 | 4 |
| **Total** | **3,359** |

All answers matched. The Lean routes comprised 731 boundary cases, 449 early acceptances, 835 early rejections and 1,344 exact sums. There were 468 positive-count equalities within this suite. These are deterministic checks, with some repeated tuples, and have no interpretation as independent experimental replicates. The installed wheel reproduced the exact pilot endpoints. Of its 40 tails, 39 passed the early test and one used the boundary convention. An external count mismatch was rejected.

The full Python suite passed 564 tests with warnings treated as errors, including 15 new checks. Ruff passed formatting and lint checks. The wheel and editable installation both passed dependency checks. A separate run of the audit without record mode matched the saved results and source hashes.

## Reproduce

Start at the repository root. Use the [pinned toolchain and cache instructions](formal-verification.md#reproduce). The first command compiles all proofs, audits the dependencies, repeats the comparisons and checks both recorded inventories.

~~~sh
python -I -S scripts/check_formal.py
python -I -S scripts/check_tails.py examples/certificate.json --counts examples/counts.json --threshold 0.44
python -I -S scripts/check_tails.py examples/futures/override-result.json --plan examples/futures/override-plan.json --initial examples/futures/override-counts.json --increment examples/futures/override-increment.json
python -m pytest -q -W error --tb=short
~~~

A separate `python -I -S scripts/check_tails.py` repeats only the comparisons after a successful build. The optional certificate mode validates the source and its required external inputs before extracting terminal tails. The maintainer command `python -I -S scripts/check_formal.py --record` replaces the two audit inventories after a reviewed change. The Lean source, comparison driver and fixtures are repository tools. The Python wheel and portable verifier work without Lean.

## Next question

Can the same unconditional guarantee be proved for the adaptive policy when the initial counts determine the next acquisition and the allocation of tail budgets? A proof needs to distinguish the marginal guarantee for the initial experiment from conditional guarantees for genuinely fresh samples, and to account for all allowed looks.
