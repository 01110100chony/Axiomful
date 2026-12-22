# AXIOM 0.21 · Adaptive decision risk

[Main theorems](../formal/Axiom/AdaptiveRisk.lean) · [Proof inventory](../results/formal/audit.json) · [Design checks](../results/formal/adaptive.json) · [Tail comparisons](../results/formal/tails.json) · [Operating contract](adaptive-method.md)

## What is established

Fix a target state t and a rational threshold p/q with q > 0. Let x be a probability distribution over d prepared states and R an m by d column-stochastic response, with at least two measured outcomes. An incorrect decisive report means either reporting above when xₜ ≤ p/q or reporting at or below when xₜ > p/q. An inconclusive result makes no assertion. The probability space is finite, with nonnegative weights summing to one.

Under the assumptions below, `Axiom.Adaptive.adaptive_risk` proves

~~~text
Pr(a report is issued AND its conclusion is incorrect) ≤ α.
~~~

This is an unconditional frequentist error bound. It does not bound the conditional error probability among decisive results, among successful optimizations, or given a particular action. An analysis can have small unconditional error and rarely decide. The theorem places no lower bound on power and does not assert that the chosen action maximizes the probability of resolving the question.

The stronger theorem `simultaneous` bounds the probability that **any** admissible certificate at an allowed look would yield a wrong conclusion. The selection rule can depend on counts, diagnostics or simulation outputs. No model of forecast accuracy is used. The operational policy makes its choice from baseline information. A mathematical union over all supported designs does not establish that the implementation respected the chronology.

## Fixed menu and assumptions

Precommit the family error α, baseline sizes, one possible extension per stream, prices, protection mode, region rule, target and threshold. A stream is the main sample or one calibration column. The potential measurement and calibration increments are represented on the same probability space, even though the selected action observes at most one block. For each stream there is one baseline array K and one potential increment Δ. No fresh draw after selection is allowed to replace either array.

| Action | Main statistic | Calibration column j | Family allowance used for the submitted box |
|---|---|---|---|
| Stop | K₀ | Kⱼ | min(βM, βC) |
| Refine | K₀ | Kⱼ | min(βM, βC) |
| Measure | K₀ + Δ₀ | Kⱼ | βM |
| Recalibrate | K₀ | Kⱼ + Δⱼ | βC |

The [menu and law](../formal/Axiom/TwoPrefix.lean) use exactly these additions. For every allowed prefix and category, the scalar count has support from zero to its fixed size and the binomial mass function at the true parameter. The parameter is (Rx)ᵢ for a measurement and Rᵢⱼ for a calibration. These are assumptions about potential counts **before** selecting a branch. They allow dependence between the short and long counts. In particular the extended count includes the baseline. Independence of multinomial rows is unnecessary.

The physical interpretation requires stationary sampling and representative calibration. Recalibration here collects additional observations of the existing response. An instrument adjustment that changes R violates that interpretation. The proofs take the required marginal laws as premises. They do not derive these laws from a hardware model or certify the provenance of a file.

### Priorities and conditioning

The uniform design uses share 1/m for each row. A prioritized design assigns 3/4 to one row and 1/[4(m−1)] to each other row. The selected row for each stream is frozen across all looks. The [spending proof](../formal/Axiom/Spending.lean) shows these shares sum to one. The per-side allowance for row i is β times its share divided by 2(d+1).

A constant label suffices for uniform or externally fixed focus. For a cross-selected priority, each label must be independent of each protected potential count in its own stream. In particular, independent full streams and a priority computed exclusively from other streams' baseline data suffice. [Strata.lean](../formal/Axiom/Strata.lean) proves preservation of the factorization under any function of independent external data. The proof conditions separately on each protected stream's own label, handles zero-probability strata without division by zero, and then integrates. It never conditions jointly on all labels. Label choices may be mutually dependent.

### Spending and proof of simultaneous coverage

The [integer allocation](../formal/Axiom/RationalPlan.lean) is proved equal to the real-valued allowance used by the statistical theorem. With the two fixed investments N and cΣKⱼ expressed in a common price unit, the default assigns 25 out of 50 parts to measurement. Weighted protection gives 49 parts to the cheaper initial investment when the more expensive one is at least twice as large. The other branch receives one part. The two shares always sum to α. With α = 0.05 the asymmetric allowances are 0.049 and 0.001. These are error budgets, independent of how often an action is selected.

For each potential scalar count, define an extreme event when either its inclusive tail at the true probability or the reflected tail is at most the corresponding branch allowance. The [binomial proofs](binomial-tails.md) imply that a checked endpoint excluding the truth triggers this event. The event is defined without reference to a solver, certificate or action.

1. Tail inversion bounds each side. Summing both sides and all rows conditionally costs at most β/(d+1) per stream. Integrating and summing over streams costs at most β per branch.
2. At the baseline, charge each main row to the calibration branch and each calibration row to the measurement branch. These are the branches retaining each initial statistic. The baseline uses the smaller budget with the same priority label. Any exclusion therefore triggers an already charged event. There is no third expenditure and no requirement that two independently rounded boxes be nested.
3. Union over the two branches costs at most βM + βC = α. Outside that union, every admissible box contains the physical truth. [Certificate soundness](../formal/Axiom/Certificate.lean) then rules out an incorrect report.

### Numerical refinement

[Refinement.lean](../formal/Axiom/Refinement.lean) proves that two admissible signed dual improvements on a common scale can be combined by retaining the stronger bound for each sign. This preserves validity and computes the intersection after clipping. A one-sided update reuses the other dual. The certificate box is unchanged, so its statistical check is identical for stop and refine. Further numerical work on that same box does not introduce a new sample size. This argument cannot justify requesting additional observations.

