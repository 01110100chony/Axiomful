# AXIOM 0.27 · What can we infer when controls may be recognized?

[Interactive sensitivity demo](../results/recognition/sensitivity.html) · [Prospective design](../experiments/recognition/PROTOCOL.md) · [Parameters](../experiments/recognition/protocol.json) · [Results](../results/recognition/summary.json) · [Paired rates](../results/recognition/risks.csv) · [Widths](../results/recognition/widths.csv) · [Lean inventory](../results/formal/audit.json)

**A defensible external limit can recover decisions after a control alert. An optimistic limit can produce confident errors.** In the main synthetic comparison the true source probability of state 0 was 60%. The detector reported zero for 10% of state 1 inputs on the source path. The [0.26 alert rule](blinded-controls.md) withheld every verdict. With a valid 25% recognition limit, the new method gave 8,016 correct, zero wrong and 176 inconclusive answers in 8,192 runs. Both arms used 5,120 observations per run. The simulation models a stationary binary detector. No physical blinding or hardware was tested.

![Correct decisions for a true 60% source with no recognition, and wrong decisions for a true 50% source when 75% of the hidden preparations are recognized](../results/recognition/comparison.svg)

## What to supply

Keep the same private plan and masked log as in 0.26. Each of 512 ten-slot cycles contains six unknowns Q, two visible controls A and B, and two hidden preparations C and D. Each control pair prepares state 0 and state 1, respectively. Only the private plan distinguishes C and D from Q. Retain every cycle. In this fixed-horizon analysis a control discrepancy is shown as a diagnostic. A discrepancy may be compatible with selective behavior that the model explicitly accounts for.

The new input $R$ is an independently supported upper bound on **each** hidden role's recognition probability. It is neither the mean across roles nor the observed fraction of successful recognitions in this log. Supplying it also asserts the response model below. It must not be chosen by searching for an answer from the same log. Without that support use the default, which always withholds the decision. Passing `1` retains the mixture assumption even though it allows full recognition.

The evidence never stores permission to decide. The same evidence can be checked with different externally declared assumptions. An assumption known to be false is useful only for stress testing.

## Model, identification and proof

Let $x$ be the probability of true state 0. Let $a,b$ denote probabilities of a zero readout on the visible controls, and $u,v$ the respective rates on the source path. The source has zero rate $q$. With probability $r_C$ or $r_D$ a hidden preparation follows the corresponding visible response. Otherwise it follows the source response. The model is

$$
q=xu+(1-x)v,\qquad c=(1-r_C)u+r_C a,\qquad d=(1-r_D)v+r_D b,
\qquad 0\le r_C,r_D\le R\le1 .
$$

Here $c,d$ are hidden-control zero probabilities. All probabilities are in $[0,1]$. The two recognition rates can differ. No ordering of $u,v$ is needed. The model does require the unrecognized preparations to represent the source path and the recognized preparations to represent the visible path, at the level of these marginals. A leak that creates a third response can defeat the guarantee. Time-varying response or history-dependent matching does not in general give the required binomial counts.

### Exact inversion of one control pair

Let $H=[h_l,h_u]$ and $V=[v_l,v_u]$ be intervals for one hidden and one visible rate. For a possible source-path rate $z$, feasibility means there exist $r\in[0,R]$ and $y\in V$ with $z+r(y-z)\in H$. For $R<1$ the exact solution interval is

$$
\left[\max\left(0,h_l-\frac{R}{1-R}(v_u-h_l)_+\right),
\min\left(1,h_u+\frac{R}{1-R}(h_u-v_l)_+\right)\right],
\qquad t_+=\max(t,0).
$$

For $R=1$, the lower endpoint is zero when $h_l\le v_u$ and $h_l$ otherwise. The upper endpoint is one when $h_u\ge v_l$ and $h_u$ otherwise. A disjoint pair of bands can still constrain a latent rate. At equality of visible and hidden rates, full recognition can remove all information about that rate.

The [inversion proof](../formal/Axiom/Recognition.lean) constructs witnesses. Inside $H$ take $r=0$. Below it use $y=v_u$ and $r=(h_l-z)/(v_u-z)$. Above it use $y=v_l$ and $r=(z-h_u)/(z-v_l)$. The inequalities guarantee a positive denominator in either required case and ensure the chosen rate lies within the cap.

### Project onto the source probability

Apply that inversion to C with A, and D with B, to get $[u_l,u_u]$ and $[v_l,v_u]$. For the source count band $[q_l,q_u]$, intersect $[0,1]$ with two half-lines

