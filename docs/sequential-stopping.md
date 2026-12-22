# AXIOM 0.25 · When can we stop measuring?

[Prospective design](../experiments/sequential/PROTOCOL.md) · [Parameters](../experiments/sequential/protocol.json) · [Results](../results/sequential/summary.json) · [All 42 comparisons](../results/sequential/risks.csv) · [Audit](../results/sequential/audit.json) · [Reversal trajectory](../results/sequential/crosscheck.json) · [Lean inventory](../results/formal/audit.json)

**In the gradual-drift experiment at a true probability of 55%, stopping on the first crossing cut the mean observation count from 5,120 to 1,489.53.** Early stopping also increased the chance of error close to 50%. At the boundary under noisy periodic response the sequential error rate was 3.580%, compared with 0.735% at a single final look. Keep the fixed test available for experiments where false decisions cost more than additional measurements.

![Savings for gradual drift and a response driven by the previous score, with error rates at the boundary for five valid detector mechanisms](../results/sequential/comparison.svg)

## What the guarantee means

This experimental command answers one binary question about a fixed source probability $x$ of state 0. Is $x>1/2$? A run can end with `above`, `at_or_below` or `inconclusive`. Before stopping, the only action is `continue` and the decision field is null. It supplies no confidence interval for $x$. The original multinomial certificate and the measure, recalibrate and refine policy are unchanged.

For any chosen finite cap, the probability of **ever issuing a wrong decisive answer in one run** is at most 5% under the conditional assumptions below. All runs count, including inconclusive ones. In the noisy periodic case at $x=1/2$, 1,173 of 32,768 runs were wrong, but among the 2,286 decisive runs the wrong fraction was **51.31%**. The guarantee gives neither a conditional error rate among decisions nor a 95% posterior probability for a particular answer. It does not combine multiple runs, restarts, targets, thresholds or selectively published results.

### Design and stopping rule

Select a private randomized schedule before observing data. In each ten-slot cycle choose distinct positions for controls A (state 0) and B (state 1) uniformly from 90 ordered pairs, independently of observed history. Assign the remaining eight slots to the unknown source Q. Preserve the original order and use all readouts. Let $Q_i$ be the number of zero readouts for unknowns and $A_i,B_i$ the indicators for zero on their controls.

$$
S_i=Q_i-4(A_i+B_i),\qquad
W_t^{\pm}=\prod_{i=1}^t(1\pm S_i/16),\qquad W_0^\pm=1 .
$$

After each **complete** cycle test both capitals. Stop on the first $W_t^+\ge20$ or $W_t^-\ge20$, with the corresponding upper or lower verdict. If neither has crossed by cycle 512, end inconclusively. A first hit exactly at the cap still decides. Both cannot pass at the same time because each pair of factors has product $1-S_i^2/256\le1$. Opposite crossings at different times are possible. The chronological scores matter even when two paths have identical final products.

The [0.24 fixed analysis](temporal-response.md) inspects only cycle 512. The comparison continues each synthetic path past the sequential stop to compute the fixed verdict on the same potential observations. A live sequential run must stop at its first hit. Discarding a suffix from a run selected after looking at the end does not recreate that protocol.

## Proof and scope

Write $h$ for the complete observed history just before a new cycle. The only statistical requirement used by [the directional theorem](../formal/Axiom/SequentialRisk.lean), beyond a normalized nonnegative finite transition law and $-8\le S\le8$, is the conditional sign

$$
x\le1/2\Rightarrow \mathbb E[S\mid h]\le0,\qquad
x>1/2\Rightarrow \mathbb E[S\mid h]\ge0 .
$$

A sufficient physical model is [LocalLaw](../formal/Axiom/TemporalRisk.lean) at every history. Conditional on $h$, the ordered control placement is uniform. At slot $j$ the probabilities of readout zero given its role are $a_j(h)$ for A, $b_j(h)$ for B and $xa_j(h)+(1-x)b_j(h)$ for Q. The sum of the ten contrasts $a_j(h)-b_j(h)$ must be nonnegative. Responses may depend on previous observations, vary by slot and have dependent readouts within the cycle provided these conditional marginals hold. Fresh assignment information must not cause role-specific distortions that violate this relation. Conditioning here is on observed history, excluding the future schedule. A deterministic public schedule does not by itself establish this conditional law.

