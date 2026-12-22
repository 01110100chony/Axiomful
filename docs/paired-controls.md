# AXIOM 0.23 · Can interleaved controls resolve calibration transfer?

[Prospective protocol](../experiments/controls/PROTOCOL.md) · [Parameters](../experiments/controls/protocol.json) · [Primary comparison](../results/controls/summary.json) · [All 924 rows](../results/controls/risks.csv) · [Cross-check](../results/controls/audit.json) · [Proof inventory](../results/formal/audit.json)

**Yes, for a shared response in this binary model.** The two populations in [0.22](generator-drift.md) produced identical distributions of the main observations and of any calibration collected on the unaffected path. A known state sent through the same process as the sample can distinguish them. Interleaving alone provides no such assurance.

![The clean case gives 38.231% correct decisions with shared controls. In the altered case, error is 0.049% with shared controls and 38.231% with bypass controls.](../results/controls/comparison.svg)

## What changed in the experiment

We fixed the cost at 5,120 observations per arm and used **one final analysis**. The balanced design uses 4,096 main draws and 512 controls of each state. This is the maximum spend of the previous large design. The earlier policy could stop early, refine, measure or recalibrate. Its probabilities cannot be compared directly with the present results. Here every arm uses the same binary interval calculation, confidence allocation and sample sizes within each design.

Use two prepared states, two readouts and the strict question $x>1/2$, where $x$ is the probability of source state 0. Let $a_0,b_0$ denote the initial probabilities of readout 0 under states 0 and 1. In use, each state is independently replaced with probability $\delta$ by a fixed destination with original readout probability $r$. Write

$$
a=(1-\delta)a_0+\delta r,\qquad b=(1-\delta)b_0+\delta r,\qquad q=x a+(1-x)b.
$$

For **shared controls**, repeat a prepared state 0, then $n/h$ unknowns, then a prepared state 1, for $h$ rounds. Both controls experience the same replacement mechanism as the unknowns. For the **bypass** negative control the schedule is identical but preparation avoids the replacement mechanism. Offline arms collect the two control sets on the initial response before the unknowns. Nobody gets a second free calibration.

| Arm | Readout probabilities for the controls | Threshold rule |
|---|---|---|
| Ordinary | $a_0,b_0$ | Direct comparison at 0.50 |
| Fixed | $a_0,b_0$ | Prior external replacement budget of 5% |
| Shared | $a,b$ | Direct comparison at 0.50 |
| Bypass | $a_0,b_0$ | Apply the shared rule with its physical premise deliberately violated |

Consecutive draws are independent with constant probabilities in each stream. Therefore order within the fixed schedule can be integrated out. The exact experiment sums over the three counts. It does not test time-varying drift or any causal benefit of alternating the clock positions of otherwise identical trials.

## Primary result

The baseline response is the identity. In the clean case $x=0.52$ and $\delta=0$. In the altered case $x=0.50$ and $\delta=0.04$ toward state 0. Both give $q=0.52$. In the second case the probability that a prepared state 1 reads as 0 changes from 0 to 0.04 on the shared path. The probability of at least one such readout among 512 controls is $1-0.96^{512}$, about **99.999999916%**. The main counts still cannot distinguish these populations by themselves.

All entries below are unconditional. The correct answer on the altered member is at or below. A failed or inconclusive run never counts as correct.

| Analysis | Clean correct | Clean wrong | Altered wrong | Altered inconclusive |
|---|---:|---:|---:|---:|
| Ordinary | 38.23100% | 0.00000296% | 38.23100% | 61.76899% |
| Fixed | 0.02686% | <0.00000001% | 0.02686% | 99.97314% |
| Shared | **38.23100%** | 0.00000296% | **0.04900%** | 99.94096% |
| Bypass | 38.23100% | 0.00000296% | 38.23100% | 61.76899% |

The predeclared minimum improvement was five percentage points in the clean member over the fixed guard. The observed gain was **38.20414 percentage points**. Shared error stayed below 5% for both members and throughout the tested grid. The negative control exceeded 5% on the altered member. The bypass result is an exact consequence of the identical observation laws in the two worlds. No simulator or learned decision rule with only those bypass data can tell them apart reliably.

At the exact tie, detecting the changed response very reliably still leaves the source question unresolved in most runs. The probability of a **correct decisive** shared answer on the altered member was only **0.01004%**. Low unconditional error alone says little about the frequency of useful decisions.

