# AXIOM 0.22 · What can a transferred calibration establish?

[Protocol](../experiments/drift/PROTOCOL.md) · [Designs](../experiments/drift/protocol.json) · [All risks](../results/drift/risks.csv) · [Crossings](../results/drift/summary.json) · [Independent checks](../results/drift/audit.json) · [Lean audit](../results/formal/audit.json)

A calibration can pass every arithmetic check and still describe the wrong population at measurement time. In the primary binary stress test a 3% probability of replacing the underlying state by state 0 raises the probability of a false conclusion to **6.1190%**, above the 5% family budget. The stationary control has error **0.07745%**. This tests transfer from calibration to use in one specified physical model.

![Original and guarded risks first exceed 5% at tested replacement levels of 3% and 9%, respectively.](../results/drift/risk.svg)

The new proofs connect the [adaptive decision theorem](adaptive-verification.md) to a categorical sampling process. They also establish what can be protected if an external upper bound on state replacement is available. The ordinary CLI and portable verifier still use the stationary interpretation. The guard is an experimental postprocessing rule.

## From individual observations to an adaptive risk bound

Use a fixed probability vector $x$ over $d$ states and a nonnegative $m \times d$ response $R$ whose columns each sum to one. Require $m\ge 2$. The main stream has categorical law $Rx$ and each calibration stream $j$ has law $R_{\cdot j}$. The Lean stream identifiers are `none` and `some j`. All paths have a common finite length $N$ large enough for each precommitted baseline plus its possible extension. Unused observations integrate out. Writing $p_s$ for each stream law, the mass of a complete world is

$$
w(\omega)=\prod_s\prod_{u=0}^{N-1} p_s(\omega_{s,u}).
$$

This finite product **assumes** independent streams and independent draws with constant law within a stream. It supplies sufficient conditions for the more general marginal formulation in 0.21. Counts of different categories share each draw. The extended prefix reuses the baseline.

| Module in namespace `Axiom.Generator` | Main proof step |
|---|---|
| [ProductLaw](../formal/Axiom/ProductLaw.lean) | Prove nonnegativity and normalization. Exchange one coordinate with an independent copy to factor any event invariant to changing that coordinate. This works with zero-mass atoms. |
| [TrialLaw](../formal/Axiom/TrialLaw.lean) | Count hits on a categorical path. A hit or miss on the next draw factors from the prefix. The resulting Pascal recurrence proves the binomial mass for every admissible prefix and count. |
| [Stationary](../formal/Axiom/Stationary.lean) | Derive both potential count laws. Mask the entire protected stream before choosing its priority from baseline counts. Prove `design_law` and then `stationary_risk`. |
| [Drift](../formal/Axiom/Drift.lean) | Prove conservation of probability under mixing, linearity of the measured law, the guard inequalities and `guarded_risk` for the original target. |
| [Ambiguity](../formal/Axiom/Ambiguity.lean) | Prove equality of complete observation laws for the matched protocol pair and bounds on decisive reports for indistinguishable populations. |

For category $i$, count $K_n$ and $p=p_s(i)$, the recurrence is

$$
P(K_{n+1}=k)=(1-p)P(K_n=k)+pP(K_n=k-1).
$$

The second term vanishes at zero. The proof handles $p=0$ and $p=1$. No independence of category counts or of nested looks is required. At the stream level, changing the protected path leaves its own priority label unchanged. The resulting factorization gives the independence needed for each potential prefix. Labels can use all other baseline counts.

Fix the menu, family allowance, spending inputs, target and threshold before observing data. Every issued report must have a valid certificate, the agreed target and tail checks charged to the appropriate prefix. Then

$$
P(\text{issued and scientifically wrong})\leq\alpha .
$$

This holds across stopping, refining the same box, measuring and recalibrating. Filtering to successful, decisive or action-specific runs can change the error rate. Lean checks the abstract report and probability arguments. The data source, physical assumptions, solver, file parsing and Python-to-Lean translation remain outside this proof. The result does not authorize repeated new looks.

## A controlled failure of calibration transfer

For each main observation independently, replace the original state by a draw from a fixed probability vector $y$ with probability $\delta$. Both main prefixes share this mechanism. Calibration continues to probe the original columns of $R$. Thus the main law becomes

$$
R z,\qquad z=(1-\delta)x+\delta y .
$$

Equivalently the response in use has columns $(1-\delta)R_{\cdot j}+\delta Ry$. The data have exactly the law of a stationary experiment with population $z$. AXIOM's unmodified interval therefore targets $z$ here. The scientific question concerns $x$. Even perfect knowledge of the calibration matrix cannot settle that discrepancy.

Suppose an **external** argument supplies $0\leq\delta\leq\rho<1$. For a fixed threshold $t\in[0,1]$ and target coordinate $a$, use the verified limits for $z_a$ as follows.

