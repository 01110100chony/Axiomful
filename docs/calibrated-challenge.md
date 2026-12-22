# AXIOM 0.28 · Measuring recognition with a calibrated challenge

[Offline explorer](../results/challenge/explorer.html) · [Protocol](../experiments/challenge/PROTOCOL.md) · [Design](../experiments/challenge/protocol.json) · [All paired results](../results/challenge/risks.csv) · [Exact risks](../results/challenge/exact_under.csv) · [Independent replay](../results/challenge/crosscheck.json) · [Lean proof](../formal/Axiom/ChallengeRisk.lean)

**What can a separate test tell us about the detector in operation?** A randomized tag can measure routing to a control branch when a test bench can intervene after the routing decision. With transfer assumptions, the experiment supplies a statistically calibrated upper bound for the [bounded recognition model](bounded-recognition.md). Without that support the checker withholds the source interval and verdict.

In a synthetic case with a distorted channel, 60% source probability and zero recognition, the primary design returned 7,783 correct answers out of 8,192 at a cost of 5,120 observations each. When the instrument identified the challenge itself, a falsely asserted transfer assumption led to 7,886 wrong answers in 8,192 runs at the decision threshold. Both outcomes follow from the same inference rule.

## What the test measures

Define recognition operationally as **routing a hidden preparation through the visible-control response path**. A detector might infer the label internally without changing paths. This study cannot measure that knowledge. An arbitrary detector with only an ordinary readout and no accessible routing intervention cannot run this protocol. The study uses synthetic simulation and a separate software test bench. No hardware, genuine blinding or deployment transfer was validated.

The true probability $x$ of state 0 is compared with $1/2$. In the source experiment, visible controls A and B have zero readout rates $a,b$. On the ordinary path the rates for true states 0 and 1 are $u,v$. If hidden controls C and D use the visible path with probabilities $r_C,r_D$, the observable rates satisfy

$$
q=xu+(1-x)v,\quad c=(1-r_C)u+r_Ca,\quad d=(1-r_D)v+r_Db.
$$

The previous model required an externally supplied bound for both $r_i$. Ordinary records alone can leave these rates unidentified.

### A delayed random tag

1. Before sampling, choose a single allocation $n$ per challenge role. Record the setting, device configuration, lots, timing and intended transfer argument. Generate a separate random order for C, D and equally many positive controls P. Keep the key away from the classifier. The controller prepares C or D under the same masking conditions intended for operation. For P it forces the control path.
2. Commit the route before generating a fresh fair bit $T$. During this test, inject an independent fair decoy into the ordinary path and a copy of $T$ into the visible path. The copy may flip. This requires a trusted path-specific test interface that preserves the committed routing. Record the tag and the output bit $Y$ externally. Preserve all rows. No route labels are needed in the public log.
3. Count $Y=T$ separately for C, D and P. After the challenge, acquire the complete ordinary source run without tags. Do not shorten or extend either stage based on the observations.

With challenge routing probability $h_i$ and conditional match probability $s_i$ on the routed path, the match rate is

$$
t_i = (1-h_i)/2 + h_i s_i = 1/2 + h_i(s_i-1/2).
$$

The positive controls measure a match probability $s_P$. If $s_i=s_P>1/2$ and $h_i=r_i$, the population ratio $(t_i-1/2)/(s_P-1/2)$ identifies $r_i$. The operational claim requires only the inequalities $r_i\le h_i$ and $s_P\le s_i$ for each role separately. When these hold, the ratio is an upper bound for $r_i$. A pooled average fidelity across two roles would not establish the second inequality. The forced path must be representative or conservatively less faithful for both. With a direct trusted route counter, that count would allow a simpler study.

**Potential failures** include an advance cue about the test, a route that can change after seeing the tag, a forced positive path that bypasses hardware used by hidden controls, selective dropping of rows, a third response mode and drift between phases. A balanced key, successful positive controls and matching file hashes cannot exclude these failures. Evidence for transfer must come from the apparatus and deployment design. If it is missing, use the default mode.

## A single 5% error budget

Use one-sided Clopper–Pearson upper bounds $U_C,U_D$ on the probe match rates, each with tail probability 0.004, and a lower bound $L$ on $s_P$ at 0.002. The verifier uses lower bounds for the two mismatch probabilities and reflects them. All three are rounded outward on a $10^{-10}$ grid and checked with integer binomial tails.

On simultaneous coverage and $L>1/2$, the [transfer inequality](../formal/Axiom/Challenge.lean) gives

$$
r_i(L-1/2) \le h_i(s_i-1/2)=t_i-1/2 \le U_i-1/2 .
$$

Use the common upper bound

$$
R = \min\left(1,\frac{1}{1000}\left\lceil
  1000\,\frac{\max(U_C,U_D)-1/2}{L-1/2}
\right\rceil\right).
$$