## Statistical construction

For each stream use the count of readout 0, since the other count is its complement. For the main probability $q$ spend 0.015 per tail. For each control probability spend 0.005 per tail. Their two-sided allowances sum to $0.03+0.01+0.01=0.05$. The sample sizes, allocation, mode and question are fixed before observing any counts. Selecting the most favorable of several reporting modes after seeing data is outside this contract.

Write the checked binomial bands as $[q_L,q_U]$, $[a_L,a_U]$ and $[b_L,b_U]$. If $a_L\le b_U$, the positive ordering is unconfirmed and the method abstains. For a certified order, $q_U<b_L$ or $q_L>a_U$ gives incompatible bands. It produces a diagnostic and no verdict. Otherwise the projected interval is

$$
L=\max\left(0,\frac{q_L-b_U}{a_U-b_U}\right),\qquad
U=\min\left(1,\frac{q_U-b_L}{a_L-b_L}\right).
$$

To derive it, fix a candidate $s\in[0,1]$. The reachable readouts range from $s a_L+(1-s)b_L$ to $s a_U+(1-s)b_U$. Intersect this interval with the measured band and solve both inequalities for $s$. The two denominators are positive under the certified order. This gives the binary projection in closed form. No numerical optimizer is needed. The main and control bands still require exact tail verification.

The shared decision is above if $L>0.5$, at or below if $U\le0.5$, otherwise inconclusive. Under offline calibration the projected interval refers to the effective population after replacement. The fixed guard reports about the original source using $L>0.525$ or $U\le0.475$. Its guarantee requires $\delta\le0.05$. The ordinary offline rule needs representative calibration to justify a claim about the source.

### What the control diagnostic means

The simultaneous control intervals give a band for **loss of contrast** $D=1-a+b$.

$$
1-a_U+b_L\le D\le 1-a_L+b_U,\qquad D=1-(1-\delta)(a_0-b_0).
$$

The control-only miss probability is at most 2% under matching paths. The same successful coverage event participates in the 5% joint bound. With an identity baseline, $D=\delta$. When $a_0=0.98$ and $b_0=0.03$, even a stationary detector has $D=0.05$. A positive lower limit is then evidence of imperfect contrast alone. The paired projection does not need to estimate $\delta$ to cover the source.

## What Lean establishes

| Source | Result |
|---|---|
| [Paired.lean](../formal/Axiom/Paired.lean) | Connect grid limits to real intervals, prove the transfer and contrast identities, the matched pair, feasibility and projection on coverage, the two division-free cutoffs and the direct and guarded decisions. |
| [PairedRisk.lean](../formal/Axiom/PairedRisk.lean) | Prove both spending sums and the unconditional control-only, shared and fixed risk bounds using checked binomial tails. |
| [PairedGenerator.lean](../formal/Axiom/PairedGenerator.lean) | Recover count marginals from the finite product generator of 0.22. Prove the shared-response relation from stochastic columns and the binary simplex. Instantiate joint risk for fixed prefixes. |

`Axiom.Paired.generated_risk` bounds the probability of an issued report failing **any** of the following properties by $1/20$.

- The shared decision is consistent with the original target.
- The contrast band covers $1-a+b$.
- Whenever the order is certified, the bands are compatible and the projected interval contains the source probability.

The theorem assumes the same effective response for the known preparations and the unknown sample. The abstract `shared_risk` requires the three binomial marginal laws and the affine link. Independence across streams suffices for that construction and is used by the exact integration. The union bound itself requires no independence between the three errors. `fixed_risk` gives a separate decision guarantee for the offline link under the replacement budget.

The proofs concern the stated model, verified endpoint predicates and mathematical decision rules. They do not authenticate preparation labels, physical routing, timestamps, random draws, parser behavior or the Python implementation. The 5% bound applies per precommitted experiment. It does not cover 924 simultaneous claims or conditional error given a decision.

## Secondary results and limitations

Each design buys the same total. The table uses the identity detector, x = 52% for the clean member and x = 50% with 4% replacement toward state 0 for the altered member.