$$
(u_l-v_l)x\le q_u-v_l,\qquad (v_u-u_u)x\le v_u-q_l .
$$

The [projection proof](../formal/Axiom/RecognitionProjection.lean) handles negative, positive and zero slopes. Necessity follows by monotonicity in the two response endpoints. For sufficiency interpolate between the two endpoint pairs at the same mixing fraction to reach a value in the source band. The two single-control witnesses can then be chosen independently. Thus every retained $x$ has a feasible explanation and every excluded $x$ is impossible **relative to these five bands and this model**. This does not establish statistical optimality of the confidence bands. Requiring $r_C=r_D$, for instance, would define a different problem.

Issue `above` when the lower endpoint strictly exceeds $1/2$ and `at_or_below` when the upper endpoint is at most $1/2$. Otherwise abstain. An empty intersection yields `incompatible` with no interval and no decisive answer. An absent external assumption yields `bound_required`. For nonempty sets increasing $R$ can only widen the interval. An already inconclusive nonempty set cannot become decisive by relaxing this bound.

### Why the 100% endpoint matters

With exact $q=11/20$, $a=c=1$, $b=0$ and $d=1/40$, the compatible set at $R=0$ is the singleton $7/13$. At $R=3/4$ it is $[1/2,7/13]$, matching the [two indistinguishable worlds](../formal/Axiom/BlindIdentity.lean). For $3/4\le R<1$ the lower endpoint can only decrease. At $R=1$ the set is **all of $[0,1]$**. An initial test incorrectly kept the upper endpoint at $7/13$ by treating $u$ as identified. In fact take $u=v=11/20$, $r_C=1$ and $r_D=21/22$. These reproduce every observed rate for every $x$. The corrected [regression test](../tests/test_recognition.py) includes this witness.

### Statistical guarantee

Use five stationary binomial count marginals with sizes 3,072 for Q and 512 for each control. The fixed analysis spends the following amount on **each** tail, in Q, A, B, C, D order

$$
(12,1,1,3,3)/800,\qquad 2(12+1+1+3+3)/800=1/20 .
$$

Clopper–Pearson proposals are rounded outward on a $10^{-10}$ grid and checked with integer binomial-tail inequalities. The [risk theorem](../formal/Axiom/RecognitionRisk.lean) uses a union bound on five missed bands. It needs the binomial marginal laws and checked endpoints. Cross-stream independence is unnecessary for this proof. Conditional on the physical premises being true, the probability per run that the interval misses $x$ or the verdict is wrong is at most 5%. Abstentions are included in that denominator.

One simultaneous coverage event protects all parameterizations compatible with the true count marginals, including all valid external bounds. This does not validate an underestimated bound. A separately estimated cap that fails with probability at most $\beta$ adds up to $\beta$ to the 5% bound by a union argument. For a combined 5% guarantee one must reserve part of that budget for the external study and recompute the bands. No external cap was estimated here.

## Experiment

The [design](../experiments/recognition/PROTOCOL.md) and [parameters](../experiments/recognition/protocol.json) were saved before generating this sample. Their combined SHA-256 after LF normalization is `9387473783d60aa087ffe3b05caac9a19bddeaeac5cc52d54f13dceebd71225d`. This local record has no independent timestamp. The seed was 2791402651. We generated fresh data at true probabilities of 40%, 45%, 50%, 52%, 55% and 60%. Each physical cell has 8,192 paired runs. All eight analyses share each of the **393,216 paths**.

| Profile | Visible $(a,b)$ | Source path $(u,v)$ | Recognition $(r_C,r_D)$ |
|---|---|---|---|
| Clean | 100%, 0% | 100%, 0% | 0%, 0% |
| Up | 100%, 0% | 100%, 10% | 0%, 0% |
| Quarter | 100%, 0% | 100%, 10% | 25%, 25% |
| Partial | 100%, 0% | 100%, 10% | 75%, 75% |
| Recognized | 100%, 0% | 100%, 10% | 100%, 100% |
| Noisy partial | 98%, 3% | 98%, 12% | 75%, 75% |
| Down partial | 100%, 0% | 90%, 0% | 75%, 75% |
| Asymmetric | 98%, 3% | 92%, 15% | 25%, 75% |

Comparators are complete withholding and the 0.26 first hidden crossing with the full control veto, assuming a shared path. That assumption is deliberately violated in some cells. The six bounded analyses use $R$ of 0%, 25%, 50%, 75%, 90% and 100%. A false cap is evaluated only as a stress test. The six analyses use a fixed final look. They change both the inference method and the use of alerts compared with 0.26. The gains cannot be attributed solely to one change. The 0.26 command remains available for its original model. Complete withholding gives zero errors, zero correct directions and 100% abstention.