If $L\le 1/2$ or either upper bound is below $1/2$, fall back to $R=1$. A weak positive signal cannot justify dividing by a quantity near or below zero. An upper bound below chance could indicate a failed premise or a rare sampling event. The fallback preserves the entire mixture model. It cannot validate that model. A result at $R=1$ may still constrain $x$ when visible and hidden bands are disjoint.

For each tail of Q, A, B, C and D, spend $(12,1,1,3,3)/1000$ respectively. Recompute all five bands. Reusing the 0.27 allocation would permit a total of 6%. The [projection](../formal/Axiom/RecognitionProjection.lean) gives the exact set of $x$ compatible with the source bands and common bound. This can be conservative relative to using different bounds on the two roles. Release `above` only for lower endpoint strictly greater than $1/2$, and `at_or_below` only for upper endpoint at most $1/2$. Empty sets yield `incompatible` and no directional answer.

For one precommitted design with the stated physical links and binomial count marginals, let $E$ mean either $R<\max_i r_i$, the source interval misses $x$, or a wrong direction is released. The [joint theorem](../formal/Axiom/ChallengeRisk.lean) proves

$$
\Pr(E) \le (0.004+0.004+0.002)+ 2(0.012+0.001+0.001+0.003+0.003)=0.05 .
$$

The bound for underestimating the maximum alone is 1%. These are unconditional per-run guarantees, including abstentions. A union bound needs no independence between the eight counts. Each specified binomial marginal is required. The source coverage event protects all compatible parameterizations at once, allowing the measured cap to be used. Choosing the allocation after seeing the data, optional stopping or conditioning on a release requires separate analysis.

### Why transfer cannot be checked from these two logs

Consider these two worlds.

| Quantity | Clean | Challenge-aware |
|---|---:|---:|
| True $x$ | 55% | 50% |
| Ordinary rates $(u,v)$ | (1, 0) | (1, 0.10) |
| Visible rates $(a,b)$ | (1, 0) | (1, 0) |
| Operational routing for C and D | 0% | 100% |
| Challenge routing for C and D | 0% | 0% |
| Tag copy fidelity including P | 100% | 100% |

In both worlds the source zero rates are $(0.55,1,0,1,0)$. The hidden probes return fair decoys and P copies the tag. With independent draws the entire joint distribution of plans, tags, readings and labels is identical. Only the clean world satisfies transfer. The [Lean identity](../formal/Axiom/Challenge.lean) extends the original source equality to any common independent challenge law. Any rule limiting the probability of a false `above` to 5% in the second world can issue `above` with probability at most 5% in the first. More samples from this unchanged challenge cannot resolve that ambiguity.

## Prospective experiment

The [protocol](../experiments/challenge/PROTOCOL.md) followed by [protocol.json](../experiments/challenge/protocol.json) was frozen locally with LF-normalized SHA-256 `47eebd04e792ab76b97b328637b70741426d5e181aa55aa1c885939142009334` before sampling. The record has no independent timestamp. Seed 386429751 generates fresh counts for 10 response profiles, five source probabilities (40%, 50%, 52%, 55%, 60%) and 8,192 replicates in each cell. All eight arms share each of the 409,600 paired paths. There were 400 comparisons.

| Probes per role | Total challenge | Source cycles | Unknown Q | Each source control |
|---:|---:|---:|---:|---:|
| 0 | 0 | 512 | 3,072 | 512 |
| 100 | 300 | 482 | 2,892 | 482 |
| 320, primary | 960 | 416 | 2,496 | 416 |
| 640 | 1,920 | 320 | 1,920 | 320 |

All charged designs have 5,120 interrogations. This comparison assigns unit cost to each observation. The cost of installing the tag apparatus, switching the device and proving transfer is unknown. The reference arms are withholding, 0.27 with a 100% bound, 0.27 with a 25% bound and an oracle given the true maximum for free. The other four arms use the three calibrated allocations and the raw frequency ratio at the primary split. The latter uses sample frequencies in place of confidence limits. It has no general upper-bound guarantee. All source and challenge streams are independent in the simulation.

### Results against the three frozen criteria

All three passed. Monte Carlo limits are two-sided Clopper–Pearson intervals with 99% simultaneous coverage across 3,900 event rates, using $1/780000$ per tail. Marginal limits include a $10^{-10}$ allowance for the sampling grid. Paired net bounds subtract opposite limits on gains and losses. All denominators include inconclusive runs.