The earlier one-cycle calculation, now applied conditionally, gives

$$
\mathbb E[S\mid h]=\tfrac8{10}(x-\tfrac12)\sum_j(a_j(h)-b_j(h)).
$$

Consequently the capital for the wrong direction is nonnegative and its conditional expected next value is at most its present value. The proof uses a [finite tree](../formal/Axiom/Sequential.lean) of arbitrary history-dependent kernels. At any node with no earlier crossing, the probability of a hit within the remaining horizon is at most current capital divided by 20. If the node crosses, this bound is at least one. Otherwise, average the child bounds and apply the one-step expectation inequality. With no steps left the result follows from the hit indicator. Induction from initial capital one gives a single bound of $1/20$ over every prefix through the cap. Exactly one direction is wrong for any fixed $x$, including equality. This accounts for both directions without doubling the bound.

The Lean model defines a kernel even for unreachable histories and stores lists newest first. It formalizes arbitrary finite horizons. It does not construct an infinite trajectory space. [SequentialInteger](../formal/Axiom/SequentialInteger.lean) proves that the executable scanner retains the first time and direction of the real-valued rule by comparing $\prod_i(16\pm S_i)$ with $20\cdot16^t$ in integers. [Differential replay](../results/formal/sequential.json) compares Lean and Python on 281 paths including the 168 predeclared probes. Python handles input parsing and reduction to scores. The physical assumptions, acquisition logs, simulator, Python implementation and compiler are outside the formal proof.

## Prospective study

The [protocol](../experiments/sequential/PROTOCOL.md) and [configuration](../experiments/sequential/protocol.json) were frozen locally before sampling. Their combined SHA-256 is `227b2b9886d444abd36bcd08b8aca64ebb7931f31ac6ffd9980f07144a89be3d`. This local record has no external timestamp. Each of six mechanisms was evaluated at 45%, 48%, 49%, 50%, 51%, 52% and 55%, with 32,768 paired replicates per cell. We simulated **1,376,256 paths and 704,643,072 cycles**. Savings measure observation counts, excluding setup, switching, readout latency and computation.

| Mechanism | Detector behavior |
|---|---|
| Stable | Identity response |
| Gradual drift | In successive groups of 128 cycles, replace by state 0 with probability 0%, 3%, 6%, 9% |
| Alternating | Replace with probability 10%, alternating destination 0, 1, 0, 1 by group |
| Noisy phase | Baseline zero rates 98% and 3%. Apply 10% replacement toward 0 in slots 2 through 9 every cycle |
| Feedback | Use 10% replacement toward 0 if the previous score was positive, toward 1 otherwise, including cycle 1 |
| Anticipating | The instrument changes only Q toward 0 with probability 10%. Controls are pristine. This violates the shared response assumption |

All except noisy phase use identity readout after replacement. Draws are independent conditional on roles and the selected response in the simulator. Feedback changes the next kernel. It does not reveal future draws.

### Findings

All three predeclared criteria passed. The bounds below are rounded outward and cover the family of Monte Carlo comparisons at 99% under independent replicate sampling. They quantify simulation uncertainty separately from the 5% per-run guarantee.

1. **Economy and correctness.** With gradual drift at 55%, savings were 70.91% with simultaneous bounds [69.50%, 72.31%]. The median was 138 cycles and the 90th percentile was 222. The sequential rule was correct on 107 additional paired paths and lost none. The gain was 0.327 percentage points with bounds [+0.175, +0.481], clearing the prespecified margin of −1 point. Neither rule made an observed error here. The sequential error upper bound is 0.035%.
2. **Valid mechanisms.** All 35 simultaneous sequential error upper bounds were below 5%. The largest was 4.033% for noisy phase at 50%. At the boundary, the sequential rule made more errors than the fixed rule in each of the five mechanisms. This is a material cost of acting on transient evidence.
3. **Adversarial check.** At 50%, the anticipating response produced 32,767 wrong sequential decisions in 32,768 runs. The lower bound was 99.957%, far above 5%. The fixed analysis was wrong 32,766 times. The timing rule alone cannot resolve this problem.