### Prospective criteria

All three passed. Monte Carlo limits below cover the specified family at 99% under the simulation assumptions. Values are rounded outward.

1. **Recovery with a valid limit.** In Up at $x=60\%$, $R=25\%$, there were 8,016 additional correct answers and no losses against the alert rule. The paired gain was 97.85 percentage points with bounds [96.85, 98.52], exceeding the 50-point criterion. The 176 other runs were inconclusive. Neither arm had any observed wrong release. This profile has actual recognition of zero.
2. **Coverage and error.** Among 180 bounded comparisons with defensible caps the largest upper bound for noncoverage was 1.059% (47 misses in 8,192). The largest wrong-decision upper bound was 0.725% (27 wrong decisions). The remaining 108 bounded comparisons used understated caps. There were no empty sets on the generated data. Incompatibility is separately tested on constructed bands.
3. **Failure under false support.** In Recognized at $x=50\%$, a cap of zero yielded 8,159 errors (99.60%, lower bound 99.17%). With the valid 100% cap all 8,192 runs were inconclusive and the wrong-rate upper bound was below 0.161%. The lack of wrong releases at this cap reflects complete withholding in this cell.

### Partial recognition and cost

Every percentage uses all runs. At $x=50\%$ the correct directional answer is `at_or_below`. Under partial recognition the old rule produced 2,213 wrong answers (27.01%). These sensitivity comparisons use the same paths. The first three limits are too small.

| Assumed maximum | Wrong releases | Wrong rate | Mean interval width, percentage points |
|---|---:|---:|---:|
| 0% | 5,889 | 71.89% | 6.54 |
| 25% | 3,369 | 41.13% | 7.68 |
| 50% | 562 | 6.86% | 10.02 |
| 75% | 1 | 0.012% | 17.95 |
| 90% | 0 | 0% | 53.90 |
| 100% | 0 | 0% | 100.00 |

There were no correct directional releases in these six cells. With the valid 75% cap at $x=60\%$ on the same mechanism, 6,980 of 8,192 runs were correct (85.21%), up from 2,150 for the earlier rule. The other 1,212 bounded runs were inconclusive. In Down partial at $x=40\%$, the 75% cap recovered 7,033 correct lower decisions compared with 2,188 previously.

Performance can deteriorate. For the clean 52% source and a valid cap of zero, correct answers fell from 3,683 to 2,281, a paired difference with bounds [−19.10, −15.08] points. Under the asymmetric response at 60% with a valid cap of 75%, 97 answers were correct versus 861 for the earlier rule. At Up 60%, increasing the valid bound from 25% to 50% reduced correct decisions from 8,016 to 1,091. The bound is a physical input, never an optimization knob for obtaining a preferred verdict.

### A reproducible tipping point

The [recovery fixture](../examples/recognition/recovery.json) recorded 1,983, 512, 0, 512 and 48 zero readouts in Q, A, B, C and D, respectively. It raised the 0.26 alert at cycle 116. The bounded analysis uses the full log. At $R=0.25$, the interval is approximately [54.569%, 65.189%]. At $R=0.50$ it widens to approximately [49.062%, 65.704%]. The [interactive display](../results/recognition/sensitivity.html) rounds endpoints outward and uses exact fractions for decisions. Open it locally to vary the bound through 101 integer percentages on each of five saved records.

For this record $q_l=0.6264578963$, $u_u=1$ and the upper D band is $0.1333342387$ with the lower B band at zero. The upper latent rate for D is $\min(1,0.1333342387/(1-R))$. At $x=1/2$ the upper predicted zero probability reaches $q_l$ exactly when

$$
R_* = 1-\frac{0.1333342387}{2q_l-1}
=\frac{1195815539}{2529157926}\approx47.2812\%.
$$

The other inequality is already satisfied there. The lower endpoint must strictly exceed half to declare `above`, so equality is inconclusive. This post-study calculation is a sensitivity threshold for one sample. It supplies no evidence that recognition is below that value.

## Numerical audit and scope