1. **Coverage.** Among 120 supported calibrated comparisons, the largest joint failure count was 24/8,192 with upper limit 0.681%. The largest underestimate count was 1/8,192 with upper limit 0.201%. The largest wrong-decision count was 5/8,192 with upper limit 0.307%. No source set was empty. These maxima come from different cells.
2. **Recovery.** In Up at $x=60\%$ the 100% reference withheld all 8,192 decisions. The calibrated primary arm gave 7,783 correct, zero wrong and 409 inconclusive results. The paired gain was 95.01 percentage points with bounds [93.61, 96.07]. The prespecified minimum lower bound was 50 points.
3. **False transfer.** Under challenge awareness at $x=50\%$, falsely asserting transfer yielded 7,886 wrong releases and 306 inconclusive outcomes (96.26% wrong, bounds [95.18%, 97.18%]). The stress criterion required a lower bound above 75%. Withholding always gave zero wrong and zero correct releases. A second violation, 100% copy fidelity on forced positives and only 55% on routed probes, led to 7,856 wrong releases (95.90%).

### Cost of reducing uncertainty

Correct decisions out of 8,192 at $x=60\%$. The first three profiles below share an ordinary path with $(u,v)=(1,0.10)$ and visible path $(1,0)$. Their copy fidelities are 100%, 95% and 99% respectively.

| Operating recognition | 100 per role | 320 per role | 640 per role | Oracle | Median primary bound |
|---|---:|---:|---:|---:|---:|
| Up, 0% | 4,980 | 7,783 | 7,671 | 8,192 | 18.9% |
| Quarter, 25% | 370 | 4,521 | 5,461 | 8,190 | 48.9% |
| Partial, 75% | 0 | 37 | 160 | 7,026 | 91.3% |
| Different rates, 25% and 75% | 0 | 0 | 0 | 99 | 100% |

Inspect the [explorer](../results/challenge/explorer.html) for all profiles and the [full table](../results/challenge/risks.csv) for uncertainty. The allocation with the most correct decisions varies. At zero recognition the median upper bound fell from 18.9% to 13.1% when doubling the primary challenge, but the source study lost 96 cycles. The observed differences between the three allocations are descriptive. No direct paired split-to-split significance test was preregistered.

At 25% recognition, raw frequencies produced 8,074 correct directions in this cell while **underestimating the true bound in 2,090 runs**. The calibrated primary method underestimated it zero times in this sample but gave 3,671 inconclusive results. A fixed valid 25% bound performed better here, leading the calibrated primary method by 3,669 correct directions (paired advantage between 42.04 and 47.39 points). With actual recognition 75% and $x=50\%$, the fixed 25% rule made 3,303 errors. The calibrated primary analysis withheld all 8,192 decisions in that cell. Selecting a favorable bound after seeing the results cannot justify its use.

### Additional exact calculation after the simulation

The [finite-sum calculation](../experiments/challenge/exact.py) was added after inspecting rare-event counts. It changes none of the prospective criteria. In the simulated product model the three match counts are independent binomials. Condition on each possible positive count. For an actual maximum $k/1000$ with $k>0$, a rounded bound is too low exactly when the fallback is inactive and both upper limits obey

$$
1000(2U_i-1)\le (k-1)(2L-1).
$$

For each positive count this selects a contiguous range of probe counts for each role. Multiply the two binomial range probabilities and sum over the positive-count law. The corresponding raw-ratio computation clips negative estimates to zero. Integer binomial masses and exact rational arithmetic give [probability enclosures](../results/challenge/exact_under.csv) within $10^{-15}$. The calculation integrates the tag experiment only. It does not integrate the probability of a wrong source decision.

| Model | Raw ratio, 320 | Calibrated, 320 |
|---|---:|---:|
| Quarter | 24.4830% | 0.000124% |
| Partial | 24.3548% | 0.00000444% |
| Different rates | 49.1396% | 0.004278% |
| Challenge-aware | ≈100% | 99.3937% |

These are probabilities of an underestimated common bound. All 200 corresponding Monte Carlo intervals contained the integrated probabilities. Under supported transfer, the largest integrated calibrated probability across the tested splits and profiles was about 0.00548%, in the asymmetric profile at 640 per role. This is an observation about a small set of laws. The uniform guarantee remains 1%.

## What was checked