| Report about $x_a$ | Condition |
|---|---|
| Above | $L>t+\rho(1-t)$ |
| At or below | $U\leq (1-\rho)t$ |
| Inconclusive | Neither condition holds |

For $x_a\leq t$, maximizing over the replacement population gives $z_a\leq t+\rho(1-t)$. For $x_a>t$, nonnegative replacement mass gives $z_a>(1-\rho)t$. The strictness on opposite sides matters at equality. A wrong guarded decision therefore implies a coverage failure for $z$. The existing simultaneous event bounds its probability by $\alpha$. The proof allows arbitrary finite dimensions with $m\ge2$ and arbitrary replacement populations. The stress test sets $\rho=0.05$ and $t=0.50$, hence limits of 0.525 and 0.475. The numerical equality of $\rho$ and $\alpha$ is incidental.

### Why abstention can be unavoidable

The following pair occurs **on the predeclared grid**. This identical-law analysis was added after enumeration to explain the result.

| Population at source | Main replacement | Effective target probability | True answer |
|---|---|---|---|
| 50% in state 0 | 4% toward state 0 | 52% | At or below |
| 52% in state 0 | None | 52% | Above |

`protocol_pair` proves equality of the full observation laws for any common binary-state response, even with more than two readout categories. Calibration, all future counts in the menu and all derived decisions share the same distribution. In the large design the probability of a correct above report in the second world is exactly the probability of a false above report in the first, **17.1212%**.

Under a common observation law and the same reporting rule, every issued decisive answer is wrong in at least one world. `common_law_limit` proves that controlling each world's error at $\alpha$ bounds the probability of issuing **any** decisive report by $2\alpha$. At 5% this forces at least 90% of runs to end without a decision, including any failures. For the guard, both interpretations share one good coverage event. On that event the answer must be consistent with both worlds. `guarded_limit` bounds the probability of any decision by $\alpha$ when the true and mixed answers differ within the assumed budget. These upper bounds do not imply that this rule is optimal. A new observable that distinguishes the two worlds changes the premise.

## Exact experiment

The [written protocol](../experiments/drift/PROTOCOL.md) and parameters preceded generation of decision maps. Calibration is the identity, giving deterministic observations for each prepared state. Inference receives the finite counts and still accounts for calibration uncertainty. The policy is `triage` with uniform regions, symmetric protection and unit costs. For $n$ initial main observations, the budget allows $n$ extra main observations or $n/2$ extra calibrations of each state. One extension is available. The guard leaves acquisition unchanged.

| Design | Initial main | Initial calibration per state | Stop counts | Measure counts | Recalibrate counts | Distinct pooled counts |
|---|---:|---:|---:|---:|---:|---:|
| Small | 512 | 128 | 424 | 79 | 10 | 591 |
| Large, primary | 2,048 | 512 | 1,894 | 145 | 10 | 2,193 |
| Scarce calibration | 2,048 | 48 | 1,672 | 0 | 377 | 0 |

These are numbers of count values, each with its own probability. For example, at the stationary boundary in the large design, measuring has probability 99.8651% despite accounting for 145 of 2,049 initial counts. None of the 4,611 initial counts selected refinement. There were no solver or verification failures across the maps. Each additional calibration is deterministic. There are 397 calibration completions and 2,784 distinct measurement completions.

The protocol uses $x_0$ of 48%, 50% and 52%, both destinations and 16 replacement levels through 30%. Both directions are compared at zero and counted once, yielding $3\times3\times(1+2\times15)=279$ cases. No sampling seed or Monte Carlo interval is involved.

1. [Generate](../experiments/drift/generate.py) the action for each baseline count through the public plan interface. Verify the plan against the input. For each distinct terminal solve, finish and verify against the plan, baseline and increment. Cache a measured interval by pooled count within each fixed design. The main and calibration sizes, target, uniform region, spending rule, solver settings and pooled counts determine the terminal optimization. Alternative histories yielding the same count are checked at the boundaries. The cache stores endpoints. Reproduction regenerates their proofs.
2. [Integrate](../experiments/drift/evaluate.py) with exact integer weights. If $q=u/v$ is the main readout probability, the numerator for $k$ successes is $\binom{n}{k}u^k(v-u)^{n-k}$ over $v^n$. For measurement, combine the initial and independent extension counts and sum contiguous ranges of equal terminal decisions with integer prefix sums. Other actions integrate out the unused extension. Keep failures in the denominator. Check mass partitions, equality at zero drift, matching observable laws, conservativeness and the guarded ambiguity bound. Compare error to $\alpha$ before rounding. The CSV stores probabilities rounded once to 12 decimals. A displayed zero can be a positive probability below display resolution.
3. [Audit](../experiments/drift/audit.py) the table by uncompressed vector convolution with SciPy binomial probabilities and a separate inversion of the contamination model. Absolute tolerance for this secondary numerical cross-check was $3\times10^{-11}$. The maximum discrepancy against the rounded table was $5\times10^{-13}$. The audit repeated 46 baseline plans, 36 measurement completions and 18 calibration completions around transitions. The independent calculation checks integration. Both paths share the public policy and verifier.

