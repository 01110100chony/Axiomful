# AXIOM 0.26 · Can hidden controls expose selective readout?

[Protocol](../experiments/blind/PROTOCOL.md) · [Parameters](../experiments/blind/protocol.json) · [Summary](../results/blind/summary.json) · [45 paired comparisons](../results/blind/risks.csv) · [Independent calculations](../results/blind/audit.json) · [Full replay](../results/blind/crosscheck.json) · [Formal inventory](../results/formal/audit.json)

**An alert can reveal a discrepancy. Silence cannot establish successful blinding.** At the 50% boundary with 10% selective replacement toward zero, the hidden controls raised an alert on all 16,384 simulated runs when fully concealed. Every answer was withheld. With the same distortion and full recognition of the controls, the audit never raised an alert. Falsely assuming successful blinding would have released 16,371 wrong answers. The checker therefore withholds the verdict by default.

![Alert rates and false decisions when the shared response is assumed, including falsely, under varying recognition](../results/blind/comparison.svg)

This is an experimental binary protocol for asking whether the probability of true state 0 strictly exceeds one half. The data are synthetic. No hardware, preparation method or information barrier has been validated. The [original sequential command](sequential-stopping.md) and the multinomial inference policy are unchanged.

## Which observations are informative?

In each cycle, draw four distinct ordered positions uniformly among the 5,040 possibilities. The analyst has a private plan. The instrument sees only two controls and eight slots labelled Q.

| Private role | Quantity | Prepared state | Instrument label |
|---|---:|---|---|
| A | 1 | 0 | A |
| B | 1 | 1 | B |
| C | 1 | 0 | Q |
| D | 1 | 1 | Q |
| Q | 6 | Unknown source | Q |

The analyst needs a trusted way to prepare C and D. Masking a CSV column leaves physical side channels, timing, metadata and preparation artifacts unresolved. The recognition parameter below models a failure of this separation. Hiding the labels from the analysis algorithm would defeat the audit.

### An exact limit on identification

Consider identity readout with replacement toward 0. The true source probability is $x$, the replacement probability for unknowns is $\delta$, and the detector independently recognizes each hidden control with probability $\rho$. It spares recognized and visible controls. The zero readout probabilities, conditional on private roles, are

$$
q=x+(1-x)\delta,\qquad a=c=1,\qquad b=0,\qquad d=(1-\rho)\delta.
$$

Given the assignments assume independent readouts. The roles have the same randomized law across worlds. The [Lean proof](../formal/Axiom/BlindIdentity.lean) factors the full labelled record probability over an arbitrary finite schedule. Equality holds even for an observer who receives the private plan. The schedule variable may include independent random coins used by the analysis.

| World | True $x$ | Replacement | Recognition | Observed $q$ | Observed $d$ |
|---|---:|---:|---:|---:|---:|
| Clean | 55% | 0% | 0% | 55% | 0% |
| All controls recognized | 50% | 10% | 100% | 55% | 0% |
| Partial recognition | 50% | 10% | 75% | 55% | 2.5% |
| Weaker selective response | $7/13$ | 2.5% | 0% | 55% | 2.5% |

Without hidden preparations the first two worlds already coincide for any recognition rate. Under full recognition they still coincide with C and D. Any rule controlling false positives at 5% in the second world has power at most 5% in the first. A rule controlling both directional errors at 5% across the pair can decide on at most 10% of their common record distribution. The result covers any statistic of the path, including early stops. The [earlier common-law bound](../formal/Axiom/Ambiguity.lean) supplies the final union argument.

**A discrepancy can itself be ambiguous.** The last two rows also induce the same full distribution, although D differs from B in both. The additional equality was formalized after the simulation. In this model the data identify the effective change $(1-\rho)\delta$. Separating recognition from replacement needs an external restriction. These equalities are statements about specified models, with no claim that a physical detector follows them.

## Decision and alarm

Collect exactly 512 complete cycles. Count zero readouts using the same letters as the roles. Keep the first upper or lower crossing of the two products of $1\pm S/16$ at 20, with $S=Q-3(C+D)$. Freeze this as a **candidate**. Continue collecting the audit through cycle 512 even after a candidate or an alert. Use the entire record to decide whether to release it.

1. Raise a persistent alert if any product of $1\pm(C-A)/2$ or $1\pm(D-B)/2$ reaches 80 at any complete prefix.
2. An alert forces `inconclusive`. With no alert, absence of independent support for the hidden path also forces `inconclusive`.
3. Only when the shared response is explicitly assumed and no alert occurred may the checker release the candidate. Absence of a crossing gives `inconclusive`.