The [exporter](../scripts/formal.py) now accepts a completed baseline plan with independent counts and a pinned threshold. For a decisive refinement it substitutes the verified improving dual and reconstructs both exact endpoints. It refuses a pending request. For an acquisition result it continues to require the plan, original counts and increment. A successful Lean check of an exported report proves the enclosure for the supplied integers. Establishing the sampling premises remains a separate responsibility.

## Negative controls

The [kernel controls](../formal/Axiom/AdaptiveControls.lean) count the paths of 11 fair coin tosses by successes in blocks of five and six. Reject at five or eleven if the inclusive upper tail under the fair-coin null is at most the per-look allowance. There are 2,048 equally weighted paths.

| Per-look allowance | Rejected paths | Null rejection probability |
|---|---:|---:|
| 1/20 | 109 | 5.322265625% |
| 1/40 | 12 | 0.5859375% |

The first rule exceeds 5%. The second is conservative for these sample sizes. The enumeration concerns a one-sided test with two looks. It is not an estimate of AXIOM's error on a detector. A second formal counterexample shows why a priority obtained from the protected fair coin itself need not be independent of that observation. The [regional study](regions-method.md#an-unsafe-selection-rule) gives a separate example of the impact on box coverage.

## Validation on 2026-12-22

Windows x86-64, CPython 3.12.10, NumPy 2.3.5, SciPy 1.17.0, Lean 4.37.1 and the pinned Mathlib revision in the [Lake manifest](../formal/lake-manifest.json) were used. The build treats warnings as errors.

| Check | Outcome |
|---|---|
| Kernel declarations in the [audit](../formal/Audit.lean) | 236, including 36 new general results, nine controls and 40 declarations for five additional reports |
| Permitted foundations | Only propext, Classical.choice and Quot.sound |
| Saved enclosure proofs | 12 reports and 16 threshold cases |
| Tail differential test | 3,559 matches across Lean, the Python verifier and independent integer polynomial evaluation |
| Adaptive comparison | 3,400 matched coordinates from 87 distinct plans and 83 terminal results |
| Python suite | 586 passed with warnings as errors |
| Packaging | Editable and wheel installations passed dependency checks |

The [design comparison](../scripts/check_adaptive.py) reads 90 saved plan files, deduplicates by canonical digest and checks every saved acquisition result against a matching standalone plan. The 87 distinct plans contain 45 calibration requests, 38 measurement requests, three refinements and one stop. Region counts are 19 uniform, two fixed focus and 66 cross. For each baseline and each acquisition result, it records the sample size and per-tail rate used by the portable box checker. The [Lean driver](../formal/CheckAdaptive.lean) obtains these quantities from the planned design, including rational costs, calibration caps, the charged prefix, and the initial priority. Comparisons use exact fractions. Both directions of weighted protection and the symmetric split occur. The source digests and input and output checksums are retained. These checks are deterministic regressions. Counts of files, coordinates and theorem declarations have no interpretation as independent experimental replications.

The two [weighted examples](../examples/protection) use the same initial counts and the existing increments for the two actions. They use cost 1 for calibration selection and cost 4 for measurement selection, a budget of 8,192 and α = 0.05. The installed wheel reproduced the calibration result field for field. The portable verifier matched the plan, baseline and increment. The interval moved from [0.431485, 0.518420] to [0.441458, 0.494963], rounded outward. Both were inconclusive at 0.45. The two successful one-sided refinement examples use constructed thresholds. They check the arithmetic and say nothing about the frequency of useful refinements.

## Reproduction

Follow the [Lean setup](formal-verification.md#reproduce). Run from the repository root. The first command builds the project and repeats all three comparisons. The second repeats just the adaptive comparison after the build.

~~~sh
python -I -S scripts/check_formal.py
python -I -S scripts/check_adaptive.py
python -m pytest -q -W error --tb=short
~~~

The portable command below checks one completed adaptive example using only Python. The other commands export a same-box refinement to a fresh path and check its enclosure in Lean.

~~~sh
python -I -S standalone/verify.py examples/protection/calibrate-result.json --plan examples/protection/calibrate-plan.json --initial-counts examples/counts.json --increment examples/adaptive/calibrate-increment.json
python -I -S scripts/formal.py examples/triage/lower-plan.json --counts examples/counts.json --threshold 0.4403990839742102 --out Refined.lean
cd formal
lake env lean -DwarningAsError=true ../Refined.lean
cd ..
~~~

To reproduce the two new examples with the package installed, use a fresh output directory. For the measurement case add `--calibration-cost 4` to the plan command and use `measure-increment.json` at completion.

~~~sh
python -m axiom plan examples/counts.json --target 3 --threshold 0.45 --budget 8192 --protection weighted --out run/weighted-plan.json
python -m axiom finish run/weighted-plan.json examples/adaptive/calibrate-increment.json --out run/weighted-result.json
~~~

## Scope and next question

No acquisition score, statistical threshold or portable verification rule changed. Parsing, data collection, the Python/C implementations, actual independence of the sources and conformance of real executions to the menu remain outside the kernel. Repeating acquisition with new increments until a decision is obtained, redefining the menu from observed counts, or transferring this bound to a drifting detector is unsupported. The separate fresh-after-pilot design is outside this theorem.

[AXIOM 0.22](generator-drift.md) derives these marginal and independence premises from independent stationary categorical streams in Lean. It also tests a specified failure of calibration transfer at fixed spending, proves a guard under bounded replacement and quantifies the resulting loss of decisions.