| Main draws | Controls per state | Shared correct when clean | Fixed correct when clean | Shared error when altered | Bypass error when altered |
|---:|---:|---:|---:|---:|---:|
| 4,608 | 256 | 19.3498% | 0.00151% | 0.02172% | 19.3498% |
| 4,096 | 512 | 38.2310% | 0.02686% | 0.04900% | 38.2310% |
| 3,072 | 1,024 | 39.9467% | 0.13404% | 0.14101% | 39.9467% |

At these three allocations, spending more on the paired controls improves the clean correct-decision rate and increases the error on the altered member. The experiment does not locate the optimal allocation. The balanced design was selected before outcomes were calculated.

- **Worst shared error** was 0.67157% across 231 cells, at the clean boundary with 1,024 controls per state. Worst shared contrast miscoverage was 0.51071%. The largest error for the fixed guard within its replacement budget was 0.71864%. Six cells outside its budget exceeded 5%, reaching 65.05294%.
- **Ordinary and bypass** gave identical answers in every cell. Each exceeded 5% error in 29 cells. Eleven of these occurred at replacement rates up to 5%. This shows why changing trial order without matching the path can give false reassurance.
- **No uniform gain** was observed. At x = 52% and 4% replacement toward state 0 in the balanced identity design, the fixed guard gave 15.83874% correct decisions and the shared rule gave 10.72461%. In the opposite direction, the shared rule yielded 7.03235% correct decisions while the fixed guard gave less than 0.000001%. Favorable shifts can help a fixed guard cross its boundary.
- **Noisy response** substantially reduced the clean gain. With $a_0=0.98$ and $b_0=0.03$, the shared rule gave 3.72206% correct against 0.00067% for fixed at x = 52%. The altered member gave 0.00460% shared error and 3.72206% bypass error. The latter is below 5% in this secondary check. A loss lower bound above zero occurred with probability over 99.99999% even without replacement.
- **Conditional error** can be high. Among the rare decisive shared reports on the primary altered member, about 83.0% are wrong, computed from the displayed error and correct masses. Reporting only decisive runs would conceal the denominator. The current result is a frequentist bound on issuing a wrong answer.

### Reproducibility and checks

The schedule, grid, spending and minimum effect were recorded before calculation. The identity grid contains three designs, five source probabilities, 15 distinct replacement settings and four arms. The secondary response adds 24 rows. The parameter grid is a list of conditional experiments. There is no probability distribution over the grid, Monte Carlo sampling error or model-selection step.

1. [Generate bands](../experiments/controls/generate.py). Use SciPy beta quantiles for proposals and the portable checker for outward repair on the $10^{10}$ grid. Validate every interval for all six sample sizes, including zero and all hits.
2. [Integrate](../experiments/controls/evaluate.py). For a success probability $p=u/v$, assign mass numerator $\binom{n}{k}u^k(v-u)^{n-k}$ over $v^n$. Each control-count pair determines a compatible interval of main counts plus the two decision boundaries. The evaluator verifies monotonicity of the endpoint maps, finds each boundary by integer comparisons and aggregates control weights by boundary before multiplying by the main cumulative masses. Degenerate streams use their exact support. The result is exact **for the recorded bands and distributions**. All threshold flags precede rounding.
3. [Cross-check](../experiments/controls/audit.py). Independently construct the scenario probabilities from source mixing. Condition on the main count and the first control, then invert the constraints for the second control. Sum with SciPy binomial masses. The maximum absolute difference from the 12-decimal table was $5.005\times 10^{-13}$ at tolerance $3\times10^{-11}$. The audit also replayed 450 certificates at transitions and endpoints across six control histories per design, including incompatible and unresolved cases. [Tests](../tests/test_controls.py) compare small examples against direct triple enumeration with rational weights.
4. [Audit tail checks](../scripts/check_paired.py). The 13,574 intervals give 27,148 one-sided comparisons in the portable checker and in Lean. The script reuses only identical eight-integer arguments after reflection. The manifest binds the complete uncompressed input sequence. Of the 27,148 comparisons, 13,574 distinct argument tuples required evaluation. The script also checks the three saved certificates against the bands. Running the Lean function on individual inputs is a differential test. The general validity argument is provided separately by the kernel-checked theorems.

The project audit covered **291 named Lean declarations**, including 23 new results for this stage. Only the standard dependencies of propositional extensionality, classical choice and quotient soundness appeared in the inventory. The full Python suite passed 650 tests with warnings treated as errors. The wheel was installed in a second environment and reproduced the paired example and the original pilot interval. The original sequential and optimized grouped Lean checks returned byte-identical [paired manifests](../results/formal/paired.json).