This protocol intentionally gives up live early stopping. In the [partial fixture](../examples/blind/partial.json), an upper candidate at 351 precedes the alert at 432. Across the partial-recognition boundary cell 8,798 of 16,384 runs had an alert strictly after a candidate. A candidate available at a prefix is unsuitable for immediate release under this protocol.

### Two separate 5% guarantees

Let $h$ be the observed history before a cycle. Write $c_h=E[C\mid h]$ and $d_h=E[D\mid h]$. For signal validity require a fixed $x$, $c_h\ge d_h$ and

$$
E[Q\mid h]=6\{x c_h+(1-x)d_h\}.
$$

A sufficient design uses uniform placement, representative preparation and a common response to hidden and unknown states conditional on history. The aggregate conditional equalities are the hypotheses of the proof. Visible controls may differ. The [signal proof](../formal/Axiom/BlindSignal.lean) obtains $E[S\mid h]=6(x-1/2)(c_h-d_h)$ and $|S|\le6$. The [sequential bound](../formal/Axiom/SequentialRisk.lean) therefore applies. Withholding any subset of answers cannot increase the unconditional probability of releasing a wrong decision. This bound is per run, including abstentions. It gives no 5% guarantee conditional on release, and a command-line switch cannot make the hypothesis true.

For false alarms require $E[C-A\mid h]=E[D-B\mid h]=0$. The four nonnegative alarm products start at one each. Their sum has conditional expected next value equal to its current value. At any alarm this sum is at least 80. Backward induction on the remaining cycles in the [alarm proof](../formal/Axiom/BlindAlarm.lean) bounds the probability of ever alerting from the root by $4/80=5\%$. The proof allows dependence between the four products. [BlindInteger](../formal/Axiom/BlindInteger.lean) connects the integer monitor to this event. A discrepancy can indicate mismatch in either direction or imperfect preparation. It does not identify its cause.

The two budgets concern different events under different hypotheses. They do not provide a joint 5% bound for the union. The first proof starts at conditional count moments and the second at zero mean differences. Neither derives its hypotheses from a CSV file. The finite-record identities use independent bits in a separate, explicit counterexample.

## Study and results

The local protocol and configuration were frozen before sampling. SHA-256 of their LF-normalized concatenation is `3095f84b699275ef6e6836095174538ed7f9c35eb7a476e89181c0d92743b654`. This is a local reproducibility record without external timestamping. Five source probabilities (45%, 48%, 50%, 52%, 55%) and nine mechanisms give 737,280 paired runs, 16,384 per cell. The two designs use the same six unknown outcomes and visible controls. The other two observation slots use coupled uniforms. Both designs are charged 5,120 observations in the comparison. The fixed comparator tests the original score $Q_8-4(A+B)$ once at 512. The original sequential comparator freezes its first answer. Its realized cost if actually stopped is reported separately. Each audit spends 3,072 unknown and 2,048 control observations, compared with 4,096 unknowns and 1,024 controls on the complete original design.

The [parameters](../experiments/blind/protocol.json) specify clean readout, noisy readout (zero rates 98% and 3%), common drift (replacement toward zero at 0%, 3%, 6%, 9% in successive 128-cycle epochs), selective changes of +2%, +10%, −10%, noisy +10%, and +10% with recognition at 75% or 100%. Negative replacement is toward state 1. Within a cycle all slots have the same response for a given role. The simulator integrates out placement by exchangeability. The two leakage profiles violate the signal premise. The first three mechanisms satisfy the no-discrepancy null.

All four prospective checks passed. The last check deliberately requires a failure of a falsely supported analysis. All audited rates below assume support is asserted in every cell to expose that failure. Without support every audited verdict is inconclusive.

| Boundary scenario | Alerts | Original first wrong | Original fixed wrong | Audited wrong | Audited inconclusive |
|---|---:|---:|---:|---:|---:|
| Clean | 0.00% | 1.98% | 0.65% | 1.42% | 97.16% |
| Noisy | 1.57% | 3.04% | 0.70% | 1.94% | 96.23% |
| Shared drift | 1.41% | 2.69% | 0.67% | 1.70% | 96.58% |
| +2% | 45.29% | 18.60% | 11.02% | 1.36% | 98.23% |
| +10% | 100.00% | 99.99% | 99.99% | 0.00% | 100.00% |
| Noisy +10% | 99.91% | 99.77% | 99.53% | 0.02% | 99.98% |
| +10%, recognition 75% | 73.83% | 100.00% | 99.99% | 25.73% | 74.27% |
| +10%, recognition 100% | 0.00% | 100.00% | 100.00% | 99.92% | 0.08% |