- [Sampling](../experiments/challenge/design.py) uses independent cumulative count increments and exact integer inverse-CDF cuts for each binomial. Each path uses 29 uniforms. The four increasing source prefixes end at 320, 416, 482 and 512 cycles. The challenge prefixes end at 100, 320 and 640 trials per role. There are at most 5,120 + 1,920 CDF cuts per coupled path. Flooring on a 53-bit grid changes any event probability by at most $7040/2^{53}<10^{-10}$ under common uniforms. A fixed pseudorandom generator is used for reproducibility.
- [Independent replay](../experiments/challenge/audit.py) reads 11,878,400 raw words, constructs the complementary CDF from the opposite end, checks every stream digest, clips the feasible half-lines with integer cross products and reconstructs all 2,867,200 interval classifications. It checks 700 endpoint probes with the rational verifier, 15,978 grid bands, all 400 paired rows and 3,900 Monte Carlo intervals. It shares the portable tag formula. Separate Lean searches and direct finite-sum tests check that step. The main vectorized calculations fit signed 64-bit integers. The largest truth comparisons are bounded by $2\cdot1000\cdot100\cdot10^{10}$.
- The [Lean dependency inventory](../results/formal/audit.json) covers the real transfer inequality, sufficient grid-rounding condition, simultaneous tag risk, joint risk and indistinguishable-world example. The [differential check](../scripts/check_challenge.py) compares 2,643 tag inputs with a search for the least admissible thousandth, 300 projections with a rational implementation and new grid inequalities with Lean. These are tests of the link to executable code. Parsers, randomization, transfer, sample provenance and complete Python correctness remain outside the proof.
- The [six separate fixtures](../examples/challenge) use an [event-level emulator](../experiments/challenge/examples.py) with fixed seeds and per-trial latent routing, fresh tags and explicit decoys. They are separate from the aggregate count simulation. The Up example is inconclusive even though Up often succeeds. The Aware example is a deliberate false positive when transfer is asserted. It is unsafe to infer support from either file.

### Data formats

The 256 KiB limit applies separately to each JSON or CSV input. The source plan and masked log use `cycle,slot,role,readout`. The private plan has blank readouts. The observed file labels C and D as Q. The private challenge key uses `trial,role` with exactly $n$ of each C,D,P. The separate challenge log has `trial,tag,readout` with both bits in {0,1}. Use consecutive trial IDs from 1. The `axiom/challenge-1` proof binds the four files by SHA-256 in plan, observed, key, tags order. Source zero counts and bands follow Q,A,B,C,D. Matches and tag limits follow C,D,P. The latter are two upper limits and one lower limit. No permission to assume transfer is stored in the proof.

In `risks.csv` each event count is out of 8,192. The `n` column counts trials per role. The truth and cap quartiles are in thousandths, using nearest ranks. Divide `cap_sum` by 8,192,000 for a mean probability. Divide interval limits by $10^{10}$. The unprefixed paired comparisons use the full-cost 100% reference. The `oracle_` and `fixed_` columns use the oracle and fixed 25% references. Blank fields mean inapplicable. The `supported` field labels a simulated method and model combination. In `exact_under.csv` divide the two limits by $10^{15}$. The last column counts Monte Carlo intervals containing the exact probability across five source probabilities.

## Local verification

From the repository root with Python 3.12, keep `challenge.py`, `recognition.py`, `blind.py`, `temporal.py` and `verify.py` together in `standalone`. The first invocation verifies the evidence and returns `transfer_required`. The second asserts transfer for this synthetic example. It returns `at_or_below` with upper endpoint about 49.64%.

~~~sh
python -I -S standalone/challenge.py examples/challenge/down/proof.json --plan examples/challenge/down/plan.csv --observed examples/challenge/down/observed.csv --key examples/challenge/down/key.csv --tags examples/challenge/down/tags.csv
python -I -S standalone/challenge.py examples/challenge/down/proof.json --plan examples/challenge/down/plan.csv --observed examples/challenge/down/observed.csv --key examples/challenge/down/key.csv --tags examples/challenge/down/tags.csv --assume-transfer
~~~

For a new study, choose `--per-role` from 100, 320 (default) or 640 in advance. Use a fresh directory and keep the two private files separate from the device. The schedule command generates no tags. The upstream controller must generate them after commitment. To check installation, the audit command below uses the saved example. Substitute the four files of a completed acquisition for a new run. An external record is needed to establish that the split was fixed before sampling.

~~~sh
python -m pip install -e ".[dev]"
python -m axiom.challenge schedule --per-role 320 --plan private.csv --view masked.csv --key challenge-key.csv
python -m axiom.challenge audit --per-role 320 --plan examples/challenge/down/plan.csv --observed examples/challenge/down/observed.csv --key examples/challenge/down/key.csv --tags examples/challenge/down/tags.csv --out challenge.json
~~~

To reproduce, run the following in sequence. The default compares fresh output to saved files. Recording a new study requires separate output paths and an explicit `--record`. The [formal guide](formal-verification.md) describes the pinned Lean environment.

~~~sh
python -m experiments.challenge.run results/challenge
python -m experiments.challenge.audit results/challenge --full
python -m experiments.challenge.exact results/challenge
python -m experiments.challenge.examples examples/challenge
python -I -S experiments/challenge/explorer.py results/challenge
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

## Next question

Can the tag experiment be embedded among ordinary events, with a randomly selected intervention revealed only after an irrevocable route commitment? Test whether the resulting in-run sample supports the operational bound without assuming equality between two separate phases. Charge lost source observations, derive a valid finite-sample guarantee for the resulting sampling design, and test advance cues, delayed routing and selectively missing tags. If the implementation cannot establish the timing assumptions, withhold.
