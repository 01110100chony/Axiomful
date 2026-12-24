# AXIOM · research and reproduction guide

[Start here](README.md) · [Release checks](docs/release-readiness.md) · [Formal inventory](results/formal/audit.json)

This guide preserves the studies and commands in the order they were developed, newest first. Historical version numbers identify experiments. Run all paths from the repository root.

Given measured counts and a finite calibration of the response, does the probability of a specified true state strictly exceed a threshold? AXIOM returns a portable proof of an interval under a stationary multinomial model. Any Python 3.12 installation can check that proof without a solver.

In the included synthetic example the raw frequency is 6,342 / 16,384. After accounting for response and sampling uncertainty the interval is **[0.442579, 0.507053]** rounded outward. At 0.44 the answer is `above`, at 0.45 it is `inconclusive`, and at 0.51 it is `at_or_below`. All decisions use the exact rational endpoints.

[Verify a result](#check-an-existing-result) · [Install and test](#recompute-from-counts) · [Formal proofs](#verify-the-certificate-mathematics-in-lean-4) · [Research reports](docs/) · [Apache 2.0](LICENSE) · [Cite AXIOM](CITATION.cff)

**[Research scope](docs/release-readiness.md).** The statistical guarantees depend on the assumptions in each design. Hardware behavior, preparation fidelity and transfer between experiments require independent evidence. The repository includes simulated studies and a [labelled optical example](docs/optical.md).

## Does calibration describe ordinary acquisition events?

With a trustworthy record of commands, [verify a random subset of the actual acquisition](docs/verification.md) after locking the readouts. AXIOM reports signed response changes by command and an interval for their maximum magnitude. The finite-record analysis tolerates arbitrary ordering and dependence in the locked events. Estimating process probabilities takes stronger assumptions.

On 80 constructed IBM mixtures, the full reference labels showed 19 realized gaps above five percentage points with transferred calibration. Checking up to 256 labels per readout confirmed 10, leaving the other nine unresolved. None was certified within tolerance. Try the [Kingston example](docs/verification.md#run-the-audit).

~~~sh
python -m axiom verification audit results/verification/record.json results/verification/request.json results/verification/labels.json --assume-random-audit --check results/verification/report.json
~~~

## When calibration may have changed

[The calibration guard](docs/guard.md) compares historical and current binary responses, then uses current controls to decide whether the data support a direction. It can request one predetermined increase in calibration. A silent alarm alone cannot validate the historical response.

On 80 retrospective IBM mixtures, blocking only on a large detected change left two of four historical mistakes. The guard matched the 56 decisions and 24 abstentions from full recalibration with 52.63% fewer labelled observations counted per case. This comparison reuses hardware records. It does not establish a future device's reliability.

~~~sh
python -m axiom guard results/guard/plan.json results/guard/counts.json
~~~

Direction is withheld by default. The [assumptions and worked example](docs/guard.md#run-the-guard) explain how to interpret this output.

## Can the same counts support a wrong decision?

In a [retrospective study of 3,779,584 shots on three IBM processors](docs/ibm.md), the known command endpoint was inside 31 of 32 intervals with local calibration and 24 of 32 after transferring calibration between matched physical layouts. An exploratory follow-up built 80 mixtures from these measured records. Four of 61 transferred decisions were wrong. Local calibration issued 56 decisions with zero observed errors. These repeated cases share data and cannot certify future hardware.

Try a known 45% mixing probability on IBM Kingston measurements. Both certificates check out. The first abstains. The second uses another snapshot's calibration and incorrectly declares a probability above 50%.

~~~sh
python -I -S standalone/verify.py results/ibm/same_proof.json --counts results/ibm/same_counts.json --threshold 0.5
python -I -S standalone/verify.py results/ibm/other_proof.json --counts results/ibm/other_counts.json --threshold 0.5
~~~

## How reliable are the decisions you keep?

A 5% per-experiment error guarantee can coexist with **79.84% wrong among rare decisions** in a specific asymmetric model at the threshold. The [selective risk guide](docs/selective.md) explains the impossibility of a nontrivial uniform solution with finite binary counts and documents two supported routes.

- Validate each direction of the ordinary binary rule on independent, labelled experiments from the same population. A 5% cap at 95% simultaneous confidence needs at least 72 releases **per enabled direction** with no errors.
- For controlled experiments with externally guaranteed separation of both the detector response and the true effect, precompute a contrast rule with a pointwise bound. `size-selective` compares sample allocations before collection.

~~~sh
python -I -S standalone/selective.py apply examples/selective/separated/plan.json --certificate examples/selective/separated/certificate.json --counts examples/selective/separated/counts.json
~~~

This returns `inconclusive` until the external assumptions are explicitly asserted. [Reproduce the checks and inspect the 50 scenarios](docs/selective.md#evidence-and-limitations) before applying either route.

## Fixed binary inference

With two measured categories and two true states, `infer` and `analyze` use the complement relation to spend the error budget once per stream. The [replication and exact model calculation](docs/binary.md) found that in a well-separated channel with 32 calibration observations per state and 75% true prevalence, the probability of a correct answer at the 50% threshold rose from **46.58% to 62.78%**. Coverage also decreased slightly. A singular response still gives almost no information.

~~~sh
python -I -S standalone/verify.py examples/binary/certificate.json --counts examples/binary/counts.json --threshold 0.5
~~~

This example gives `above`. [Explore all 50 scenarios offline](docs/binary.md#explore-all-50-cells) to inspect the gains, errors and abstentions. Use `--region uniform` before sampling to retain the previous construction. Adaptive policies keep their previous methods.

## Analyze an event log

A readout counted **179 zeros among 713 handwritten digits**. The labels gave **178**. That single difference moves the observed fraction across 25%. Accounting for finite calibration, AXIOM returned `inconclusive`. Try the full example with Python 3.12 in a fresh environment. No external data download is required.

~~~sh
python -m pip install .
python -m axiom analyze examples/optical/full/plan.json --events examples/optical/full/events.csv --state 0 --threshold 0.25 --out run/optical
python -m axiom check examples/optical/full/plan.json --events examples/optical/full/events.csv --state 0 --threshold 0.25 --from run/optical
~~~

The first command writes counts, a portable certificate and a report into a **new directory**. The second verifies them against the original records and question without solving again. For your own data, follow the [event format and acquisition checklist](docs/events.md). For aggregate counts, start with [recomputation](#recompute-from-counts).

[Optical evidence and source](docs/optical.md) · [Independent binary comparison](docs/comparison.md) · [Adaptive acquisition](#autonomous-acquisition)

## Check an existing result

From the repository root, with no installation or internet connection, run

```sh
python -I -S standalone/verify.py examples/certificate.json --counts examples/counts.json --threshold 0.44
```

The JSON output identifies the target, alpha, design, input digest, exact limits, feasibility and decision. Check these against the intended analysis. The optional external file binds the result to counts you already trust. A checksum alone cannot authenticate data.

## Verify the certificate mathematics in Lean 4

AXIOM 0.22 derives the binomial marginals and priority independence needed for [adaptive decision risk](docs/adaptive-verification.md) from [independent stationary categorical streams](docs/generator-drift.md). It uses the [binomial tail proofs](docs/binomial-tails.md) and [certificate proofs](docs/formal-verification.md). With a fixed two-prefix menu and checked reports, the unconditional probability of issuing a false decisive answer is at most the precommitted family allowance. This covers stopping, same-box refinement, measurement and recalibration. Conditioning on the action or on deciding can change the risk.

For the Python-only comparison with twelve saved reports, sixteen threshold cases and the binary example, run `python -I -S scripts/formal.py`. To check the proofs themselves, install the [pinned toolchain](formal/lean-toolchain) and obtain the Mathlib cache as described in the guide. Then run the following from the repository root.

```sh
python -I -S scripts/check_formal.py
python -I -S scripts/check_tails.py examples/certificate.json --counts examples/counts.json --threshold 0.44
```

The first command builds the [Lean project](formal), audits proof dependencies and repeats the [tail comparisons](results/formal/tails.json), [adaptive budget checks](results/formal/adaptive.json), [paired-control checks](results/formal/paired.json), [temporal comparisons](results/formal/temporal.json), [sequential replays](results/formal/sequential.json), [blinded audits](results/formal/blind.json), [recognition checks](results/formal/recognition.json) and [calibrated tag checks](results/formal/challenge.json). The second checks all 40 tail inequalities in the pilot. The [bridge](scripts/formal.py) can also export new enclosure proofs, including stopped plans and completed same-box refinements. Python remains responsible for parsing, input checks and the translation from JSON. The portable verifier also checks [binary projection](docs/binary.md). The acquisition policy is unchanged.

## What changes when probes are hidden among ordinary controls?

[The interleaved design](docs/interleaved.md) uses 5,120 events in one acquisition. It checks the recorded order of preparation, commitment, reveal and readout. The default decision is inconclusive. A directional answer requires external support for concealed intervention, irreversible routing and the statistical model. In the synthetic `down` example, asserting those premises gives a recognition cap of 50.1% and an `at_or_below` decision about the source probability at the 50% threshold.

~~~sh
python -I -S standalone/interleaved.py examples/interleaved/down/proof.json --plan examples/interleaved/down/plan.csv --observed examples/interleaved/down/observed.csv
python -I -S scripts/verify_release.py --zip AXIOM-0.29.0-portable.zip
~~~

The [paired study](docs/interleaved-study.md) compared both designs at equal cost in [417,792 simulated pairs](results/interleaved/summary.json). At the threshold, a detector that recognized the separate test phase produced 3,961 and 3,975 wrong answers in two replications of 4,096 runs each. Interleaving prevented these errors by withholding direction. When half the probes leaked their identity early, interleaving still produced 2,898 and 2,912 wrong answers under a false assumption of concealed routing.

The [Lean argument](docs/interleaved-proof.md) connects the routing model to a conditional 5% joint risk limit per fixed run. The [dependence counterexample](scripts/check_route_dependence.py) shows why a correct average recognition rate alone is insufficient. The [portable kit](docs/portable-release.md) includes a silent rerouting case that passes the record checks.

## Can an experiment measure recognition?

[AXIOM 0.28](docs/calibrated-challenge.md) measures how often a detector routes hidden controls through the visible-control branch. A separate test bench inserts a random tag after the route is committed. Forced positives calibrate its fidelity. The default design uses 960 test observations and 4,160 source observations. The [Lean theorem](formal/Axiom/ChallengeRisk.lean) assigns 1% risk to underestimating recognition and 4% to source inference, for a joint 5% limit per run under the stated assumptions.

~~~sh
python -I -S standalone/challenge.py examples/challenge/down/proof.json --plan examples/challenge/down/plan.csv --observed examples/challenge/down/observed.csv --key examples/challenge/down/key.csv --tags examples/challenge/down/tags.csv
python -I -S standalone/challenge.py examples/challenge/down/proof.json --plan examples/challenge/down/plan.csv --observed examples/challenge/down/observed.csv --key examples/challenge/down/key.csv --tags examples/challenge/down/tags.csv --assume-transfer
~~~

The first check withholds the decision. The second assumes transfer for this synthetic example. It bounds recognition by 47.8% and returns `at_or_below`. The checker cannot establish that test behavior carries over to operation. A detector that identified the test caused 7,886 wrong answers in 8,192 simulated runs when transfer was falsely asserted. Open the [offline explorer](results/challenge/explorer.html) locally or inspect the [protocol](experiments/challenge/PROTOCOL.md), [results](results/challenge/risks.csv), [exact underestimate probabilities](results/challenge/exact_under.csv) and [reproduction guide](docs/calibrated-challenge.md#local-verification).

## What if the detector recognizes some hidden controls?

[AXIOM 0.27](docs/bounded-recognition.md) asks whether the true probability of state 0 exceeds 50%. After 512 complete cycles, the [portable checker](standalone/recognition.py) reports the entire compatible interval under a stationary mixture model. It withholds a decision by default. To use this model, supply an independently justified upper bound on the recognition probability of **each** hidden control type. The checker cannot establish this physical assumption.

~~~sh
python -I -S standalone/recognition.py examples/recognition/recovery.json --plan examples/recognition/plan.csv --observed examples/recognition/recovery.csv --recognition-max 0.25
python -I -S standalone/recognition.py examples/recognition/recovery.json --plan examples/recognition/plan.csv --observed examples/recognition/recovery.csv --recognition-max 0.50
~~~

The same synthetic record gives `above` under the 25% assumption and `inconclusive` at 50%. Open the [interactive demo](results/recognition/sensitivity.html) locally to explore all five records. The [Lean theorem](formal/Axiom/RecognitionRisk.lean) limits the risk of noncoverage or a wrong decision to 5% per run under the stated assumptions. In a [stress test](results/recognition/comparison.svg) that assumed zero recognition when all hidden controls were recognized, 8,159 of 8,192 decisions were wrong. See the [prospective design](experiments/recognition/PROTOCOL.md), [all paired results](results/recognition/risks.csv) and [reproduction guide](docs/bounded-recognition.md#local-use).

## Can a hidden control reveal selective detector response?

[AXIOM 0.26](docs/blinded-controls.md) tests two hidden preparations per ten-slot cycle. It reserves 5,120 observations for an audit and withholds decisions by default. [Lean](formal/Axiom/BlindIdentity.lean) proves that even the complete labelled record can have identical laws at different source probabilities. A detector that recognizes the audit can produce a silent failure. The [alarm proof](formal/Axiom/BlindAlarm.lean) and [decision proof](formal/Axiom/BlindSignal.lean) use separate conditional hypotheses.

~~~sh
python -I -S standalone/blind.py examples/blind/ambiguous.json --plan examples/blind/plan.csv --observed examples/blind/ambiguous.csv
python -I -S standalone/blind.py examples/blind/partial.json --plan examples/blind/plan.csv --observed examples/blind/partial.csv --assume-shared-path
~~~

The first example withholds an answer because the common response is unconfirmed. The second raises an alert at cycle 432 after an upper candidate at 351. An external assumption can authorize a conditional decision only in the absence of an alert. See [which assumptions matter](docs/blinded-controls.md#use-the-verifier), [simulation results](results/blind/comparison.svg) and [all 45 comparisons](results/blind/risks.csv).

## Can the experiment stop before all 512 cycles?

[AXIOM 0.25](docs/sequential-stopping.md) adds an experimental binary test for a fixed source probability above 50%. After each complete ten-slot cycle the command returns the next action. In this example the first checkpoint requests cycle 206 and the next returns `stop` with `above`. The verifier runs offline with Python 3.12.

~~~sh
python -I -S standalone/sequential.py examples/sequential/before.json --schedule examples/sequential/plan.csv --observed examples/sequential/before.csv
python -I -S standalone/sequential.py examples/sequential/ramp.json --schedule examples/sequential/plan.csv --observed examples/sequential/ramp.csv
~~~

The [Lean proof](formal/Axiom/SequentialRisk.lean) bounds the probability of a wrong decision across all looks by 5% per run under a conditional score-sign assumption. [Integer arithmetic](formal/Axiom/SequentialInteger.lean) preserves the first stopping time. In [paired simulations](results/sequential/comparison.svg) with gradual drift at a true 55%, mean observation cost fell by **70.91%**. Near the threshold, errors increased. An [instrument that treats unknowns differently](formal/Axiom/Anticipation.lean) can cause over **99.69%** error even with randomized controls. The checker cannot establish these physical assumptions. See the [protocol](experiments/sequential/PROTOCOL.md), [all comparisons](results/sequential/risks.csv) and [operation guide](docs/sequential-stopping.md#operate-and-reproduce).

## What if the response changes during the run?

[AXIOM 0.24](docs/temporal-response.md) tests a fixed-horizon binary decision using 512 cycles, each with eight unknowns and two controls in independently randomized positions. The [Lean proof](formal/Axiom/TemporalRisk.lean) permits a different response at every slot under independent cycles, a stable source and nonnegative average contrast in each cycle. A [counterexample](formal/Axiom/PhaseBound.lean) proves that an oscillation aligned with fixed controls can drive error above **99.69%**. Random placement gave **0.633%** observed error in the same synthetic scenario. Of all randomized runs there, 98.665% were inconclusive.

The temporal command is experimental and uses one final decision. See the [comparison](results/temporal/comparison.svg), [all 175 reported cells](results/temporal/risks.csv) and [reproduction instructions](docs/temporal-response.md#generate-a-plan-or-reproduce-the-study). Verify one complete run with the standard library and both external files.

~~~sh
python -I -S standalone/temporal.py examples/temporal/ramp.json --schedule examples/temporal/plan.csv --observed examples/temporal/ramp.csv
~~~

A valid proof checks the record and arithmetic. It cannot establish whether placement was genuinely randomized or the detector obeyed the physical model.

## Can paired controls distinguish two identical main signals?

In [AXIOM 0.23](docs/paired-controls.md), both populations generate 52% target readouts. One has a true target of 52%. The other has a true target of 50% with 4% of main states replaced toward the target. Known controls passing through the same response distinguish the populations statistically. With 5,120 observations per arm, the shared method gave **38.231% correct** decisions on the clean member and **0.049% wrong** on the altered member. Controls bypassing the alteration gave **38.231% wrong** on the altered member. Most runs near the threshold were inconclusive.

The [experiment](experiments/controls/PROTOCOL.md) uses one fixed analysis, a binary response and a predeclared 5% family budget. [Lean](formal/Axiom/PairedGenerator.lean) proves the joint decision, projection and contrast guarantee assuming a shared response. The [924 comparisons](results/controls/risks.csv) include a noisy detector and a negative control. The experimental command is separate from adaptive acquisition.

Check the [matched examples](examples/controls) using only the standard library. The main counts agree exactly. The second example changes one set of controls and the conclusion changes from above to inconclusive.

~~~sh
python -I -S standalone/controls.py examples/controls/clean-proof.json --counts examples/controls/clean-counts.json --mode shared
python -I -S standalone/controls.py examples/controls/shifted-proof.json --counts examples/controls/shifted-counts.json --mode shared
~~~

See the [local demonstration](docs/paired-controls.md#local-demonstration) for new proofs and full reproduction. Portable paired verification requires both `standalone/controls.py` and `standalone/verify.py`. The file checks cannot establish how a control was physically routed.

## Does calibration still apply at measurement time?

In the [binary stress test](docs/generator-drift.md), replacing the true state with state 0 in 3% of main draws increases the probability of a wrong decision from 0.07745% to **6.119%** in the primary design. At 4% replacement a 50% target generates exactly the observations of a stationary 52% target. Lean proves that the two populations have identical observation laws. An experimental guard for bounded replacement reduces error at the cost of far more inconclusive reports. It requires an externally justified bound and leaves default inference unchanged.

Recompute [all 279 cases](results/drift/risks.csv) from the saved count maps with standard Python. The [guide](docs/generator-drift.md#reproduction-and-scope) also covers fresh generation, the independent audit and the [figure](results/drift/risk.svg).

~~~sh
python -I -S experiments/drift/evaluate.py results/drift
~~~

## Recompute from counts

Use CPython 3.12 in a fresh virtual environment. On Windows run `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`. On POSIX run `python3.12 -m venv .venv` and `. .venv/bin/activate`. Installation downloads the pinned numerical packages. Computation is local.

```sh
python -m pip install -e ".[dev]"
python -m axiom infer examples/counts.json --target 3 --alpha 0.05 --out run/certificate.json
python -I -S standalone/verify.py run/certificate.json --counts examples/counts.json --threshold 0.44
python -I -S standalone/verify.py run/certificate.json --threshold 0.45
python -I -S standalone/verify.py run/certificate.json --threshold 0.51
python -m pytest -q
```

Use a fresh output name for each run. Exit 0 includes a valid inconclusive answer. Code 2 indicates invalid input, file or verification error. Inference exits 3 for a failed solve or rejected proof. No decision follows failure. If you have the [optional pilot files](docs/reproduction.md#optional-reference-files), import the original proof while retaining its boxes and multipliers with `python -m axiom import-legacy reference/original/exemplo.json --out run/legacy.json`. This adds a feasibility witness. Normal inference accepts **only** `y` and `cal`.

```python
from axiom.certificate import infer
from axiom_portable.verify import decimal, decide, verify

counts = {"y": [40, 60], "cal": [[90, 10], [10, 90]]}
proof, (lower, upper) = infer(counts, target=1, alpha="0.05", precision=64)
assert verify(proof, counts) == (lower, upper)
print(decide(lower, upper, decimal("0.50")))
```

Rows are measured outcomes and columns are prepared states. Target indices start at zero. Use exact decimal strings or a Fraction for alpha. The CLI declares fixed sample sizes. The library also accepts `design="fresh_after_pilot"` for fresh calibration conditional on a plan fixed before those draws. The default exports binary32 multipliers for compatibility. `--precision 64` changes only multiplier export. Both paths solve in double precision.

## Autonomous acquisition

AXIOM can **stop, measure, recalibrate or refine the calculation** from the initial counts alone. Choose the design, policy, costs, threshold, target, budget, any calibration spending cap, error level and protection mode before observing outcomes. Use a fixed baseline and at most one new block. All five policies are experimental. Read the [simultaneous coverage proof](docs/adaptive-method.md#simultaneous-proof) before using them. Recalibrating here means collecting more samples under an unchanged response.

### Is the simulated response model accurate enough?

The [0.18 study](docs/misspecification-study.md) separates simulation noise, experimental noise and prediction error on 3,000 new synthetic subjects. Among 584 eligible cases the known response catalogue improved decisions by 7.10 percentage points over triage. The catalogue contained the true response in every case. The public action remains unchanged. See the [method](docs/misspecification-method.md), [figure](results/misspecification/effects.svg), [results](results/misspecification/summary.json) and [worked examples](examples/misspecification/index.json).

Recalculate the archived diagnostics with Python alone.

```sh
python -I -S experiments/misspecification/report.py
```

With repository dependencies and GCC supporting 128-bit integers, compare four forecasts using the same initial counts. This example was chosen after scoring. The simulation knows the possible response matrices in the synthetic study but does not receive the sampled index.

```sh
python -m experiments.futures.kernel
python -m experiments.misspecification.lookup examples/misspecification/helped-plan.json --counts examples/misspecification/helped-counts.json --shard 0 --replica 44
```

### Does simulating the next block improve triage?

The [0.17 study](docs/futures-study.md) compares 32 and 256 possible futures with a guarded override and two fixed actions. Among 2,842 pending synthetic cases the 256-world rule helped 18 times and hurt 18 times. The guarded rule helped once and hurt twice. Increasing the simulation budget reduced seed sensitivity. The verified triage action remains binding. See the [paired effects](results/futures/effects.svg), [model and reproduction guide](docs/futures-method.md), and [seven examples](examples/futures/index.json).

Recompute the archived analysis and check one certified branch of the synthetic experiment with Python 3.12 alone.

```sh
python -I -S experiments/futures/report.py
python -I -S standalone/verify.py examples/futures/override-result.json --plan examples/futures/override-plan.json --initial-counts examples/futures/override-counts.json --increment examples/futures/override-increment.json
```

To simulate from that baseline, use the installed numerical dependencies and a local GCC with 128-bit integer support. The optional research code lives in the checkout. The second bank only reports sensitivity to a new seed.

```sh
python -m experiments.futures.kernel
python -m experiments.futures.lookup examples/futures/override-plan.json --counts examples/futures/override-counts.json --shard 2 --replica 110
```

### Can projected uncertainty warn of a triage loss?

The [0.16 study](docs/uncertainty-study.md) asks when only the action rejected by triage would have delivered a correct decisive answer. The [method](docs/uncertainty-method.md) separates that risk from the expected benefit of switching. The [figure](results/uncertainty/effects.svg) shows which losses were detected and how often a reversal would help. The research lookup uses only a verified pre-acquisition plan and initial counts. The public triage request remains binding.

The full detector flagged 703 of 3,551 pending cases and identified 120 of 210 losses. The reduced detector identified the same number. Automatically reversing all full alerts would have lost 89 correct decisions. Run the local analysis and compare two illustrative warnings using only the Python standard library.

```sh
python -I -S experiments/uncertainty/report.py
python -I -S experiments/uncertainty/lookup.py examples/uncertainty/repeated-loss-plan.json --counts examples/uncertainty/repeated-loss-counts.json
python -I -S experiments/uncertainty/lookup.py examples/uncertainty/protected-win-plan.json --counts examples/uncertainty/protected-win-counts.json
```

### How much does the calibration price matter?

Symmetric triage now accepts exact fractional prices. Pass a reduced string such as `"4/3"` in Python or `--calibration-cost 4/3` on the command line. Both options must consume the entire budget, with equally many calibration draws per prepared state. At 4/3, 16,384 units buy either 16,384 main observations or 12,288 calibration observations. Use an integer for an integral price. The [method](docs/pricing-method.md) explains why reducing the spending cap would change the ranking.

The [0.15 study](docs/pricing-study.md) compares three prices on the same 4,800 simulated baselines. Among 2,817 pending subjects, recalibration led by 3.94 percentage points at 16/15 and measurement led by 5.11 points at 8/5. The comparison at 4/3 remained uncertain. The candidate gained 0.083 points over triage in the equal price mixture (simultaneous 95% bounds −1.008 to +1.228). The [figure](results/pricing/effects.svg) separates overall gains from forecasts conditional on a unique winner. The fitted models are research diagnostics. Only the original triage request at the precommitted price is binding.

```sh
python -I -S experiments/pricing/report.py
python -I -S experiments/pricing/lookup.py examples/pricing/switch-plans.json --counts examples/pricing/switch-counts.json
python -m axiom plan examples/pricing/switch-counts.json --target 3 --threshold 0.25 --budget 16384 --calibration-cost 4/3 --policy triage --region cross --out run/ratio-plan.json
python -m axiom finish run/ratio-plan.json examples/pricing/switch-increment.json --out run/ratio-result.json
python -I -S standalone/verify.py run/ratio-result.json --plan run/ratio-plan.json --initial-counts examples/pricing/switch-counts.json --increment examples/pricing/switch-increment.json
```

### Which action wins when only one succeeds?

The [0.14 study](docs/winner-study.md) compared seven rules on 9,000 new simulated cases. Of 1,752 intermediate plans, 725 had exactly one correct decisive action. The conditional predictor selected **472 of 725** winners, the signed-gain model selected 485 and triage selected 497. Over all 4,726 pending plans the conditional predictor changed success by −0.53 percentage points versus triage (simultaneous 95% interval −1.66 to +0.36). Triage remains unchanged. See the [derivation](docs/winner-method.md) and [price breakdown](results/winner/effects.svg).

The research lookup reads only the verified baseline plan and counts. Its probability assumes one action will win. Only the original request is binding. To replay the analysis and inspect a case where recalibration costs twice as much, run

```sh
python -I -S experiments/winner/report.py
python -I -S experiments/winner/lookup.py examples/winner/transfer-plan.json --counts examples/winner/transfer-counts.json
```

### When does the choice change the answer?

The [v0.13 study](docs/discordance-study.md) simulated two independent measurement and recalibration pairs from each pending baseline. On the first pair, only one action succeeded in **463 of 3,482 pending cases**. A screen fitted on earlier data flagged 25.0% of cases containing 75.4% of these disagreements. The observed disagreement rate was 40.07% inside the flagged group and 4.37% outside. The candidate gained four net successes over triage. Its simultaneous interval included zero, so the existing policy remains in place.

[View the figure](results/discordance/effects.svg) or read the [repeatability proof](docs/discordance-method.md). To check the study and inspect a baseline before either future draw, run

```sh
python -I -S experiments/discordance/report.py
python -I -S experiments/discordance/lookup.py examples/discordance/reversal-plan.json --counts examples/discordance/reversal-counts.json
```

In this selected example the original plan requests measurement. Only measurement succeeds in the first pair and only recalibration succeeds in the independent repeat. The [reproduction commands](docs/discordance-study.md#reproduction) verify all four outcomes.

### Estimating the non-target contribution from the baseline

The [v0.12 study](docs/observable-study.md) estimates how much the selected row's probability shifts relative to an equal split of the non-target mass at fixed response and target probability. The [portable diagnostic](standalone/leakage.py) verifies the original plan against external counts before computing the estimate and conservative bounds.

```sh
python -I -S standalone/leakage.py examples/observable/positive-plan.json --counts examples/observable/positive-counts.json
python -I -S experiments/observable/report.py
```

The example estimates a **+4.8479 percentage point** shift with outward bounds [+2.5765, +7.6742]. On 9,000 new synthetic subjects, mean absolute error was 0.304 points. The interval resolved the sign in 4,687 cases. Adding the estimate to a decision model produced nine more correct decisions than its base model and two fewer than triage. Neither difference excluded zero. Triage and all binding requests remain unchanged. See the [figure](results/observable/effects.svg), [mathematical derivation](docs/observable-method.md) and [reproduction commands](docs/observable-study.md#reproduction).

### How do non-target states affect this choice?

The [v0.11 study](docs/mixture-study.md) varied the non-target probabilities on four response matrices. The original comparison at N/K = 2/3 was unresolved. At 7/13 with 16,384 additional observations, an independent follow-up found that concentrating non-target mass on the state most often mistaken for the target reduced the advantage of measurement among pending cases by **11.61 percentage points** (95% interval 7.02 to 16.54). A switching threshold remains unknown.

The [grid](results/mixture/effects.svg) covers 12,600 synthetic cases. A [separately frozen comparison](experiments/mixture/CONFIRMATION.md) used 6,000 more. A [candidate score](docs/mixture-method.md) based on estimated masses lost 53 net correct decisions against triage on the grid, so it remains a research diagnostic. The public policies are unchanged.

Recompute the headline contrasts from the audited archives, inspect the diagnostic and verify the binding triage result with no numerical dependencies.

```sh
python -I -S experiments/mixture/report.py
python -I -S experiments/mixture/lookup.py examples/mixture/weighted-loss-plan.json --counts examples/mixture/weighted-loss-counts.json
python -I -S standalone/verify.py examples/mixture/weighted-loss-result.json --plan examples/mixture/weighted-loss-plan.json --initial-counts examples/mixture/weighted-loss-counts.json --increment examples/mixture/weighted-loss-increment.json
```

Here the candidate suggests measurement and triage requests calibration. The verified result is `above` with outward interval [0.267328, 0.410023]. The alternative remained inconclusive. See the [archive replay and regeneration instructions](docs/mixture-study.md#reproduction).

### Where does the preferred action change?

The [v0.10 study](docs/transition-study.md) tested nine ratios of main observations N to total calibration observations K. It held N + K at 20,480 and priced both additional blocks at 16,384. After the [main experiment](results/transition/effects.svg) on 13,500 synthetic subjects, a [separate confirmation](results/transition-confirmation/summary.json) on 5,400 fresh subjects favored measurement at N/K = 7/13 and recalibration at 7/9. At 2/3 the direction remained unclear. This does not identify an exact switching threshold.

The full response direction changed eight of 7,089 pending choices compared with the single-row rule. It lost 27 net correct answers against triage. The public policies are unchanged. Read the [mathematical argument](docs/transition-method.md) and [examples](examples/transition/index.json) before interpreting the cohort averages.

From this checkout, inspect the unresolved group and verify the individual proof with standard Python.

```sh
python -I -S experiments/transition/lookup.py examples/transition/unresolved-plan.json --counts examples/transition/unresolved-counts.json
python -I -S standalone/verify.py examples/transition/unresolved-result.json --plan examples/transition/unresolved-plan.json --initial-counts examples/transition/unresolved-counts.json --increment examples/transition/unresolved-increment.json
```

The lookup matches the 749 pending cases in the pooled main study at 2/3. It never chooses a simulated geometry or alters the original plan. The individual result is `inconclusive` with outward interval [0.159502, 0.273720]. See [reproduction](docs/transition-study.md#reproduction) for the full checks.

### When does measurement beat recalibration?

The [v0.9 study](docs/advantage-study.md) compared both actions for 5,743 pending cases in a held-out sample of 9,600 synthetic subjects. When calibration counts outnumbered main observations four to one, measurement won in all four groups. With the reverse imbalance, recalibration won in all four. With equal totals, recalibration won at low observed contrast. Both high-contrast groups remained unclear. The [figure](results/advantage/effects.svg) shows simultaneous intervals. These results apply to the studied populations, budgets and equal prices.

A rule fitted on 4,800 separate subjects lost four correct answers relative to `triage`. It stays in the study code. The [cohort lookup](experiments/advantage/lookup.py) accepts a verified symmetric cross triage plan and its initial counts. It reports an average comparison using the included archives. It leaves the original acquisition request binding. From this checkout, run

```sh
python -I -S experiments/advantage/lookup.py examples/advantage/measure-plan.json --counts examples/advantage/measure-counts.json
python -I -S standalone/verify.py examples/advantage/measure-result.json --plan examples/advantage/measure-plan.json --initial-counts examples/advantage/measure-counts.json --increment examples/advantage/measure-increment.json
```

The first command matches a group of 454 pending subjects. Measurement gained 57.27 percentage points. The second checks the individual `above` verdict. The [examples](examples/advantage/index.json) also include a case in which the action favored by the group failed to resolve the target. The [method](docs/advantage-method.md) and [reproduction instructions](docs/advantage-study.md#reproduction) explain the distinction.

### Does a width adjustment improve the choice?

In the [v0.8 paired study](docs/choice-study.md), adding projected interval width to the acquisition forecast changed 117 of 4,252 pending choices. It gained four correct decisions and lost two in the reference suite. It gained none and lost none on six new simulated responses. **The adjustment did not meet the replacement criterion.** For the studied cross design, retain `triage` as the research baseline. The CLI defaults remain `sensitivity` and `uniform`.

The opt-in `adjusted` rule requires `--region cross`, independent streams and equal total spending on the two possible blocks. Its signed score chooses the acquisition only. The [ten simultaneous intervals](results/choice/effects.svg) compare both selectors with fixed actions. The [examples](examples/choice/index.json) show a win and a loss chosen after evaluation. To reproduce the win, run

```sh
python -m axiom plan examples/choice/win-counts.json --target 3 --threshold 0.25 --budget 12288 --policy adjusted --region cross --out run/choice-plan.json
python -m axiom finish run/choice-plan.json examples/choice/win-adjusted-increment.json --out run/choice-result.json
python -I -S standalone/verify.py run/choice-result.json --plan run/choice-plan.json --initial-counts examples/choice/win-counts.json --increment examples/choice/win-adjusted-increment.json
```

The request is `measure`. The final interval rounds outward to [0.250361, 0.310199], giving `above`. The paired calibration remains inconclusive. [Recheck the full study](docs/choice-study.md#reproduction) to assess the rule across both suites.

### Can a different confidence region save observations?

In the [v0.7 study](docs/regions-study.md), cross allocation reduced inconclusive answers from 547 to 309 in 3,600 paired synthetic subjects. It avoided 483 additional blocks. Prioritizing one fixed row lost decisions overall when measured labels could change. See the [six paired comparisons](results/regions/effects.svg) and [coverage proof](docs/regions-method.md).

Choose the method **before collecting observations**. The option `--region uniform` retains equal tail budgets for all cells and remains the default outside fixed 2 × 2 inference. The option `--region focus --focus-row 3` gives a predeclared measured row 75% of the error budget within each stream. The option `--region cross` selects each priority row using only the other streams. **Cross requires independent measurement and calibration streams**, including independent calibration columns. Both new options work for fixed `infer` and for `plan --policy triage`. Their assignments stay fixed throughout acquisition. Do not run several methods and keep the most favorable verdict.

The [paired examples](examples/regions/index.json) include a win and a loss. Reproduce the win from counts in a fresh output directory with

```sh
python -m axiom plan examples/regions/win-counts.json --target 3 --threshold 0.25 --budget 12288 --policy triage --region cross --out run/region-plan.json
python -m axiom finish run/region-plan.json examples/regions/win-cross-increment.json --out run/region-result.json
python -I -S standalone/verify.py run/region-result.json --plan run/region-plan.json --initial-counts examples/regions/win-counts.json --increment examples/regions/win-cross-increment.json
```

The initial request is `calibrate`. The verified final result is `at_or_below` with outward interval [0.135005, 0.246438]. For a complete study replay, see the [reproduction instructions](docs/regions-study.md#reproduction).

### Can tighter calculation save a block?

Use `--policy triage` to check whether a tighter optimization proof could resolve the question on the current observations. Two feasible tables on opposite sides of the threshold rule out that possibility. Otherwise AXIOM can try one tighter endpoint solve and recover rational multipliers. A successful `refine` is complete with zero new draws. If ambiguity remains, the [resolution rule](docs/resolution-method.md) chooses the acquisition. The default remains `sensitivity`.

In [4,800 new simulated trials](docs/triage-study.md), all 2,434 pending native proofs certified that both answers were feasible. No collection was saved. A separate rounding stress test avoided 346 calibration blocks. All 346 were already decisive at native precision. See the [paired intervals](results/refinement/effects.svg), [method](docs/triage-method.md) and [reproduction instructions](docs/triage-study.md#reproduction).

Try three decisions on the same synthetic counts. The first threshold was deliberately placed near a numerical boundary for testing. The two acquisition examples use a common threshold and different calibration prices. Use a fresh filename for each output.

```sh
python -m axiom plan examples/counts.json --target 3 --threshold 0.4403990839742102 --budget 8192 --policy triage --out run/triage-refine.json
python -I -S standalone/verify.py run/triage-refine.json --counts examples/counts.json
python -m axiom plan examples/counts.json --target 3 --threshold 0.45 --budget 8192 --policy triage --out run/triage-calibrate.json
python -m axiom plan examples/counts.json --target 3 --threshold 0.45 --budget 8192 --calibration-cost 4 --policy triage --out run/triage-measure.json
```

The [example index](examples/triage/index.json) also includes an upper-bound refinement and an attempt that still needs data. Inspect `request.numerical` for the feasible masses, old and new bounds, and whether an attempt ran. Call `finish` only for a plan at stage `collect`. For example, the archived recalibration request can be completed and checked with

```sh
python -m axiom finish examples/triage/calibrate-plan.json examples/adaptive/calibrate-increment.json --out run/triage-result.json
python -I -S standalone/verify.py run/triage-result.json --plan examples/triage/calibrate-plan.json --initial-counts examples/counts.json --increment examples/adaptive/calibrate-increment.json
```

### Which frequencies help the choice?

The [v0.5 attribution experiment](docs/attribution-study.md) held the resolution algorithm fixed across 8,000 new synthetic subjects. Among the 3,951 who needed another block, matching the main measurements to the subject contributed an estimated **+12.79 percentage points** to the rate of correct decisions. Matching calibration contributed −0.87 points, with a simultaneous interval from −2.24 to +0.49. This does not justify dropping calibration. The stop and final proof always use the subject's own counts. See the [four scoring combinations](docs/attribution-method.md) and [simultaneous intervals](results/attribution/effects.svg).

Run this single-record audit and the ordinary terminal proof check with standard Python. The archived trial compares four scoring inputs. The actual request was measurement and its verified answer was inconclusive. In this simulated trial recalibration would have given a decisive answer.

```sh
python -I -S experiments/attribution/audit.py results/attribution --record part_00 4
python -I -S standalone/verify.py examples/attribution/calibration-result.json --plan examples/attribution/calibration-plan.json --initial-counts examples/attribution/calibration-counts.json --increment examples/attribution/calibration-increment.json
```

The [example names](examples/attribution/index.json) identify which scoring input was replaced in the experiment. The CLI and ordinary proof API accept only the subject's baseline and requested increment. [Full reproduction instructions](docs/attribution-study.md#reproduction) include the portable audit, independent numerical checks and simulation.

### Do observed frequencies help?

In [4,800 synthetic trials](docs/frequency-study.md) with the same observable design, the resolution policy answered 84.31% correctly. With the same early stop and protection, always measuring answered 80.42% and always calibrating answered 74.46%. Using an independent sample from the same population to choose the action also lost decisions. Precommitted measurement with the full error budget and no initial decision answered 88.08%, spending the entire additional budget each time. See the [simultaneous comparisons](results/frequencies/gains.svg).

The `--policy contrast` option uses calibration frequencies alone to choose the action after the common stop check. It needs no projected LP solves. Its observed correct-decision rate was 83.46%. See the [score, assumptions and donor comparison](docs/frequency-method.md). The default policy remains sensitivity.

Two [archived examples](examples/frequencies) have identical sizes, prices, threshold and protection. One requests measurement and remains inconclusive. The other requests recalibration and finishes above 0.25. To reproduce the latter with fresh output names, run

```sh
python -m axiom plan examples/frequencies/calibrate-counts.json --target 3 --threshold 0.25 --budget 12288 --policy contrast --out run/contrast-plan.json
python -m axiom finish run/contrast-plan.json examples/frequencies/calibrate-increment.json --out run/contrast-result.json
python -I -S standalone/verify.py run/contrast-result.json --plan run/contrast-plan.json --initial-counts examples/frequencies/calibrate-counts.json --increment examples/frequencies/calibrate-increment.json
```

In Python, use `plan(counts, 3, "0.25", 12288, policy="contrast")`. See the [audit, simulation and timing commands](docs/frequency-study.md#reproduction) for the full study.

### Resolution probability per unit cost

The `--policy resolution` option predicts the chance of a decisive interval at each action's own confidence level and divides by the actual additional spend. The optional `--calibration-cap` bounds spending on the calibration block only. `request.resolution_ticks` divided by `request.probability_scale` gives approximate forecasts. The two projected data sets are hypothetical. Only the observed prefix or final proof can establish a decision.

In [4,000 fresh synthetic trials](docs/resolution-study.md), the policy passed all six prespecified comparisons. At four times the calibration price, with weighted protection, it resolved 46 of 400 trials versus zero for weighted sensitivity. A simple cost-balance rule picked the same actions in all three primary settings. Forecasts showed bias, and prioritizing cost lost decisions in a capped readout case. These limits support keeping the original defaults. See the [derivation](docs/resolution-method.md) and [paired estimates](results/resolution/primary.svg).

Run this example with the supplied synthetic block and fresh output paths. The plan requests measurement. The result remains inconclusive at 0.45.

```sh
python -m axiom plan examples/counts.json --target 3 --threshold 0.45 --budget 8192 --calibration-cost 4 --policy resolution --protection weighted --out run/resolution-plan.json
python -m axiom finish run/resolution-plan.json examples/adaptive/measure-increment.json --out run/resolution-result.json
python -I -S standalone/verify.py run/resolution-result.json --plan run/resolution-plan.json --initial-counts examples/counts.json --increment examples/adaptive/measure-increment.json
```

The [shipped plan and result](examples/resolution) can also be checked directly. For Python callers use `plan(..., policy="resolution", protection="weighted", calibration_cost=4)`. The [reproduction commands](docs/resolution-study.md#reproduction) cover the experiment and audit.

### Sensitivity policy

The defaults are `--policy sensitivity --protection symmetric`. The [earlier study](docs/adaptive-study.md) found that simultaneous protection can cost substantial power.

The original example at 0.45 asks for 2,048 new draws per prepared state. The supplied synthetic increment demonstrates a complete run. Use fresh output paths.

```sh
python -m axiom plan examples/counts.json --target 3 --threshold 0.45 --budget 8192 --out run/plan.json
python -I -S standalone/verify.py run/plan.json --counts examples/counts.json
python -m axiom finish run/plan.json examples/adaptive/calibrate-increment.json --out run/final.json
python -I -S standalone/verify.py run/final.json --plan run/plan.json --initial-counts examples/counts.json --increment examples/adaptive/calibrate-increment.json
```

Read `request.action` and `stage`. With `stop`, the plan is already complete. With `measure`, supply just the new `y` vector in a JSON object. With `calibrate`, supply just the new `cal` matrix. Keep a trusted copy of the plan before acquisition. The CLI validates what was submitted and does not control hardware. Do not plan again on the final counts.

The two [synthetic workflows](examples/adaptive) illustrate different prespecified costs. The default unit cost gives `calibrate` and an outward final interval [0.439724, 0.496719]. With `--calibration-cost 4` the action is `measure`, using `measure-increment.json`, with interval [0.441007, 0.504117]. Both outcomes remain inconclusive. A separate 0.44 example stops immediately. These alternatives illustrate the API. Do not select a design after looking at the results. The default protection is symmetric. The optional `--protection weighted` performed poorly in the 4× cost control.

```python
from axiom.adaptive import plan, finish
from axiom_portable.verify import load, inspect_proof

baseline = load("examples/counts.json")
locked = plan(baseline, target=3, threshold="0.45", budget=8192)
action = locked["request"]["action"]
if action == "stop":
    print(inspect_proof(locked, counts=baseline))
else:
    block = load(f"examples/adaptive/{action}-increment.json")
    proof, limits = finish(locked, block)
    print(inspect_proof(proof, pinned=locked, initial=baseline, increment=block))
```

To check the shipped experiments and regenerate the tables with standard Python, run the following from the repository root.

```sh
python -I -S experiments/adaptive/audit.py results/adaptive
python -I -S experiments/adaptive/summarize.py results/adaptive
python -I -S experiments/adaptive/weighted_audit.py results/adaptive/weighted
```

To repeat both simulations with the installed package, use fresh directories. The comparisons check the decompressed records against the archived audit digests.

```sh
python -m experiments.adaptive.simulate --out run/symmetric
python -m experiments.adaptive.weighted --out run/weighted
python -I -S experiments/acquisition/compare.py results/adaptive run/symmetric
python -I -S experiments/acquisition/compare.py results/adaptive/weighted run/weighted
```

## Measurement versus calibration

The [acquisition study](docs/acquisition.md) compares fixed spending options with 8,192 more draws. At the broad detector with a true probability of 5% and threshold of 15%, a new 1,600-replicate confirmation found that **the preferred action reversed with the starting counts**. Starting at 16,384 main / 8,192 calibration, calibrating reduced inconclusives by 29.75 percentage points versus measuring. Starting at 8,192 / 16,384, measuring won by 13.50 points. Equal per-draw cost and stationary response are assumed. See [primary results](results/acquisition/primary.csv), [confirmation](results/acquisition/confirmation/contrasts.csv) and [figure](results/acquisition/confirmation/decisions.svg).

Recheck the stored proofs and regenerate tables without numerical dependencies. These commands overwrite derived tables only.

```sh
python -I -S experiments/acquisition/audit.py results/acquisition
python -I -S experiments/acquisition/summarize.py results/acquisition
python -I -S experiments/acquisition/confirm_audit.py results/acquisition/confirmation
python -I -S experiments/acquisition/figure.py results/acquisition/confirmation
```

To repeat both simulations use fresh output directories from the repository root. The comparison commands check the scientific records against the shipped audits. The last command reproduces the optional numerical sensitivity analysis.

```sh
python -m experiments.acquisition.simulate --out run/acquisition
python -m experiments.acquisition.confirm --out run/confirmation
python -I -S experiments/acquisition/compare.py results/acquisition run/acquisition
python -I -S experiments/acquisition/compare.py results/acquisition/confirmation run/confirmation
python -m experiments.acquisition.refine results/acquisition
```

The fixed-design API `axiom.certificate.infer_with_witnesses(counts, target, alpha="0.05")` returns the portable proof, exact outer limits and two feasible inner matrices. The [numerical checks](docs/acquisition.md#would-more-accurate-optimization-help) explain how these matrices distinguish statistical ambiguity from optimization error.

## Pilot evidence and reproduction

- [Mathematics and proof format](docs/mathematics.md) gives assumptions, verification algorithms, resource limits and decision semantics.
- [Pilot audit](docs/reproduction.md) records exact replay, solver sensitivity and a reproducible empty-set counterexample.
- [Study report and limitations](docs/study.md) separates selection gains from discarded observations. Prediction recovered the pilot cost in two of six configurations. The wide detector left one entire configuration undecided.
- [Frozen design](experiments/PROTOCOL.md), [parameters](experiments/protocol.json), [raw trials](results/study/trials.csv), [summary](results/study/summary.csv) and [paired contrasts](results/study/contrasts.csv) accompany all 9,000 proofs.

Long jobs are separate from pytest. The first command checks the shipped study with the standard library. The remaining commands run a fresh copy of the frozen study. Use a new study directory.

~~~sh
python -I -S experiments/audit.py results/study
python experiments/run.py --out run/study --workers 3
python -I -S experiments/audit.py run/study
python -I -S experiments/summarize.py run/study
python -I -S experiments/compare.py results/study run/study
~~~

The [optional historical replay](docs/reproduction.md#optional-reference-files) requires the separately supplied pilot. A normal clone contains the independent AXIOM implementation, its tests and its experimental results. The original pilot studies used synthetic counts. The later optical and IBM studies use archived records.

## Repository size and quick access

The full checkout includes about 463 MiB of compressed experimental records. Some tests read these archives. For only the portable demonstration, use a sparse clone with GitHub access and Python 3.12.

~~~sh
git clone --filter=blob:none --sparse https://github.com/01110100chony/Axiomful.git
cd Axiomful
git sparse-checkout set standalone examples
python -I -S standalone/verify.py examples/certificate.json --counts examples/counts.json --threshold 0.44
~~~

Run `git sparse-checkout disable` before installing, testing or reproducing the full study.

## License and citation

The [derived optical records](examples/optical/) are credited to E. Alpaydin and C. Kaynak, [UCI Machine Learning Repository](https://doi.org/10.24432/C50P49), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Transformations and provenance](docs/optical.md#source-and-reproduction).

AXIOM is distributed under the [Apache License, Version 2.0](LICENSE). See the [attribution notice](NOTICE) and [citation metadata](CITATION.cff). Cite the exact commit and experimental protocol when reporting results. External dependencies retain their own licenses. The original pilot software, archive and project brief are outside this distribution.