- [Sampling](../experiments/recognition/design.py) uses independent stationary readouts given assignments and integrates over exchangeable positions. Each draw uses five 53-bit uniforms per cycle for the six-Q count and four control indicators. Rounding at most ten cutpoints per cycle changes any event probability by at most $512\cdot10/2^{53}<10^{-9}$ under common uniforms. PCG64DXSM uses separate streams for each physical cell.
- [Paired analysis](../experiments/recognition/run.py) computes decisions and noncoverage by integer half-line comparisons. The scaled products stay below $2\cdot100\cdot100\cdot10^{10}$ in magnitude. Clopper–Pearson bounds cover 2,496 proportions with $1/499200$ per tail and $10^{-9}$ extra per marginal bound for sampling discretization. Gain and loss limits give the paired net interval by subtraction. These uncertainty bounds are separate from the 5% physical-model guarantee.
- A fresh simulation reproduced the four primary files byte for byte. The [audit](../results/recognition/audit.json) checks the 48 physical laws, 4,099 binomial bands, 2,496 Monte Carlo intervals and 576 projections on 96 probes. The [full replay](../results/recognition/crosscheck.json) regenerates raw random words, verifies every path-array hash, recomputes the 0.26 rule, and clips the constraints independently by exact integer cross products. All 2,359,296 bounded results and 1,966,080 adjacent-cap inclusions were checked. The baseline replay uses dyadic cumulative products with an integer guard near 20 and 80, as in [the preceding audit](blinded-controls.md). The fast baseline needed 10,575 integer fallbacks. The independent replay needed none.
- [Mean widths](../experiments/recognition/widths.py) are descriptive, conditional on a nonempty interval. Widths are computed from exact endpoints and enclosed with outward rounding on the $10^{-10}$ grid. The columns `mean_low` and `mean_high` enclose numerical rounding error only. The [rates CSV](../results/recognition/risks.csv) uses counts out of 8,192, percentages for `x` and `cap`, and the same $10^{10}$ scale for probability limits. The `supported` field applies to bounded cells in this simulation only.
- The [Lean comparison](../results/formal/recognition.json) checks 3,660 exact projections and 4,099 distinct tail inputs. [CheckRecognition](../formal/CheckRecognition.lean) is an executable rational copy of the real formulas. Differential testing connects this copy to the portable Python implementation. Lean proves the real projection and the sampling theorem. It does not verify the CSV parser, simulator, the correspondence of implementations in general, or the experimental assumptions.

## Local use

From the project root with Python 3.12, compare the same evidence under two assumed bounds. Omitting `--recognition-max` withholds the answer.

~~~sh
python -I -S standalone/recognition.py examples/recognition/recovery.json --plan examples/recognition/plan.csv --observed examples/recognition/recovery.csv --recognition-max 0.25
python -I -S standalone/recognition.py examples/recognition/recovery.json --plan examples/recognition/plan.csv --observed examples/recognition/recovery.csv --recognition-max 0.50
~~~

The [checker](../standalone/recognition.py) needs `blind.py`, `temporal.py` and `verify.py` alongside it. Each JSON or CSV input has a 256 KiB limit. Both CSVs use `cycle,slot,role,readout` with the private schedule blank and the observed copy masking C and D as Q. The `axiom/recognition-1` evidence holds the original file digests, counts and bands in Q,A,B,C,D order. It has no cap or stored verdict. File matching does not authenticate preparation fidelity or external support.

To prepare a new schedule, preserve the original [private plan and masked view procedure](blinded-controls.md#use-the-verifier). The following commands issue evidence for an existing fixture and repeat the checks. Use fresh output names. Run heavy checks in sequence with the pinned Python dependencies and Lean project.

~~~sh
python -m pip install -e ".[dev]"
python -m axiom.recognition --plan examples/recognition/plan.csv --observed examples/recognition/recovery.csv --recognition-max 0.25 --out bounded.json
python -m experiments.recognition.run results/recognition
python -m experiments.recognition.audit results/recognition --full
python -m experiments.recognition.widths results/recognition
python -m experiments.recognition.examples examples/recognition
python -I -S experiments/recognition/plot.py results/recognition
python -I -S experiments/recognition/sensitivity.py results/recognition
python -m pytest -q -W error --tb=short
python -I -S scripts/check_formal.py
~~~

## Next question

How can a separate blinded challenge study justify the recognition limit and share a single 5% error budget with source inference? Specify a measurable recognition event and the assumptions connecting the challenge to the operational detector. Derive a simultaneous upper bound for both roles. Include the challenge cost in equal-budget comparisons and test a detector that recognizes the challenge itself. If transfer is unsupported, retain unconditional withholding.

[AXIOM 0.28](calibrated-challenge.md) uses a delayed random tag and forced positive controls to obtain a calibrated bound. It also tests failure when the detector recognizes the challenge.