The second full local run reproduced the endpoint file, risk table, summary, audit and figure byte for byte. The recorded environment used CPython 3.12.10 on Windows AMD64, NumPy 2.3.5, SciPy 1.17.0 and Lean 4.37.1. The experiment used local synthetic data only.

### Reading the table

The [CSV](../results/controls/risks.csv) stores $q$, effective main response and observed control response as rational strings. The `above`, `at_or_below`, `inconclusive` and `incompatible` probabilities partition all runs. `order_unresolved` is a subset of inconclusive. `positive_loss` measures the probability that the lower contrast-loss bound exceeds zero. `loss_miss` compares the control band against the actual main response loss, which can differ from the offline loss. `exceeds_alpha` uses a strict exact comparison. Displayed zeros can hide positive probabilities below rounding precision. Any numerical verification failure aborts generation.

## Local demonstration

The [clean counts](../examples/controls/clean-counts.json) and [shifted counts](../examples/controls/shifted-counts.json) both contain 2,150 target readouts among 4,096 unknowns. Only the state 1 controls change, from zero to 20 target readouts in 512 controls. The first certificate yields `above` and the second yields `inconclusive`. The [third example](../examples/controls/below-counts.json) gives `at_or_below`. These are illustrative count tables, separate from the probability calculation.

Use CPython 3.12 from the repository root. The two portable files `standalone/controls.py` and `standalone/verify.py` must be together. External counts and mode are mandatory. The verifier recomputes the decision and checks all six endpoints. It cannot verify that controls physically followed the indicated path.

~~~sh
python -I -S standalone/controls.py examples/controls/clean-proof.json --counts examples/controls/clean-counts.json --mode shared
python -I -S standalone/controls.py examples/controls/shifted-proof.json --counts examples/controls/shifted-counts.json --mode shared
~~~

### Recording the interleaved schedule

The optional [schedule tool](../experiments/controls/schedule.py) writes one row per draw in a new CSV. Record one binary outcome in each blank readout field. The second command accepts a completed copy, validates the exact draw numbers, rounds, state labels and outcomes, then writes the two-by-two count table. The shared-path assumption still requires separate experimental evidence. A valid table cannot distinguish a bypass or a swapped outcome that retained the expected labels.

~~~sh
python -I -S experiments/controls/schedule.py --design balanced --out schedule.csv
python -I -S experiments/controls/schedule.py --design balanced --observed completed.csv --out collected.json
~~~

An [exhaustive small test](../tests/test_control_schedule.py) checks the reduction of 256 ordered paths in two rounds to 45 possible count triples, with exact agreement to the product of the three binomial laws. This verifies the count reduction under the specified sampling assumptions.

### New certificates and reproduction

For a new certificate use the [installed package](../README.md#recompute-from-counts) and a fresh filename. Run `python -m axiom.controls --help` for the available modes. Only the three registered designs are accepted. Exit code 0 includes valid abstention, 2 indicates invalid input or a failed check and 3 reports incompatible bands with no decision. An offline interval pertains to the effective population, even when the fixed guard adjusts its verdict for the source.

~~~sh
python -m axiom.controls examples/controls/clean-counts.json --mode shared --out paired-proof.json
python -I -S standalone/controls.py paired-proof.json --counts examples/controls/clean-counts.json --mode shared
~~~

Reproduce the full calculation in a new directory. Omit `--record` and use `results/controls` for comparison to existing outputs. Evaluation and rendering use the standard library. The final command requires the [pinned Lean environment](formal-verification.md#reproduce).

~~~sh
python -m experiments.controls.generate run/new-controls --record
python -I -S experiments/controls/evaluate.py run/new-controls --record
python -m experiments.controls.audit run/new-controls --record
python -I -S experiments/controls/plot.py run/new-controls --record
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

**Follow-up in [0.24](temporal-response.md).** If transfer varies over time, pooled counts can lose their binomial laws despite a common physical path. Test short randomized blocks with control and main draws exposed to the same local response. Precommit a time-varying stress grid, an error allocation across blocks and a budget-matched static comparator. Include a timing mismatch as a negative control. Adaptive choice of block size or of extra controls requires its own risk argument.