| Mechanism and true $x$ | Mean observations | Correct, early / fixed | Wrong, early / fixed | Inconclusive, early / fixed |
|---|---:|---:|---:|---:|
| Gradual, 55% | 1,489.53 | 32,732 / 32,625 | 0 / 0 | 36 / 143 |
| Gradual, 52% | 3,962.11 | 17,833 / 11,632 | 3 / 0 | 14,932 / 21,136 |
| Gradual, 50% | 5,022.41 | 868 / 236 | 915 / 248 | 30,985 / 32,284 |
| Feedback, 55% | 1,921.20 | 32,365 / 31,983 | 0 / 0 | 403 / 785 |
| Feedback, 50% | 4,964.36 | 1,081 / 235 | 1,041 / 237 | 30,646 / 32,296 |
| Noisy phase, 50% | 4,943.93 | 1,113 / 201 | 1,173 / 241 | 30,482 / 32,326 |
| Anticipating, 50% | 1,452.83 | 0 / 0 | 32,767 / 32,766 | 1 / 2 |

Means are for the sequential arm. The fixed cost is always 5,120. A fixed decisive answer implies some crossing by 512, so sequential abstentions form a subset of fixed abstentions. Correctness need not increase on every path.

**One reversal.** In the feedback cell at 45%, [replicate 29988](../results/sequential/crosscheck.json) (zero based) crossed upward at cycle 111. The positive capital rose from 18.711 to 21.050. At cycle 512 the negative capital was 59.934. Thus first crossing was wrong and the fixed rule was right. This is the only opposite-sign pair observed over all cells. Its individual trajectory was examined after seeing the counts. It is an illustration, with no claim of a universal reversal frequency.

## Why random positions can still fail

For the anticipating detector at $x=1/2$, unknowns give zero with probability $0.9(1/2)+0.1=0.55$, A always gives zero and B never does. These are exactly the conditional readout laws of the stable detector at $x=0.55$. With the same placement law and independent conditional draws even the full observed assignment and readout paths have the same distribution. Any procedure based on these paths has the same probability of reporting `above` in these two worlds. If it controls false positives at 5% in the first, its probability of correctly reporting `above` in the second is at most 5%. Distinguishing them requires additional information or a restricted detector model.

The score law is $S=K-4$ with $K\sim\mathrm{Bin}(8,11/20)$, so its mean is $2/5$ at the null boundary. The [Lean counterexample](../formal/Axiom/Anticipation.lean) starts from this exact discrete law and proves a sequential error probability **strictly above 99.69%**. It accounts for a possible earlier lower crossing. A lower bound for the fixed analysis alone would miss that possibility.

Set $\mu=\mathbb E[16/(12+K)]$. The expected fourth power of the negative factor is $4971069/5242880<1$. Starting from a live node with $n$ cycles left, the chance of an erroneous upper decision plus $20\mu^n/W^+$ plus $(W^-/20)^4$ is at least one. At an upper stop the error term covers one, at a lower stop the fourth power covers one, and at an inconclusive end the inverse term covers one. Backward induction uses the inverse moment and the fourth-moment inequality. The initial lower bound is

$$
P(\text{wrong})\ge 1-20\mu^{512}-20^{-4} > 0.9969.
$$

The [rational audit](../experiments/sequential/audit.py) independently computes the right-hand side as at least 0.996931930723. The physical interpretation assumes this particular synthetic response. Neither proof diagnoses role leakage on a real instrument.

## Computational checks