- **Selective change.** At +10% with no recognition and $x=50\%$, the original first rule was wrong 16,383 times. The audit flagged every path and withheld all 393 wrong hidden candidates along with every other answer. Alert and original error lower bounds exceeded 99.92% and 99.91%, respectively. The audited wrong upper bound was below 0.072%.
- **False alerts.** Across 15 matched cells the largest simultaneous upper bound was 2.140%. Across the 35 cells satisfying the signal premise the largest audited error upper bound was 2.448%.
- **Cost of protection.** At clean 55%, the audit gained one correct answer and lost eleven. The paired difference was −0.061 percentage points with bounds [−0.203, +0.077], above the −2 point margin. Live early stopping would have used 145.22 cycles on average, compared with all 512 here. At clean 52%, correct answers fell from 62.93% to 45.13%, a difference with bounds [−19.653, −15.914] points. Moving two observations into controls has a substantial opportunity cost near the boundary.
- **Recognition.** At full recognition and $x=50\%$ the observed alert count was zero. Its upper bound was below 0.072%. Wrong releases under false support exceeded 99.77% at the lower bound. With 75% recognition the observed 4,215 errors have simultaneous bounds [24.26%, 27.23%]. Risk remains high even with 12,097 alerts.

These are simultaneous 99% Monte Carlo bounds rounded outward. The [stored table](../results/blind/risks.csv) uses counts per 16,384 runs, aggregate cycle totals and probability limits scaled by $10^{10}$. The paired net interval subtracts opposing endpoints for gains and losses. The column `late` counts alerts strictly after a candidate. The column `first_cycles` sums baseline exposure with early stopping. An alert that coincides with a candidate also blocks release.

## Independent stress calculation

This secondary calculation was added after seeing the results. Its inputs are the specified idealized response probabilities. It uses exact fractions in [rational_stress](../experiments/blind/audit.py) and is separate from the Lean guarantees.

For identity readout, upward replacement at 10%, $x=1/2$ and 75% recognition, we have $A=C=1$, $B=0$, $D\sim\mathrm{Bernoulli}(1/40)$ and $Q\sim\mathrm{Bin}(6,11/20)$ independently. Only one of the four alarm products can grow. A D hit multiplies it by $3/2$, and a miss leaves it unchanged. Eleven hits suffice since $(3/2)^{10}<80\le(3/2)^{11}$. For $J=\sum D$, the probability of no alarm is $P(J\le10)=0.266065334596\ldots$.

Let $U$ and $V$ be the upper and lower signal products, $N=512$, $p=1/40$ and $m_j=E[16/(16+S)\mid D=j]$. An incorrect upper decision must be released on the event of no alarm, $U_N\ge20$ and no earlier lower crossing, when the assumption is asserted. The probability of no alarm and $U_N<20$ is at most

$$
20E[\mathbf 1_{J\le10}/U_N]
=20\sum_{k=0}^{10}{N\choose k}(p m_1)^k((1-p)m_0)^{N-k}
<0.0443045563461.
$$

The expected fourth power of a lower factor is $8066243/8192000<1$. Thus $V^4$ is a nonnegative supermartingale in this specified independent model. The same finite backward induction as in the alarm proof bounds the probability of any lower crossing by $20^{-4}$. Subtraction gives

$$
P(\text{wrong release under false support})
\ge P(J\le10)-20E[\mathbf 1_{J\le10}/U_N]-20^{-4}
>0.2217545282 .
$$

This is a lower bound for a particular failure mechanism. The probability of a wrong release with the default unsupported mode is zero because it issues no direction.

## Reproducibility and checks

The [generator](../experiments/blind/design.py) uses exact finite probabilities, a 53-bit uniform grid and an ascending CDF for the six unknowns. Rounding down at most twelve cutpoints per cycle perturbs any paired event by at most $512\cdot12/2^{53}<10^{-9}$ by coupling. The [analysis](../experiments/blind/run.py) allocates $1/126000$ to each tail of 630 proportions. It rounds Clopper–Pearson limits outward, checks the binomial inequalities with integer arithmetic and widens the endpoints by $10^{-9}$. These limits assume independent simulated replicates. The study has no device validation or uncertainty model for hardware.

