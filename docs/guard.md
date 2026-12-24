# How much of a calibration still applies?

An old calibration can give a numerically valid proof and a wrong direction. We separate a diagnostic question about **change in the controls** from the decision about the source. The decision uses fresh controls even if the change test is silent. An uncertain pilot can request one predetermined block of additional controls.

[Protocol](../experiments/guard/PROTOCOL.md) · [Lean proof](../formal/Axiom/CalibrationGuard.lean) · [IBM records](../results/guard/archive.csv) · [Model study](../results/guard/models.json) · [Run the guard](#run-the-guard)

## Scope

To estimate a source-to-control gap when ordinary acquisition commands can be verified, see the [post-acquisition verification study](verification.md). Its fixed-record bound concerns the observed table. Its process calculation uses a joint budget for the audit and inference. Substituting an estimated gap as a fixed input here would ignore its sampling risk.

Use this policy for two commands, two measured outcomes and the strict question $x>t$ about the probability of command zero. Use the regular [binary calculation](binary.md) for a fixed one-look experiment with an established calibration. The guard is opt-in and does not change earlier certificates.

We assume seven fixed-size counts with binomial marginals. These are one source count, two historical control counts, two current pilot counts and two cumulative current counts including the pilot. Each count is the number of zero readouts. The pilot and cumulative samples must have the same underlying response per command. A potential full sample must be defined even if acquisition stops early. Each stream has a prescribed size before inspecting outcomes. The seven counts may be dependent. The result does not assume a binomial law conditional on the decision to continue.

Let $a_0,b_0$ be the old probabilities of reading zero, and $a,b$ the current control probabilities for commands zero and one. We distinguish

- $D=\max(|a-a_0|,|b-b_0|)$, the change in control response. A chosen operational tolerance $d$ describes a material change.
- $g$, an **external** upper bound on each absolute difference between the current control and source responses. For actual source response $u,v$, require $|u-a|,|v-b|\le g$ and $q=xu+(1-x)v$. A tolerance on $D$ alone cannot bound $g$.

This is a comparison of two response regimes. It does not date a change point or monitor indefinite repeated use. Arbitrary within-block changes, label errors and an unrepresentative control path can violate the model. An old calibration selected for unusually low error may also violate its marginal premise. Repeated runs sharing the same old record have no simultaneous guarantee across runs here.

## Evidence and action

For each rate use the outward [binary grid](binary.md) with tail allowance $1/280$. Keep the source band unchanged at both looks. For each current column intersect the pilot band with the cumulative band when the latter is collected. If the intersection is empty, stop with a conflict. A pilot already equal to the entire budget has no second look. We retain the conservative allocation in this case.

For history $[L,U]$ and current $[l,h]$, the absolute change lies between $\max(0,L-h,l-U)$ and $\max(U-l,h-L)$. Take the maximum of the two lower endpoints and the maximum of the two upper endpoints. The resulting interval is sharp over the rectangular bands. Write it as $[D_L,D_U]$.

| Evidence | Report | Historical action |
|---|---|---|
| $D_U\le d$ | within | Within tolerance for the two control regimes |
| $D_L>d$ | exceeded | Retire the old calibration |
| Otherwise | unresolved | Quarantine it |
| Current bands are disjoint | conflict | Quarantine and investigate |

A separate flag tests $D_L>0$. A statistically detectable change can fit inside the tolerance. Conversely, failure to show a difference does not show equivalence. See [Lakens, 2017](https://journals.sagepub.com/doi/full/10.1177/1948550617697177) for the distinction. Here we bound both directions of both columns simultaneously. No historical counts are pooled into the current response.

Expand each current band to $[\max(0,l-g),\min(1,h+g)]$. Project against the source band using the two exact mixture inequalities. A lower endpoint above $t$ gives **above**, an upper endpoint at or below $t$ gives **at_or_below**. A conflict between source and response stops the procedure. If a nonempty pilot interval still straddles the threshold, collect the requested increment once. A remaining ambiguity is a terminal abstention. An alarm can coexist with a sound current decision.

### Why stopping is allowed

The seven potential bands cover simultaneously except on an event of probability at most $14/280=0.05$ by the union bound. On coverage the true current probabilities belong to both the pilot and its intersection with the cumulative bands. Hence both reported drift intervals contain $D$, and both expanded projections contain $x$ under the stated gap. Both looks are valid on the same event. Choosing between them spends no additional error budget.

[CalibrationGuard.lean](../formal/Axiom/CalibrationGuard.lean) proves containment for the drift interval, the tolerance implications, coverage after gap expansion, validity of the projection and decision, and the finite-sample union bound in **Axiom.Guard.simultaneous**. The theorem uses the existing binomial tail checks and finite marginal laws on a common sample space. It quantifies over the two looks. Input parsing, the Python implementation, physical representativeness and the experiments are outside the proof.

This is a bound per planned experiment. It does **not** bound errors among issued directions. For a distinct validation problem see [selective risk](selective.md). A validation certificate for the original policy does not apply to this new policy.

## Run the guard

Use Python 3.12. From a checkout with the package installed, run

~~~sh
python -m axiom guard results/guard/plan.json results/guard/counts.json
python -m axiom guard results/guard/plan.json results/guard/counts.json --assume-model --check results/guard/pilot.json
python -m axiom guard results/guard/plan.json results/guard/counts.json --increment results/guard/increment.json --assume-model --check results/guard/final.json
~~~

The same arguments work with **python -I -S standalone/guard.py** next to verify.py. Use **--out** with an unused path to save a report. **--check** recomputes every field from the supplied plan, counts, optional increment and assertion flag. A digest binds content, without authenticating provenance or proving that the plan preceded acquisition. Keep the original inputs separately.

| Input | Fields |
|---|---|
| [Plan](../results/guard/plan.json) | source is the number of unknown trials. history, pilot and total are counts **per command**. Each size is an integer from 1 through 32,768 with pilot at most total. threshold, tolerance and max_gap are decimal strings in [0,1]. max_gap must lie on the grid of $10^{10}$. |
| [Counts](../results/guard/counts.json) | source is the zero count. history and pilot contain two zero counts in command order 0, 1. |
| [Increment](../results/guard/increment.json) | additional contains only the new zero counts in command order. Collect exactly total minus pilot trials per command. No increment is accepted after a terminal pilot. |

Without **--assume-model**, the top-level action is assumptions_required, interval is null and the decision is inconclusive. The conditional calculations remain visible for inspection. A user assertion cannot verify the model. Under the assertion, use_current releases a direction, recalibrate requests the extra block, and withhold ends without a direction. Read the conditional look fields for the reasons, exact rational endpoints and drift ticks divided by $10^{10}$. Do not keep collecting or switch plans after seeing the answer.

In the [Kingston example](ibm.md#exploratory-transfer-near-50), the historical calculation made a false above decision at $x=0.45$. The guard sees 2,386 zeros out of 4,096 source readings. The old control columns had 4,076 and 117 zeros out of 4,096 each. The current pilot has 128 and 32 zeros out of 128 each. The estimated change is bounded by 11.87 to 34.37 percentage points rounded outward. Retire the old calibration and collect 3,968 additional controls per command. With those readings the change is bounded by 15.27 to 20.13 points and the projected interval is [0.435532, 0.511617] rounded outward. Abstention preserves the ambiguity. The assertion flag here only replays a conditional calculation on constructed data.

## IBM retrospective stress test

The [frozen protocol](../experiments/guard/PROTOCOL.md) at commit 71b1850 used the original [IBM data](https://doi.org/10.5281/zenodo.20768087) and [QASM audit](ibm.md#why-the-circuit-map-matters). The four historical mistakes were already known. We kept all 16 eligible snapshots (14 Kingston, 2 Pittsburgh) and the same cyclic matches, source selectors and five probabilities per snapshot. None of the Fez records had an eligible match. The fresh pilot is a prefix of the local calibration half, disjoint from that case's source half. We confirmed all 80 pairs of historical and local results before scoring.

The primary plan uses 128 pilot shots per command, $d=0.05$, $g=0$. In 3 of the 16 snapshots the 512-shot sensitivity pilot consumes the entire local budget. These stop at the first look with no extra observations. The historical baseline and the full calibration comparator use the ordinary fixed binary rule with nominal 5% error. The alarm-only comparator blocks the old decision when the pilot establishes a change above tolerance or detects incompatibility. It is deliberately unsafe.

| Method | Issued / 80 | Wrong | Withheld | Fresh control shots |
|---|---:|---:|---:|---:|
| Old calibration | 61 | 4 | 19 | 0 |
| Block only on pilot alarm or conflict | 56 | 2 | 24 | 20,480 |
| Guard | 56 | 0 | 24 | 225,536 |
| Full recalibration | 56 | 0 | 24 | 476,160 |

All 80 guard outcomes, including the 24 abstentions, matched full recalibration. The guard requested the second block in 39 cases. The pilot found one snapshot above tolerance, five within and ten unresolved. The four known mistakes are concentrated in three snapshots. In the table all four cases used the extra block.

| Source and requested probability | Pilot | Final control status | Historical | Guard |
|---|---|---|---|---|
| Kingston d9 r9 job 4, 45% | Exceeded | Exceeded | Above | Inconclusive |
| Kingston d9 r9 job 4, 50% | Exceeded | Exceeded | Above | Inconclusive |
| Kingston d9 r9 job 5, 55% | Unresolved | Exceeded | At or below | Above |
| Pittsburgh d9 r9 job 6, 50% | Unresolved | Unresolved | Above | Inconclusive |

The same pilot is reused for five conditional scenarios. Costs count each as a separate hypothetical run, ignoring historical and source costs common to the comparison. The 52.63% reduction is a comparison of labelled shots under that accounting. No new device time was purchased or measured. The file order has no demonstrated timing interpretation. These dependent, retrospectively mixed observations cannot validate either the binomial laws or physical transfer. Zero observed errors supplies no future guarantee.

| Pilot per state | Gap | Fresh controls | Extra blocks | Guard issued | Guard wrong | Alarm-only wrong |
|---:|---:|---:|---:|---:|---:|---:|
| 32 | 0 | 287,744 | 48 | 56 | 0 | 4 |
| 128 | 0 | 225,536 | 39 | 56 | 0 | 2 |
| 512 | 0 | 169,984 | 16 | 56 | 0 | 1 |
| 128 | 0.05 | 293,888 | 48 | 43 | 0 | 2 |

In this archive a larger pilot often avoided an expensive jump straight to the full budget. The 512 design is a sensitivity arm. We have no basis to select it as a universal optimum. The [summary by snapshot](../results/guard/archive.json) counts any missing interval as a miss, including a blocked historical answer. In [archive.csv](../results/guard/archive.csv) y is the source count, a and b are old counts, c and d the pilot and e and f the hypothetical increment, including for early stops. lower_tick and upper_tick describe the pilot change. low and high describe the final guarded source interval.

## Controlled simulation

We used 4,096 draws per seed and profile, with seeds 835097 and 219421. The [specified laws](../experiments/guard/PROTOCOL.md) have 1,024 source observations, 1,024 historical and current observations per command and 128 current pilot observations per command. Counts use exact integer binomial CDFs and pseudorandom uniforms. The three twin arms reuse the same data. The 98,304 evaluations therefore include paired replays. We report descriptive pooled counts below, each row out of 8,192.

| Profile | Pilot exceeds tolerance | Final exceeds tolerance | Old wrong | Alarm-only wrong | Guard issued | Guard wrong | Full issued | Full wrong |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stable, x=75% | 0 | 0 | 0 | 0 | 8,192 | 0 | 8,192 | 0 |
| Stable, tie | 0 | 0 | 2 | 2 | 2 | 1 | 10 | 5 |
| Change exactly 5 pp | 1 | 1 | 310 | 310 | 1 | 1 | 7 | 4 |
| Change 8 pp | 92 | 875 | 1,708 | 1,684 | 0 | 0 | 5 | 4 |
| Up 20 pp | 7,271 | 8,192 | 6,185 | 662 | 219 | 0 | 547 | 0 |
| Down 20 pp | 7,284 | 8,192 | 6,180 | 648 | 219 | 0 | 531 | 0 |
| Reversed | 8,192 | 8,192 | 8,192 | 0 | 8,192 | 0 | 8,192 | 0 |
| Singular | 8,192 | 8,191 | 3 | 0 | 0 | 0 | 0 | 0 |
| Clean, tie | 0 | 0 | 39 | 39 | 28 | 18 | 67 | 38 |
| Twin | 0 | 0 | 0 | 0 | 5,063 | 0 | 6,231 | 0 |
| Hidden, false gap | 0 | 0 | 6,212 | 6,212 | 5,063 | 5,063 | 6,231 | 6,231 |
| Hidden, valid gap | 0 | 0 | 6,212 | 6,212 | 0 | 0 | 6,231 | 6,231 |

The final diagnostic is recorded at the stopping time. It can become a conflict after continuation. A stable channel with $x=0.75$ needed no additional controls, although no pilot demonstrated equivalence at the chosen tolerance. Conversely a real 8-point change was usually unresolved even after continuation. The guard abstained throughout that profile. Near the threshold its wider bands can sacrifice correct decisions compared with full recalibration. An alarm is a diagnostic, not a guarantee.

The [per-seed results](../results/guard/models.json) include simultaneous 99% Monte Carlo intervals for the seven prespecified probabilities in each of 24 cells, with a tail budget of $1/33600$ and endpoints in ticks of $10^{-10}$. These intervals concern simulation precision under independent model draws. They do not apply to the IBM rows. The joint failure indicator counts any used look with conflict, an incorrect drift bound or missed truth. For every correctly specified arm, including the protected replay, the simultaneous upper endpoint was at most 1.016%, below the 5% stress criterion. This does not tighten the general theorem. No conditional risk threshold was tested.

### Failure that no change detector can resolve

Both worlds have controls $(0.96,0.04)$ at every look. In the twin world $x=131/230$ and the source follows the controls. In the hidden world $x=0.45$ and the second response changes to $0.24$ for the source only. The two source probabilities are identical,

$$
0.04+0.92(131/230)=0.24+0.72(0.45)=0.564.
$$

The full count vectors have the same joint distribution, yet the correct directions are opposite. Any fixed or randomized rule using only these observations has the same probabilities of each direction in both worlds. The two unconditional error probabilities sum to the issuance probability. Keeping both at most 5% therefore requires issuing at most 10% of the time on this pair. If any directions are issued, one world has conditional error at least 50%. More samples from these same streams cannot resolve the ambiguity.

Claiming $g=0$ in the hidden world violates the model. The paired observation and decision hashes coincide with the twin, and every guarded issuance is wrong. With $g=0.20$ all guarded cases abstain. The other comparators ignore this protection. The correct gap must come from external evidence, such as independent physical controls on the source path.

### Exact checks and risk among decisions

The [small exact audit](../results/guard/exact.json) enumerates 44,800 count paths per model, four models, with integer binomial weights. It abstained on every path. This checks probability accounting but gives no informative estimate of risk among releases.

In the clean tie case the samples had 9/10 and 9/18 wrong among emitted decisions. The [supplementary analysis](../experiments/guard/BOUNDARY.md) at a38a76c follows those observations. It integrates the entire source law and all pilot and incremental error counts up to 12 per block in [integer arithmetic](../experiments/guard/boundary.py). History is irrelevant for issuance. At these counts the orientation is positive. The calculation partitions source counts into incompatible, lower, ambiguous and upper regions by monotonicity of the endpoints. Only the ambiguous region reaches the second look. Every omitted outcome, jointly at most $3.2\cdot 10^{-11}$ in probability, is assigned adversarially when bounding each rate. For the conditional ratio, assign all omitted mass to correct decisions for the lower limit and to errors for the upper limit.

The [enclosures](../results/guard/boundary.json) give 0.30212360% to 0.30212361% issuance and 0.15106180% to 0.15106181% wrong per run, rounding outward. **Among decisions the error lies between 49.99999948% and 50.00000052%.** These bounds describe this exact model and the two-look policy. If a conditional guarantee is required, a separate study on the actual deployed rule is necessary.

## Reproduction

Install the development dependencies from the repository root. The archived packed records and wiring table suffice. No network or IBM account is used by these commands.

~~~sh
python -m experiments.guard.run
python -m experiments.guard.boundary
python -m experiments.guard.crosscheck
python -m pytest -q -W error tests/test_guard.py
python -I -S scripts/check_formal.py
~~~

The last command requires the pinned [Lean environment](formal-verification.md). The first two compare results byte for byte by default. Reserve --write for intentional regeneration. The [second implementation](../experiments/guard/crosscheck.py) imports neither the producer nor its verifier. It reconstructs the archived observations and model draw hashes, checks decisions via threshold inequalities and compares Monte Carlo limits using SciPy beta quantiles. It shares the planned generator, seeds and packed source data. The production checker relies on integer comparisons. The end-to-end portable reports exercise all archive cases and the first 16 observations of each simulated cell. Remaining simulated cases use the same arithmetic functions without serializing CLI reports.

The archived calibration counts derive from Samuel Stein's [IBM repetition-code dataset v0.1](https://doi.org/10.5281/zenodo.20768087), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). AXIOM selects the verified layouts, majority-decodes the readouts and partitions them into controls and offline mixtures. The source archive contains no observation of the true physical state immediately before measurement.
