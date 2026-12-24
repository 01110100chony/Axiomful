# Measuring the gap between calibration and acquisition

**Audit the events the detector actually processed.** Freeze all readouts, then randomly choose ordinary events and request their commands from an independent record. The resulting table estimates how often each command produced readout zero during acquisition. Compare it with the corresponding calibration column.

[Protocol](../experiments/verification/PROTOCOL.md) · [Operational example](#run-the-audit) · [IBM rows](../results/verification/archive.csv) · [Exact power](../results/verification/power.json) · [Lean](../formal/Axiom/Verification.lean)

The previous [calibration guard](guard.md) detects changes in controls. A change confined to the source can leave all those observations unchanged. This study adds information about the source itself. It requires reference labels on ordinary events. It does not infer an unobserved premeasurement quantum state. On the IBM records, a label means the **requested logical command**, and response includes preparation, gates, hardware readout and majority decoding.

## An experiment that can identify the gap

1. Fix the target, tolerance, number of source events, calibration sample sizes, lookup budget per readout and treatment of missing labels. Specify the instrument, physical mapping, decoder, timing and calibration to be compared. Record a stable event ID mapping at acquisition. Keep an independent reference record, such as controller commands. Separate access to this record from the instrument and the analysis during collection.
2. Close the complete stream of ordinary readouts before selecting anything to verify. Commit the plan and stream under independent custody. Classify every event, including errors in acquisition. The binary protocol requires complete readouts. If readouts are lost, stop. A missing reference label is a different problem.
3. Draw once, uniformly without replacement within each of the two readout groups, independently across groups. Select the lesser of the per-group budget and group size. Archive the request immediately. Never redraw for convenience. Use the original ID mapping to obtain independent labels for the selected positions. Preserve unknown references as question marks. Check a sample of the joins against acquisition records.
4. Run the audit. Inspect both signed changes, support for each command, the interval for the largest absolute change and the separate prevalence interval. Quarantine transfer when unresolved or unsupported. Investigate material discrepancies. An equivalence result applies only to its specified target, configuration and tolerance.

Selecting by readout makes it possible to recover evidence from both observed groups. It can bias a naive proportion calculated directly among verified rows. This is a two-phase validation design related to [Begg and Greenes (1983)](https://asu.elsevierpure.com/en/publications/assessment-of-diagnostic-technologies-methodology-for-unbiased-est/) and [test-result-based sampling](https://pubmed.ncbi.nlm.nih.gov/35124189/). The weighting and verification problem are established. Our implementation combines exact fixed-record inversion, optional process inference, incomplete-reference bounds and a common confidence budget.

If the controller already has trusted labels for **every** source event and can release them, use the census. Partial verification is useful when obtaining, joining or releasing references is costly. For a genuinely unknown state with no external labels, these commands cannot be recovered by remeasuring the same outputs. A separate probe path needs an additional transfer argument. See [interleaved controls](interleaved.md).

## Two targets and one budget

Let $C$ be the requested command, $Y$ the readout, $q=P(Y=0)$, $r=P(C=0\mid Y=0)$ and $s=P(C=0\mid Y=1)$. Let $a,b$ denote calibration probabilities of zero readout given command 0 and 1. The same formulas apply to fractions in a finite table.

$$
x=qr+(1-q)s,\qquad
u=\frac{qr}{x},\quad v=\frac{q(1-r)}{1-x},\qquad
D=\max(|u-a|,|v-b|).
$$

Here $x$ is the zero-command fraction or probability. The signed differences $u-a,v-b$ measure acquisition minus calibration. The decision asks whether $x$ strictly exceeds the declared threshold. Its information comes from verified source events and the full readout frequencies. Historical controls affect the contrast, never the prevalence interval.

**Finite records.** Freeze the entire table, including unknown reference truth. For a readout stratum of size $N$ with $K$ true zero commands, a uniform sample of size $m$ has zero count $J$ with mass

$$
P_K(J=j)=\frac{\binom Kj\binom{N-K}{m-j}}{\binom Nm}.
$$

The numerator counts subsets with exactly $j$ positives. Retain each $K$ for which both inclusive tails exceed $1/280$. A uniform subset can be shared across populations with success sets nested by $K$, so the upper tail increases monotonically with $K$. Binary search finds the first retained lower endpoint. Reflecting successes and failures gives the upper endpoint. An excluded true value implies a tail event of probability at most its allowance by discrete tail inversion. See also [exact hypergeometric inference](https://www.samplingbook.manitz.org/articles/samplingbook-Sprop.html). The code uses integer comparisons, not a continuous interpolation.

If $k$ known zero commands and $w$ unknowns occur among the $m$ sampled labels, the complete count lies in $[k,k+w]$. The lower endpoint uses $k$ confirmed zeros. The reflected upper endpoint uses $m-k-w$ confirmed ones. This includes every possible completion, even if loss is related to the label. A wrong supplied label is outside this protection. Divide the integer intervals by stratum sizes. Use the full readout frequency for $q$ and observed calibration fractions for $a,b$. The four tails cost at most $4/280=1/70$ under random selection alone. Records can be arbitrarily dependent. This statement concerns their realized contrast, including calibration sample noise.

**Process probabilities.** Additionally assume fixed-size iid acquisition pairs and fixed-size binomial calibration marginals. Conditional on all readouts and the independently drawn mask, each verified complete count is binomial with its stratum's conditional rate. Integrating over masks and readouts preserves its marginal error bound even with variable group sizes. For empty strata use $[0,1]$. Use the [outward binary grid](binary.md) for both conditional rates, $q,a,b$ at $1/280$ per tail. Widen for unknown labels as above. Process bounds apply to this generating mechanism. They depend on the conditional reference law and do not establish stationarity or future transfer.

**Projection.** The prevalence is increasing in $r,s$ and affine in $q$. Minimize with both lower posterior bounds and either endpoint of $q$, and maximize symmetrically. If the resulting range permits a missing command, withhold the two-column contrast. Otherwise $u$ increases in $q,r$ and decreases in $s$. Evaluate the corresponding corners. For $v$ use the complementary posteriors. Subtract the opposing calibration endpoints to enclose signed differences. For a signed interval $[l,h]$ the magnitude lies between $\max(0,l,-h)$ and $\max(-l,h)$. Maximize the two lower limits and the two upper limits separately. The lower bound can be conservative because the columns share parameters. Within means $D_U\le d$, exceeded means $D_L>d$, otherwise unresolved.

Under both sets of assumptions all reported conclusions hold together except on a set of probability at most $(4+10)/280=0.05$ per planned experiment. No independence between the bands is needed. No simultaneous guarantee is made across budgets, comparator calibrations, datasets, repeated inspections or future deployments. The method controls errors per experiment. See [selective risk](selective.md) for the distinct conditional question. Feeding a random upper bound back into a separate 5% guard would spend another error budget. The new audit computes prevalence directly.

[Lean proofs](../formal/Axiom/Verification.lean) establish endpoint projection, response monotonicity and containment under positive support, signed and absolute bounds, a finite tail-inversion implication with incomplete labels, and 14-tail accounting. They assume the supplied hypergeometric tail law and rejection inequality, and the individual tail bounds for the final union bound. The randomization, binomial conditioning argument, implementation of the searches and reference integrity are outside this formalization.

## Run the audit

Use Python 3.12. From the project root, check the archived example with the standard library.

~~~sh
python -I -S standalone/verification.py audit results/verification/record.json results/verification/request.json results/verification/labels.json --assume-random-audit --check results/verification/report.json
~~~

The installed equivalent starts with **python -m axiom verification**. Omit the assertion and the saved report check for a structural check with both targets withheld. The first flag asserts the locked-record and random reference design. Add **--assume-iid** only with that flag to assert the process assumptions. The example is a deterministic research replay of a randomized design. Neither flag verifies the assumptions. File hashes cannot establish identities, acquisition order or sampling history.

For a new audit, start with a fresh output path.

~~~sh
python -m axiom verification draw record.json --out request.json
python -I -S scripts/verification_labels.py record.json request.json --out lookup.csv
~~~

Have the reference authority fill only the command column in lookup.csv using 0, 1 or ? for unknown. Preserve the request digest and the one-based record positions in their original order. Do not reconstruct labels from the detector. The helper rejects missing rows, blanks, duplicates, reordered IDs and a changed request digest.

~~~sh
python -I -S scripts/verification_labels.py record.json request.json --filled lookup.csv --out labels.json
python -m axiom verification audit record.json request.json labels.json --assume-random-audit --out report.json
~~~

- [record.json](../results/verification/record.json) contains a complete readout bit string, calibration as two pairs [zero count, total] in command order, a positive per_readout budget and threshold and tolerance as decimal strings. Length and each total are limited to 32,768. Each input file is limited to 256 KiB.
- [request.json](../results/verification/request.json) contains the canonical record digest and a position-aligned mask. One selects a position. The draw command uses Python SystemRandom. For the research example a seeded shuffle permits reproduction.
- [labels.json](../results/verification/labels.json) contains request_sha256 and a commands string of exactly the original length. Use 0, 1 or ? at selected positions and a hyphen everywhere else. Compute request_sha256 over the UTF-8 encoding of the parsed request serialized by Python json.dumps with sort_keys=True and separators=(",",":"). The authority must validate the record digest and ID mapping separately.
- [report.json](../results/verification/report.json) lists the sample triples [requested, known zeros, unknown] in readout order. Bounds are exact rational strings. A null contrast with status unsupported means a command can be absent. Prevalence may still be informative. Pass --check instead of --out to compare a saved report against external inputs and assertion flags.

## Archived hardware and optical records

The [prespecified protocol](../experiments/verification/PROTOCOL.md) at bbb764a used all 16 eligible paired settings from the [IBM study](ibm.md). Each of the 80 mixtures selects between measured commands offline. A matched comparison uses identical readout and reference selections for the local and transferred calibrations. Calibration is the complete first half of the corresponding command records. Label budgets are nested. Some groups saturate. Rows reuse data. Neither selector labels nor file order demonstrate that these events ran physically interleaved, that records are iid or that responses changed in time.

| Labels per readout, up to | Labels across 80 cases | Local within / unresolved | Transferred within / exceeded / unresolved | Finite directions issued |
|---:|---:|---:|---:|---:|
| 64 | 10,240 | 0 / 80 | 0 / 8 / 72 | 46 |
| 256 | 39,972 | 54 / 26 | 47 / 10 / 23 | 69 |
| 1,024 | 125,019 | 77 / 3 | 60 / 12 / 8 | 75 |

Complete labels show 0/80 local and 19/80 transferred realized gaps above 5 pp. At 256 per readout, 10 of 19 were detected, nine remained unresolved and none was certified within. Fourteen of the 61 genuinely within-tolerance transfers also remained unresolved. No finite truth was missed and no issued finite direction was wrong in this particular replay. The issued count is shared by both calibrations by construction. The realized target differs from the original selector probability. No superiority over the guard follows from these counts. The process sensitivity at 256 gave local 30 within and 50 unresolved, transferred 25 within, 10 exceeded and 45 unresolved. Those are hypothetical projections, without a verified process model.

For Kingston d9 r9 job 4 at nominal 45%, 2,386 out of 4,096 readouts were zero. Among 256 checked from each readout, 198 and 0 requested zero. With job 5 calibration, the audit placed the maximum discrepancy between 15.75 and 27.05 pp rounded outward, mainly in command one. The full reference shows 21.01 pp rounded to nearest. The realized prevalence lies in [40.79%, 49.54%] rounded outward and equals 1,850/4,096. The process sensitivity remains inconclusive.

### How often would a new draw detect the discrepancy?

After inspecting the primary results we [specified](../experiments/verification/POWER.md) a follow-up at 8970156. For each of the four previous errors, the [exact calculation](../experiments/verification/power.py) integrates all 8,197 positive-mass count pairs across 32 alternative plans. Each weight is the product of two hypergeometric masses. Percentages below are conditional on the full locked records, rounded to nearest. They concern detection of a gap over 5 pp.

| Setting and nominal mixture | Realized gap | 128 labels | 512 labels | 2,048 labels | First tested cost with at least 90% detection |
|---|---:|---:|---:|---:|---:|
| Kingston 4, 45% | 21.01 pp | 88.30% | >99.99% | >99.99% | 512 |
| Kingston 4, 50% | 20.77 pp | 80.19% | >99.99% | >99.99% | 512 |
| Kingston 5, 55% | 18.31 pp | 68.67% | >99.99% | >99.99% | 512 |
| Pittsburgh 6, 50% | 5.33 pp | 0.55% | 0.60% | 2.26% | 4,007 |

In Pittsburgh, 3,959 labels gave 70.34% detection and 4,007 gave 90.57%. A census identifies the finite contrast exactly. No minimum cost is claimed. With 512 labels on this record, issuance was only about 0.0579% and error among those decisions was about 9.28%. A particular replay with zero errors cannot justify a selective guarantee.

**Separate application.** On the [optical cohort](optical.md) we integrated every possible verification table from the existing holdout. The full empirical gap was 3/296. With budgets 64 and 256 the unweighted verified fraction crossed 25% incorrectly on every draw. Correct stratification left the prevalence question open on every draw. The 256 design established a gap within 5 pp. A budget of 1,024 audited all 713 records and decided at or below 25% correctly. See [exact outcomes](../results/verification/optical.json).

## Controlled experiments

The twin and hidden worlds have the same calibration (0.96, 0.04) and zero-readout probability 0.564. In the twin, $x=131/230$ and acquisition follows calibration. In the hidden world, $x=0.45$ and acquisition response is (0.96, 0.24). The independent labels change the observable law. For example, among zero readouts the probability of a zero command is about 96.95% in the twin and 76.60% in the hidden world.

There were two seeds, 2,048 draws per seed, 4,096 source observations, 2,048 controls per command and three budgets. The table pools both seeds at up to 256 verifications per readout. Each row has 4,096 runs. Issued and wrong concern the process direction. The comparator uses the ordinary fixed binary policy assuming perfect transfer.

| World | Within | Exceeded | Issued | Wrong | Comparator wrong |
|---|---:|---:|---:|---:|---:|
| Twin | 85 | 0 | 3,656 | 0 | 0 |
| Hidden | 0 | 4,092 | 326 | 0 | 4,096 |
| Hidden, adverse unknown labels | 0 | 0 | 0 | 0 | 4,096 |
| Hidden, same labels falsely reported as zero | 747 | 0 | 4,096 | 4,096 | 4,096 |
| Exactly at tolerance | 0 | 0 | 0 | 0 | 1,193 |
| Rare zero command | 0 | 47 | 4,096 | 0 | 0 |
| Reversed response | 0 | 4,096 | 1,346 | 0 | 3,986 |

Detecting a transfer problem can be much easier than deciding which side of the threshold the process is on. In the hidden model a budget of 1,024 per readout detected all 4,096 changes and issued 3,072 directions. Rare commands are difficult to assess even at this budget, with only 265/4,096 detections. Removing all reference labels for command one with readout zero caused abstention. Replacing them by incorrect command zeros instead produced systematic error.

The [model results](../results/verification/models.json) include simultaneous 99% Clopper–Pearson Monte Carlo intervals across 210 prespecified rates with tail 1/42,000, stored in ticks of $10^{-10}$. All 36 correctly specified cells passed the stress criterion. The largest upper bound for joint process failure was below 2.926%. This measures simulation uncertainty for the specified independent draws. It does not narrow the general bound, certify the archive or supply selective risk control. The 86,016 evaluations reuse draws across budgets and reference conditions.

## Reproduce

Install development dependencies from the repository root. No external data download or IBM account is required.

~~~sh
python -m experiments.verification.run
python -m experiments.verification.crosscheck
python -m experiments.verification.power
python -m experiments.verification.explorer audit.html
python -m pytest -q -W error tests/test_verification.py
python -I -S scripts/check_formal.py
~~~

The first and third commands replay the saved files byte for byte. Use --write only for deliberate regeneration. The [independent program](../experiments/verification/crosscheck.py) reconstructs archived readouts and selections, checks 3,840 endpoints with SciPy and corner enumeration, regenerates the model count streams with a descending binomial recurrence and checks all 210 Monte Carlo intervals. It shares the packed records, random generator and design. The [small exact audit](../results/verification/exact.json) checks both tails on 10,416 population and sample configurations, covering 46,376 possible counts. The final command needs the [pinned Lean environment](formal-verification.md).

Hardware-derived counts and labels use Samuel Stein's [IBM repetition-code dataset v0.1](https://doi.org/10.5281/zenodo.20768087). AXIOM checks layouts, majority-decodes, partitions the data and constructs selector mixtures and verification subsets. The optical source is E. Alpaydin and C. Kaynak's [Optical Recognition of Handwritten Digits](https://doi.org/10.24432/C50P49), pooled from the existing centroid study. Both derived datasets retain [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