- The [generator](../experiments/sequential/design.py) integrates over the 90 assignments and the readouts in integers. It samples the resulting 17 scores using a 53-bit grid. Rounding down at 16 CDF boundaries can change a path with probability at most $512\cdot16/2^{53}<10^{-9}$ under common uniforms. The same bound holds under feedback by conditioning on the first mismatch.
- For fast prefix comparisons let $L(v)=\lfloor 2^{18}\log_2 v\rfloor$, computed by integer bit length. For direction $d$, accumulate $B_t=\sum_{i\le t}(L(16+dS_i)-L(16))$. The scaled log of capital lies in $[B_t,B_t+t)$. Pass if $B_t>L(20)$, fail if $B_t+t\le L(20)$, otherwise use integer products. There were 34,969 integer fallbacks. The portable checker uses integer products throughout.
- The 99% family uses 840 one-sided budgets of $1/84000$. The nine proportions per cell use Clopper–Pearson limits rounded outward on a $10^{-10}$ grid and checked by integer binomial tails. Paired correctness gain is the difference of the two discordance proportions. Bound it by subtracting opposing endpoints. Mean savings in $[0,1]$ use half-width 0.014 since $\exp(-2\cdot32768\cdot0.014^2)<1/84000$. All marginal limits include $10^{-9}$ for sampling discretization. Quantiles are descriptive. These intervals assume independent paths under the intended generator and do not cover model misspecification.
- A second run reproduced `risks.csv`, `summary.json` and `replay.json` byte for byte. The [audit](../results/sequential/audit.json) checks 154 conditional laws by a separate slot recursion, all 168 recorded probes by exact prefix multiplication, 378 proportions and 42 mean intervals. The [full cross-check](../results/sequential/crosscheck.json) regenerates raw random words, verifies the score hashes and recomputes all paired counts, quantiles, costs and reversals. It uses binary64 cumulative products with a guard of $10^{-10}$ around 20, reverting to integers inside the guard. Factors are exact dyadic values and prefix products stay within $[2^{-512},1.5^{512}]$. The relative error bound $512\cdot2^{-53}/(1-512\cdot2^{-53})$ is below $6\cdot10^{-14}$ under round-to-nearest arithmetic. No guard fallback was needed in the cross-check. The two implementations share the specification and random bit generator.

## Operate and reproduce

The [step command](../src/axiom/sequential.py) returns the next action after replaying an ordered prefix. Generate a plan once with `python -m axiom.sequential schedule --out private.csv`. Keep the blank plan unchanged, commit its digest independently and reveal only the assignments needed for execution. Keep a separate file with header `cycle,slot,role,readout` and exactly the acquired rows. Append ten rows at a time in schedule order with readouts `0` or `1`. Run `step` after each cycle, using a fresh output path. A header alone requests cycle 1. On `stop` finish the run. There is no instrument driver.

The [portable checker](../standalone/sequential.py) requires `temporal.py` and `verify.py` alongside it. It validates the full plan and prefix, their byte digests, chronological scores, exact decimal-string numerators, and the absence of rows after the first hit. The denominator is $16^t$. Each input is limited to 256 KiB. The schema is `axiom/sequential-1`. A checkpoint proves arithmetic for the supplied inputs. It cannot authenticate their origin, detect a rewritten history supplied with matching new digests, prove that a schedule was hidden or verify the response law. Retain independent records.

For the included example, compare two successive prefixes of the [0.24 gradual drift fixture](../examples/temporal/ramp.csv). The upper capital increases from 17.2355 to 20.4672. Cycle 205 requests another cycle and cycle 206 stops above the threshold.

~~~sh
python -I -S standalone/sequential.py examples/sequential/before.json --schedule examples/sequential/plan.csv --observed examples/sequential/before.csv
python -I -S standalone/sequential.py examples/sequential/ramp.json --schedule examples/sequential/plan.csv --observed examples/sequential/ramp.csv
~~~

To issue a checkpoint and repeat the numerical and formal checks, use Python 3.12 with the pinned dependencies, Lean 4.37.1 and the [project Mathlib revision](../formal/lakefile.toml). Run from the repository root. The study commands compare against saved files by default. Use a fresh directory and `--record` with each study command to generate new outputs.

~~~sh
python -m pip install -e ".[dev]"
python -m axiom.sequential step --schedule examples/sequential/plan.csv --observed examples/sequential/ramp.csv --out checkpoint.json
python -I -S standalone/sequential.py checkpoint.json --schedule examples/sequential/plan.csv --observed examples/sequential/ramp.csv
python -m experiments.sequential.run results/sequential
python -m experiments.sequential.audit results/sequential --full
python -I -S experiments/sequential/plot.py results/sequential
python -m experiments.sequential.examples examples/sequential
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

## Next question

Can additional blinded preparations detect a detector that treats unknowns differently from controls? First specify which assignments the detector can distinguish and prove the identifiability limit when only the original observations are available. Then compare a blinded audit with the present design at equal total cost, including mechanisms that recognize the audit itself. Require an explicit abstention rule when the additional assumption cannot be supported. The synthetic results here give no evidence of protection against such a mechanism.

[AXIOM 0.26](blinded-controls.md) now addresses this question with masked preparations, a conditional release rule and counterexamples under partial and complete recognition.
