# IBM hardware records and calibration transfer

**Does an interval verified against the counts still describe the requested input when we change the calibration?** On 32 pure-input checks with matching physical measurement maps, the known endpoint lay inside 31 intervals with local calibration and 24 with a different calibration. In an exploratory test on the same records near the decision boundary, four transferred decisions were wrong. All four passed numerical verification.

[Protocol](../experiments/ibm/PROTOCOL.md) · [Physical maps](../results/ibm/wiring.csv) · [Checked subset](../results/ibm/confirmed.json) · [Full cohort](../results/ibm/summary.json) · [Per-case data](../results/ibm/cases.csv) · [Replay](#replay)

## What was measured

Samuel Stein's [Zenodo dataset v0.1](https://doi.org/10.5281/zenodo.20768087), associated with [Stein et al.](https://arxiv.org/abs/2601.16123), supplies repetition-code measurements from three IBM processors. All 352 snapshots were retained. The archives include classified bitstrings, transpiled circuits and metadata. The authors anonymized the IBM job identifiers. We checked the archive hashes against Zenodo and reconstructed the device and circuit totals. We cannot authenticate the jobs directly with IBM. We submitted no new circuits.

| Processor | Snapshots | Hardware shots | Snapshots with verified selected maps | Eligible for matched transfer after verification |
|---|---:|---:|---:|---:|
| IBM Fez | 41 | 164,864 | 41 | 0 |
| IBM Kingston | 155 | 1,902,592 | 153 | 14 |
| IBM Pittsburgh | 156 | 1,712,128 | 147 | 2 |
| Total | 352 | 3,779,584 | 341 | 16 |

Each snapshot contains two logical commands labelled 0 and 1. One shot reads several chains at once. We used **one** preselected register per shot, the numerically first chain by its register label. Counting every parallel result would turn 3,779,584 shots into 20,654,080 correlated chain samples. Our readout is the majority of the final odd number of data bits, ignoring syndromes. This simple decoder is fixed throughout. We did not evaluate the authors' neural decoder.

The target $x$ is the probability of **requesting logical zero**. The tested question is $x>0.5$, with equality on the lower side. Both logical bases use the preparation command as the label. The response includes preparation, gates, noise, measurement and majority decoding. The experiment cannot isolate physical readout error or establish the actual quantum state before measurement. Our calibration is estimated from the labelled shots. Device property estimates from IBM are not substituted for an independently observed calibration sample.

## Why the circuit map matters

The [primary protocol](../experiments/ibm/PROTOCOL.md) at commit `d960faa` used the nominal chain identifiers. The upstream README describes these as physical qubits. An [additional check](../experiments/ibm/WIRING.md) after the initial analysis read every assignment to a data or syndrome register in all 704 QASM files. It compares each destination bit in increasing order with the claimed alternating data and syndrome qubits for each round.

Of 4,102 chain declarations across circuits, 168 differed from the claimed layout. On the selected chain, **22 circuits in 11 snapshots** differed. In all 11, the two logical commands themselves measured different layouts. For example, in Kingston d11_r11 job 6 the label starts with qubit 6. Data bit zero actually measures qubit 23 under command 0 and qubit 36 under command 1. This is a discrepancy between labels and executed circuit descriptions. It need not be a malfunction.

We preserve the nominal results and separately report the **post hoc map check**. There is no substitution of another chain, no new matching and no relaxation of the original multiple-testing budgets. Of 18 nominally matched snapshots, two Pittsburgh snapshots fail this check. The remaining 16 span six groups. Matching the observed maps does not guarantee identical control pulses, neighbouring operations or noise.

## Direct checks on pure commands

Within each circuit, the first half of the records supplies a calibration column. The remaining half is the source. The two commands give known endpoints $x=0$ and $x=1$. No synthetic mixing occurs here. We compare with a second calibration using the preceding job in cyclic numeric order in each matched device, configuration, basis and chain group. File order and job suffixes have no demonstrated time interpretation. The paired experiment tests interchangeability, without identifying time drift as a cause.

Each binary analysis uses AXIOM's [fixed rule](binary.md) at nominal 5% error per analysis. A refusal means the response and source bands are incompatible. It counts as a miss for containment. A correct direction can still come from an interval that misses the known value.

| Inputs | Checks | Contained | Issued | Wrong | Refused | Corrected Fisher rejections |
|---|---:|---:|---:|---:|---:|---:|
| All, local | 704 | 684 | 696 | 0 | 8 | 12 |
| All nominal matches, transferred | 36 | 28 | 32 | 0 | 4 | 8 |
| Confirmed maps, local | 682 | 662 | 674 | 0 | 8 | 12 |
| Confirmed matches, transferred | 32 | 24 | 28 | 0 | 4 | 8 |

**Paired comparison.** With local calibration, containment on exactly the eligible pure cases was 35/36 before the map check and 31/32 after it. Transferring calibration lost seven and gained none under either selection. The 32 checked cases comprise 28 from Kingston and four from Pittsburgh. The latter had zero containment under transfer. The largest absolute difference between a calibration and its corresponding held-out zero probability estimate was 21.24 percentage points. For these easy endpoints both raw frequency and clipped inversion made correct decisions even in cases where AXIOM refused.

**Response stability.** The two-sided Fisher calculation conditions on the total number of decoded zeros. It sums all hypergeometric masses no larger than the observed mass using integer weights. Under exchangeability of the two blocks, each test is valid conditional on that total. Within the two prespecified families, the cutoffs are $0.05/704$ and $0.05/36$. No joint 5% claim covers both families. Dependence can invalidate the exchangeability premise. A rejection is evidence against the simple pooled model. It cannot identify the causal mechanism. On Fez d7_r5 job 1 under command 1, the zero counts changed from 80/1,024 to 34/1,024, with two-sided $p=0.00001131$ rounded. The binary inference refused that case.

## Mixtures built offline

We can test a known mixing mechanism by choosing between the two measured circuits at each reserved position. For each snapshot we took independent permutations by command and then split each vector in half. In the source halves, independent selectors chose command 0 with probability 25%, 50%, 55% or 75%. Each case uses disjoint calibration and source indices. The same selectors are shared across settings. A sensitivity arm keeps the original order. The measured outputs are real. The assignment to the mixture is constructed offline. The target is the selector probability, even when the realized proportion differs. This experiment cannot test hardware behavior under live interleaving.

| All 352 snapshots | Cases | Contained | Issued | Inconclusive | Wrong | Mean interval width |
|---|---:|---:|---:|---:|---:|---:|
| File order, binary | 1,408 | 1,396 | 975 | 433 | 0 | 7.01 pp |
| Permuted, binary | 1,408 | 1,401 | 984 | 424 | 0 | 7.00 pp |
| Permuted, archive bound per case | 1,408 | 1,408 | 863 | 545 | 0 | 13.28 pp |
| Permuted, simultaneous archive bound | 1,408 | 1,408 | 706 | 702 | 0 | 21.47 pp |

The two binary arms differed by seven gains and two losses of containment after permutation. With checked maps the permuted binary rule retained 952/1,364 cases with zero observed errors and 1,357 containments. [Full breakdown](../results/ibm/breakdown.csv) and [map-restricted breakdown](../results/ibm/confirmed.csv) include both bases, each device, every mixing probability and the forced baselines.

In the complete permuted arm, always deciding by raw frequency or clipped inversion gave 263 and 182 wrong answers respectively. **All their errors occurred at exact equality.** AXIOM issued only 2/352 answers there and 278/352 at 55%. Away from equality both forced baselines were correct on every permuted example. At 25% and 75% AXIOM also decided every case. In file order, inversion made two additional errors at 55%. The baselines always issued here, while AXIOM can abstain. These comparisons do not establish superiority at matched issuance.

### What can be guaranteed on a fixed archive

The binary calculation assumes binomial marginals. Randomly splitting a **fixed** vector generally produces a hypergeometric count. For this reason we also give a separate design-based argument. Hold every hardware bit fixed. Let $a,b$ be the full-vector fractions of decoded zeros under each command. For a sample of size $k$ without replacement from $N$ bits with $K$ successes, the joint probability of success on any $j$ distinct draws is at most $(K/N)^j$, by multiplying the successive fractions. For $\lambda\ge 0$, expanding the product of $1+(e^\lambda-1)I_i$ therefore gives

$$
E[e^{\lambda S}] \le (1-p+pe^\lambda)^k,\qquad p=K/N.
$$

Apply the same argument to failures for the opposite tail. Conditional on the selector vector, the source draws are two independent samples without replacement, one from each independently permuted command vector. Multiply their moment bounds and then average over the independent selectors. This gives the same bound with $k=n$ and $p=xa+(1-x)b$. The marginal calibration bounds hold separately. Dependence between calibration and source is allowed.

The Bernoulli log moment function has second derivative at most $1/4$ (the variance of a tilted Bernoulli). Centering and integrating twice bounds the log moment by $n\lambda^2/8$. Markov's inequality optimized at $4r$ gives a one-sided frequency tail at most $\exp(-2nr^2)$. With radius $r=\sqrt{c/(2n)}$ rounded up to the grid of $10^{10}$, the six tails cost at most $6e^{-c}$. For $c=5$ this is below 5% per case. For $c=13$, $1408\cdot6e^{-13}<0.05$ simultaneously. Project these bands by the usual two linear constraints. [Tests](../tests/test_ibm.py) check both budgets by rational Taylor sums and enumerate small moment examples.

This statement concerns hypothetical repetitions of the specified ideal randomization on the fixed archive. The published run uses deterministic pseudorandom streams to reproduce one draw. The bound does not cover future QPU runs, the ordered arm, the transferred arm, or risk conditional on issuance. It has not been formalized in Lean.

## Exploratory transfer near 50%

After seeing the pure checks and local mixtures, we [fixed a follow-up](../experiments/ibm/TRANSFER.md) at commit `8a3807d`. It reuses the ordered records, adding 45% to the previous probabilities. With confirmed maps, 16 snapshots contribute five settings each. Sources are held fixed. The last two rows allow absolute changes in each response probability by expanding the calibration bands before projection, clipped to the unit interval. No empirical radius is adopted for use.

| Calibration on the 80 checked mixtures | Contained | Issued | Wrong among issued | Inconclusive |
|---|---:|---:|---:|---:|
| Same snapshot | 80 | 56 | 0/56 | 24 |
| Different snapshot | 64 | 61 | 4/61 | 19 |
| Different, allowance 5 pp | 71 | 46 | 2/46 | 34 |
| Different, allowance 10 pp | 74 | 35 | 1/35 | 45 |

The [nominal analysis](../results/ibm/sensitivity.json) gave 0/63 and 4/68 on 90 cases. The [checked subset](../results/ibm/confirmed.json) retains all four errors, three on Kingston and one on Pittsburgh. They come from two pairs of jobs, all at distance 9 with nine rounds. There is no basis for treating 80 settings as independent experiments or estimating a universal selective error rate from 4/61.

![The four transferred errors and their local intervals](../results/ibm/transfer.svg)

**Reproducible counterexample.** Kingston d9_r9 job 4, selector probability 45%, realized zero commands 1,850/4,096. Both checks use the same 2,386 decoded zeros. The local zero counts for the two calibration commands were 4,096 and 843 out of 4,096. Job 5 gave 4,076 and 117. Local inference returns [0.439893, 0.507605] and abstains. The other calibration gives [0.549375, 0.596720] and an incorrect above decision. Both bounds are rounded outward. The minimum common calibration widening compatible with 45% is 17.16280939 percentage points for that record. This is a retrospective sensitivity diagnostic using known truth.

A certificate can establish arithmetic consistency while its transfer premise fails. Keep calibration tied to the source acquisition. For a prospective use, obtain separate controls to justify transfer or withhold the claim. This study does not validate the [selective policy](selective.md) on an independent hardware population. The existing inference commands and their assumptions remain unchanged.

## Replay

With Python 3.12 in the repository root, the two certificates in the figure require only the standard library. The example was selected after inspecting errors.

~~~sh
python -I -S standalone/verify.py results/ibm/same_proof.json --counts results/ibm/same_counts.json --threshold 0.5
python -I -S standalone/verify.py results/ibm/other_proof.json --counts results/ibm/other_counts.json --threshold 0.5
~~~

For the complete offline replay use the archived [packed shots](../results/ibm/shots.csv). Each circuit vector is hexadecimal, most significant bit first, preserving file order and leading zeros. The two columns zero and one identify the commanded input. In the [cases](../results/ibm/cases.csv), y is the decoded zero count in n positions, a and b are the decoded zero counts per m calibration trials and chosen_zero records the realized assignments. Empty bounds denote infeasibility. In [sensitivity](../results/ibm/sensitivity.csv), needed_ticks uses units of $10^{-10}$. Integer and rational comparisons precede decimal display.

~~~sh
python -m pip install ".[dev]"
python -m experiments.ibm.run
python -m experiments.ibm.transfer
python -m experiments.ibm.confirmed
python -m experiments.ibm.crosscheck
python -m experiments.ibm.figure
python -m pytest -q -W error tests/test_ibm.py
~~~

The independent cross-check uses no AXIOM imports. It reconstructs counts from packed bits, compares binary endpoints with SciPy beta quantiles and rational breakpoints, checks Fisher probabilities numerically and reconstructs the exploratory projections including grid minimality. It shares the specified Python pseudorandom generator. The production bound uses directed integer arithmetic.

To start from the original files instead, download the three tarballs named in the [manifest](../results/ibm/source.json) from [Zenodo](https://zenodo.org/records/20768087) into an empty directory such as run/ibm. Run these two commands before the offline replay.

~~~sh
python -m experiments.ibm.archive run/ibm
python -m experiments.ibm.wiring run/ibm
~~~

These stream the archives without extracting files. The first verifies the original MD5 identifiers, computes SHA-256 hashes, checks metadata and QASM register dimensions, and reproduces packed votes. A missing redundant distance field in Fez d3_r3 job 2 is obtained from info.json and checked against the path and register widths. The second checks SHA-256, extracts physical measurement maps and independently recomputes all 3,779,584 votes by median. Default operation compares results with committed bytes. Use --write only for deliberate regeneration. The large raw downloads are excluded from CI.

**Attribution.** Derived data in results/ibm use Samuel Stein (2026), [Calibration-Conditioned FiLM Decoders, experimental datasets v0.1](https://doi.org/10.5281/zenodo.20768087), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). AXIOM selects, majority-decodes, packs, partitions and recombines the measured shots and analyzes the resulting counts. No endorsement by IBM, the authors or their institutions is implied.