## Results and cost of protection

The table reports **probabilities of a false decision** at the previous grid point and first point strictly above the 5% risk allowance. The target is at the strict boundary and replacement is toward state 0. All values are percentages.

| Design | Original, previous | Original, first over | Guard, previous | Guard, first over |
|---|---:|---:|---:|---:|
| Small | 7% → 3.616% | 8% → 6.334% | 12% → 1.241% | 15% → 6.329% |
| Large | 2% → 1.712% | 3% → 6.119% | 8% → 2.177% | 9% → 5.893% |
| Scarce | 3% → 3.564% | 4% → 8.834% | 8% → 3.952% | 9% → 9.637% |

The primary criterion was met. At 3% replacement the effective probability is 51.5%, a 1.5 percentage point shift. At 5% replacement the original and guarded errors are **36.745%** and **0.03615%** respectively in the primary design. Across all nine stationary controls, the largest original error is 0.07861%. Across all 99 cases within the assumed replacement budget, the largest guarded error is **0.09195%**, in the scarce design at the boundary with 5% replacement toward state 0. All observed guard crossings lie outside its assumed range. No value between grid points was estimated.

For a true target of 52% with replacement toward state 1, the first original crossing is 12% in the small design, 7% in the large design and 8% with scarce calibration. The 48% case toward state 0 gives the same crossings. For the other directions there is no original crossing on the grid. The full [table](../results/drift/risks.csv) reports actions and outcomes separately. Changes in the designs affect both sample size and action probability. This comparison cannot identify the causal benefit of recalibrating instead of measuring.

At stationarity, the cost is substantial even away from the tie. For either 48% or 52% true probability the observed results agree to the displayed precision.

| Design | Correct under original rule | Correct under guard | Loss of all decisions in percentage points |
|---|---:|---:|---:|
| Small | 0.52588% | 0.00198% | 0.52443 |
| Large | 17.12120% | 0.00632% | 17.11491 |
| Scarce | 8.83381% | 0.01803% | 8.81582 |

The loss column includes decisions of both signs, correct or incorrect. In the large design with 52% target, the guard leaves about 99.99368% inconclusive. This cost and the lack of an externally justified replacement bound are reasons to leave the guard disabled in ordinary inference.

## Reproduction and scope

The recorded runs used Windows AMD64, CPython 3.12.10, NumPy 2.3.5 and SciPy 1.17.0. The package version is 0.22.0. Lean 4.37.1 and the [pinned Mathlib](../formal/lakefile.toml) are unchanged. The Lean inventory includes 32 new named results, 268 in total. The audit allows only `propext`, `Classical.choice` and `Quot.sound`. It also repeated 3,559 tail comparisons and 3,400 coordinate checks on 87 plans and 83 results. Those fixtures exercise the existing translation and spending code. The drift maps have their own independent checks above. A second complete local generation reproduced all seven files in [results/drift](../results/drift) byte for byte.

From the repository root, check the existing maps and figure with the standard library.

~~~sh
python -I -S experiments/drift/evaluate.py results/drift
python -I -S experiments/drift/plot.py results/drift
~~~

For a fresh run use a new output directory. Install the package in a virtual environment as described in the [README](../README.md#recompute-from-counts). The last command also requires the [Lean setup](formal-verification.md#reproduce).

~~~sh
python -m experiments.drift.audit results/drift
python -m experiments.drift.generate --out run/new-drift
python -I -S experiments/drift/evaluate.py run/new-drift --record
python -m experiments.drift.audit run/new-drift --record
python -I -S experiments/drift/plot.py run/new-drift --record
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

Compare the protocol and map hashes in the two `summary.json` files and compare the risk tables. A platform-specific solver can produce a different valid endpoint. Investigate any discrepancy before comparing conclusions. The exact probabilities are conditional on the saved deterministic decision maps and the specified laws. They are independent of numerical binomial CDF approximations.

This is a deliberately restricted binary example. Identity calibration isolates transfer failure. It does not establish error rates on a device, tolerance to arbitrary changes of response, latent time dependence, mislabelled calibration states or missing detection events. The formal model holds the replacement distribution constant across main draws. A replacement probability chosen from the same data without additional protection has no guarantee here.

**Follow-up in [0.23](paired-controls.md).** Interleave known control states through the same path as the main sample, under the same replacement mechanism. Test whether those additional observations can bound transfer error tightly enough to recover decisions at a fixed total cost. Preallocate error to the control bound and the final certificate, compare against the fixed guard and include a negative control where the two paths differ. Extra calibration on an unaffected path cannot separate the matched worlds.