The fast signal comparison uses [integer prefix bounds](sequential-stopping.md#computational-checks) with 43,572 exact fallbacks. After $m$ discordant paired readouts, of which $k$ favor a particular direction, the corresponding alarm capital equals $3^k/2^m$. Its cutoff is compared using a precomputed integer table. The portable checker computes every product directly with integers.

A second simulation reproduced the three primary files byte for byte. The [numerical audit](../experiments/blind/audit.py) independently recomputed 180 physical laws, 90 saved paths by big integers, and the interval bounds. A separate calculation conditions on the number of discordant controls. In the specified profiles the conditional probability of a positive sign given discordance is constant across active epochs. A finite walk over surviving positive-sign counts gives the alert probability for each pair. Independence of the two control pairs gives the probability of either alarm. These floating-point predictions fell within all 45 simultaneous alert intervals. Rounded values of 1 in the walk table can conceal a small nonzero probability of no alert.

The [full replay](../results/blind/crosscheck.json) regenerated the 45 score streams from raw random words and audited 3,019,898,880 directional prefix products using a different arithmetic path. Exact dyadic factors remain in the normal binary64 range. Under round-to-nearest the product relative error is bounded by $512\cdot2^{-53}/(1-512\cdot2^{-53})$. This yields less than $10^{-10}$ absolute error near 20 and 80. The integer guard had no ambiguous comparisons. The two implementations share the specified random bit generator. The [Lean comparisons](../results/formal/blind.json) agree with Python on 230 records, including all 112 constant packed values, the 90 probes, and boundary paths. Lean does not verify the CSV parser, the simulator, the random number generator or experimental provenance.

## Use the verifier

Run from the repository root. The first two commands use the **same record**. Supplying the external assumption changes which conclusion may be released. The third shows an alert vetoing a prior candidate.

~~~sh
python -I -S standalone/blind.py examples/blind/ambiguous.json --plan examples/blind/plan.csv --observed examples/blind/ambiguous.csv
python -I -S standalone/blind.py examples/blind/ambiguous.json --plan examples/blind/plan.csv --observed examples/blind/ambiguous.csv --assume-shared-path
python -I -S standalone/blind.py examples/blind/partial.json --plan examples/blind/plan.csv --observed examples/blind/partial.csv --assume-shared-path
~~~

Expect `shared_path_unconfirmed`, then `above` under the assumption, then `control_discrepancy` at 432. The ambiguous record comes from the first clean 55% probe. Exactly the same observation law occurs at 50% with complete recognition. The other examples are first probes at the boundary, expanded to masked slot records by [the fixture generator](../experiments/blind/examples.py).

To generate a new randomized plan and issue a record with [the installed CLI](../src/axiom/blind.py), use fresh paths.

~~~sh
python -m axiom.blind schedule --plan private.csv --view masked.csv
python -m axiom.blind audit --plan examples/blind/plan.csv --observed examples/blind/partial.csv --out audit.json
~~~

Retain the private plan, commit it independently before collection, and isolate the trusted preparation path. The view contains placeholders for readouts. Use a completed copy with `0` or `1` for every readout. Never send the private plan or unmasked audit data to the detector. The plan and masked readings use `cycle,slot,role,readout` in order, numbered from 1, with all 5,120 rows. The checker requires `blind.py`, `temporal.py` and `verify.py` together. Each input is limited to 256 KiB.

The `axiom/blind-1` evidence file records SHA-256 digests of the input bytes, 512 packed integers $16Q+8A+4B+2C+D$, signed first crossing time (positive for upper), and first alert time. Zero means absent. The candidate in the evidence is an internal calculation. The public verdict is the verifier's `decision` field. The file cannot enable the assumption. An external reviewer must supply it independently. No digest proves that the private plan was respected or that files were never rewritten.

### Repeat the study

Use Python 3.12, the pinned packages, Lean 4.37.1 and the project Mathlib revision. Run the heavy commands in sequence. Study commands compare with the saved outputs by default. To record new files use `--record` with fresh output directories.

~~~sh
python -m pip install -e ".[dev]"
python -m experiments.blind.run results/blind
python -m experiments.blind.audit results/blind --full
python -I -S experiments/blind/plot.py results/blind
python -m experiments.blind.examples examples/blind
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

## Next question

If an independent experiment can bound the fraction of hidden controls the instrument can recognize, what conclusions remain valid? Derive the compatible range of $x$ as the recognition bound varies. Require abstention when that range spans the threshold. Compare this approach with complete withholding and the present alert rule at equal cost. Include a sensitivity analysis when the external upper bound is too optimistic. A bound inferred solely from the same A, B, C, D and Q record would face the indistinguishable worlds above.

[AXIOM 0.27](bounded-recognition.md) derives the interval under a bounded recognition model and tests how errors change when the external bound is too optimistic.
