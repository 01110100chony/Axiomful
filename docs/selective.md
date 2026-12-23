# Error among issued decisions

[What is certified](#two-ways-to-control-the-risk) · [CLI and input format](#use-the-software) · [Frozen protocol](../experiments/selective/PROTOCOL.md) · [Replication](../results/selective/summary.json) · [50 exact cells](../results/selective/grid.csv) · [Proofs](../formal/Axiom/Selective.lean)

**Can I expect at most 5% errors among the decisions I use?** For the original fixed binary rule the answer depends on the population. At the exact threshold in one asymmetric model, a direction is issued in about **0.001955%** of runs. A wrong direction is issued in about **0.001561%** of runs. Their ratio is **79.84%**. This is compatible with a 5% unconditional guarantee. Two samples of 4,096 runs each happened to show only one direction and zero errors in this cell.

Let $D$ mean either `above` or `at_or_below` is issued, and $W$ a wrong direction. Truth is strictly $x>t$. Equality belongs to `at_or_below`. The quantity of interest is

$$
R=\Pr(W\mid D)=\frac{\Pr(W)}{\Pr(D)},\quad \Pr(D)>0.
$$

With no issued decisions the ratio is **undefined**. Report the release probability alongside the risk. The risk of the next individual case given all of its measured features can be quite different from this conditional frequency.

## Why changing just the interval cannot solve it

Fix the detector, threshold and finite design. Write $A(x),B(x)$ for the probabilities of issuing `above` and `at_or_below`. A fixed rule can randomize at each observed count table. Each probability is a finite sum of binomial masses times fixed weights, hence continuous in $x$. At the threshold, an error budget $\epsilon$ among releases would require $A(t)\leq\epsilon(A(t)+B(t))$. For every $x>t$ the opposite direction is wrong, so the right limit requires $B(t)\leq\epsilon(A(t)+B(t))$. For $\epsilon<1/2$ addition forces $A(t)+B(t)=0$. If every possible observation has positive probability at the threshold, the rule must abstain on every observation. This includes ordinary independent binary experiments with interior response probabilities, even very well separated ones.

The argument also applies when one writes the constraint without division at zero issuance. It assumes an interior threshold, a common observation space, a fixed finite design and a pointwise guarantee across both sides. The [Lean proof](../formal/Axiom/SelectiveBoundary.lean) derives the needed regularity directly by finite sums and products. `Axiom.Selective.impossible` allows arbitrary positive nuisance weights independent of prevalence and randomized directions. A stricter confidence interval, repeated filtering on its width or requiring two finite experiments to agree cannot remove this obstruction under the same assumptions.

## Two ways to control the risk

Both routes retain the strict question. Choose the route **before collecting outcomes**. Existing `infer`, `analyze` and adaptive decisions retain their original guarantees. There is no automatic promotion to a selective claim.

| Evidence available before use | Procedure | What the risk bound means |
|---|---|---|
| Independent validation cases with trustworthy reference directions and the same law as future cases | `validation` | With probability at least $1-\delta$ over the validation set, each enabled direction and their union have error at most $\epsilon$ for a fresh case from this population, whenever issued with positive probability. |
| External lower bounds on response contrast and the distance of truth from the threshold, plus independent binomial sampling | `separated` | For **each** qualifying fixed model, error among releases is at most $\epsilon$. Correct release probability is at least the certified floor. |
| Neither | Withhold the selective claim | Report the ordinary interval and its unconditional interpretation if its own assumptions hold. |

A validation certificate can cover a population mixing easy and difficult experiments. It offers no uniform guarantee in each latent subgroup. A separated certificate can cover a controlled preparation with two distinct regimes where the side is unknown. If near-threshold cases can occur, its premise is unavailable. A large observed difference alone does not establish either premise.

### 1. Validate a fixed rule on labelled cases

One case is an **entire experiment** with its own source and calibration counts. Freeze the population, sizes, target, threshold, binary rule, confidence allowance $\alpha$, validation size, risk cap $\epsilon$ and false certification allowance $\delta$. Do not fit this policy or select these settings on the validation set. Keep a separate future case for use. Neither a single event label nor an observed source fraction is generally a reference for the true mixture hypothesis.

For each direction $d$, let $N_d$ be the number of validation experiments with that raw binary decision and $K_d$ the number with a known matching reference. Missing reference directions are charged as failures. Include all abstentions and infeasible inputs in the cohort. Malformed or truncated records invalidate the audit. Given $N_d=n$, the number $K_d$ is binomial with parameter $s_d=\Pr(\text{known match}\mid d)$ under independent identically distributed cases. Indeed, the three categories have probabilities $p_ds_d,p_d(1-s_d),1-p_d$. The joint mass for counts $k,n-k,N-n$ factors into a binomial for $n$ and a binomial for $k$ given $n$. An unresolved reference may depend on the case, provided every claimed match is trustworthy and the cohort assumptions hold.

Enable direction $d$ only when $n>0$ and

$$
\Pr\{\mathrm{Bin}(n,1-\epsilon)\ge K_d\}
=\Pr\{\mathrm{Bin}(n,\epsilon)\le n-K_d\}\le\delta/2.
$$

This is a one-sided exact binomial test. If true error exceeds $\epsilon$, then $s_d<1-\epsilon$. Monotonicity and inclusive tail inversion control false certification for every $n$. Average over the random count $N_d$ and add the two direction budgets. Dependence between the two tests is allowed. On the simultaneous good event a mixture of enabled directions is safe because its risk is a release-mass-weighted average. This follows the risk and coverage distinction in [Geifman and El-Yaniv, 2017, `3](https://papers.neurips.cc/paper/2017/file/4a8423d5e91fda00bb7e46540e2b0cf1-Paper.pdf). Here the two directions are predeclared and tested separately.

The reported `upper_ticks` is the reflected, outward-rounded upper confidence limit for the failure probability on a grid of $10^{10}$. At zero support the field is null and the direction disabled. A holdout yielding no passing direction is a legitimate negative result. Do not keep collecting until the test passes, try several plans on the same cohort, or reuse the certificate after distribution shift. The confidence statement concerns the population for a fixed validated policy. Averaging future releases over repeated attempts to obtain a certificate changes the conditioning.

### 2. Certify a separated design

Let $a,b$ be probabilities of reading category zero for the **target** and other state. Require independent Bernoulli trials in independent streams with transferable probabilities $q=xa+(1-x)b,a,b$ and planned totals $n,m,l$. Require externally established $|a-b|\ge\kappa$ and $|x-t|\ge\gamma$ without knowledge of the two signs. The method estimates orientation from the calibrations. Define

$$
C=\hat a-\hat b,\quad S=\hat q-t\hat a-(1-t)\hat b,\quad
g=\gamma\kappa,\quad V=\frac{1}{n}+\frac{t^2}{m}+\frac{(1-t)^2}{l}.
$$

For $C=0$ or $|S|\le h$, abstain. Otherwise issue `above` exactly when $CS>0$. Since $\mathbb E S=(x-t)(a-b)$, the absolute population contrast is at least $g$. The rule uses raw frequencies and a prespecified safety margin. It has no confidence interval output and never consults an ordinary binary verdict.

For $E(z)=\exp(-z)$ let

$$
O=E\!\left(\frac{2\kappa^2}{1/m+1/l}\right),\quad
H=E\!\left(\frac{2(g+h)^2}{V}\right),\quad
M=E\!\left(\frac{2(g-h)^2}{V}\right).
$$

By [Hoeffding's inequality, Theorem 2](https://userpages.cs.umbc.edu/lomonaco/f08/643/hwk643/Hoeffding.pdf#page=3), $O$ bounds orientation failure including ties. With correct orientation, an issued error needs a deviation against the true sign of at least $g+h$. Failure to obtain a correct release requires either orientation failure or a deviation of at least $g-h$. These are inclusions of **unconditional** events. We do not condition a tail bound on the estimated orientation. $S$ and $C$ share data. A union bound gives

$$
\Pr(W)\le U=O+H,\qquad \Pr(\text{correct release})\ge L=1-O-M,
\qquad R\le \frac{U}{L+U}\quad (L>0).
$$

The last inequality uses monotonicity of $w/(w+c)$ in its two arguments. Replace each exponential with the conservative rational bound $(1+z/256)^{-256}$, since $1+u\le e^u$, then round up to a grid tick. Search $h=kg/100$ in ascending order for integers $0\le k\le99$. Take the first cutoff meeting $L\ge$ `min_correct` and $(1-\epsilon)U\le\epsilon L$. If none passes, disable the design. This is a sufficient bound. An uncertified plan may work well in some models.

## Use the software

Install the package from this checkout, or replace `python -m axiom selective` below with `python -I -S standalone/selective.py` from the repository root. The portable path uses only `selective.py` and `verify.py` in the same folder.

~~~sh
python -m pip install .
python -m axiom size-selective examples/selective/validation/plan.json --errors 0
python -m axiom selective certify examples/selective/validation/plan.json --validation examples/selective/validation/validation.csv --out cohort.json
python -m axiom selective check examples/selective/validation/plan.json --validation examples/selective/validation/validation.csv --certificate cohort.json
python -m axiom selective apply examples/selective/validation/plan.json --validation examples/selective/validation/validation.csv --certificate cohort.json --counts examples/selective/validation/counts.json
~~~

The last command returns `assumptions_required` and `inconclusive`. In this simulated example, repeat the command with `--assume-population` to assert the independent reference, validation and transfer requirements. For the second design, inspect the conditional calculation first.

~~~sh
python -m axiom size-selective examples/selective/separated/plan.json
python -m axiom selective check examples/selective/separated/plan.json --certificate examples/selective/separated/certificate.json
python -m axiom selective apply examples/selective/separated/plan.json --certificate examples/selective/separated/certificate.json --counts examples/selective/separated/counts.json --assume-separation
~~~

Both examples give `above` when premises are asserted. The example counts illustrate the interface. They cannot establish a laboratory guarantee. `assumptions_verified` always remains false. The `certify` command requires an unused output path. Both `check` and `apply` reconstruct the certificate from the supplied plan and records. Store trusted copies of the original plan, protocol and validation log separately. Digests bind contents without authenticating acquisition time, reference labels, identity, independence or provenance. An invocation cannot detect reuse of a validation case as a future experiment.

### Input contract

Start from the [cohort plan](../examples/selective/validation/plan.json) or the [separation plan](../examples/selective/separated/plan.json). All keys are mandatory for their mode.

* `population` is a 1–80 character ASCII identifier starting with a letter or digit and continuing with letters, digits, periods, underscores or hyphens. Keep the actual sampling protocol with that identifier.
* `target` is column 0 or 1. `totals` always lists source total, state 0 calibration total and state 1 calibration total in that order, each from 1 through 32,768. Counts must use the standard [binary table layout](../examples/selective/separated/counts.json).
* All probabilities are decimal **strings** strictly between zero and one on the $10^{-10}$ grid. `threshold` is strict. `risk` must be below 0.5. `alpha` is the raw rule allowance, at least $10^{-9}$. `delta` is the family false certification budget. `margin` must allow both sides of the threshold. `contrast` and `min_correct` specify the separated-design premises and minimum correct-release probability.
* For validation, `cases` is the fixed number of complete cases from 1 through 32,768. The plain ASCII CSV starts with `case,y,a,b,truth`. Use consecutive IDs from 1, then the **counts of readout zero** in the three streams in the same order as `totals`. The last column is `above`, `at_or_below` or `unresolved` for the chosen target. No quoting, padding or leading zeros. Every row is required, including events of nonrelease. The file digest includes line endings.

### Before committing samples

`size-selective` takes a plan without observations. It never extends an ongoing study. For validation it reports the minimum direction-specific support at the stated error count. For a 5% cap and 95% family confidence, zero failures require 72 releases, one requires 110 and two require 142. Even 144 total cases may yield fewer than 72 per side. There is no positive lower bound on issuance from the validation test alone.

For a separated plan the installed tool compares adding one main draw per step, one draw to each calibration column, or two main draws plus one per column. At each fixed cutoff, increasing a sample size cannot worsen the bounds. Binary search therefore finds the first passing step along each path. The tool reports the smallest total added count **among these paths** with equal event costs. A null path means the size limit is reached without certification. These are planning calculations. Changing a plan in response to observed outcomes requires a separate statistical argument.

For example, keep the supplied separated plan's assumptions and change only the initial `totals`. With [512,16,16], adding main observations alone cannot meet the specified bound. Replanning to [512,24,24] costs 16 calibration observations. With [32,256,256] the least expensive listed route instead adds 16 main draws, reaching [48,256,256]. These are minimum counts for this certificate and these paths. They do not establish a globally optimal allocation.

## Evidence and limitations

The [protocol](../experiments/selective/PROTOCOL.md) was frozen at `0f73188`. It specified the interventions, the original 50 cells, two new seeds, the four case populations and test criteria. We knew the old grid results and optical frequencies when designing this study. The scientific checks use independent-binomial models, including deliberately misspecified conditions. All numerical statements about error rates below refer to these models or the indicated simulated cases.

### Exact pointwise experiment

We integrated the product law over calibration counts and the two strict source count tails in [law.py](../experiments/selective/law.py). The source cutoffs are integers calculated by cross multiplication, including exact ties and both signs. Each outcome is weighted by its full rational mass. Small designs are checked by [direct enumeration](../tests/test_selective_study.py). The [grid CSV](../results/selective/grid.csv) saves lower and upper ticks at $10^{-10}$ resolution and a fingerprint of each unrounded correct and wrong probability pair. The original binary conditional rates are enclosed by dividing archived outward bounds, with opposite rounding for the two masses. The contrast entries for out-of-domain cases are **counterfactuals assuming false premises**.

At $t=0.5$, $\kappa=0.70$, $\gamma=0.20$ and a 10% minimum correct probability, the certified designs with 512 main draws were as follows. The first two percentage bounds round conservatively.

| Per state | Cutoff $h$ | Correct probability at least | Selective error at most | Eligible cells |
|---:|---:|---:|---:|---:|
| 32 | 0.0294 | 75.0426% | 4.940% | 4 of 25 |
| 256 | 0 | 99.9946% | 0.005310% | 4 of 25 |

All eight eligible cells had either strong or reversed response, with truth 25% or 75%. Each met both bounds. With 32 calibrations per state, strong response and truth 75%, the model predicts **99.9950% correct** and at most 0.000010% error among decisions, versus 62.7836% correct for the ordinary binary rule. The separated method has additional information through its restricted parameter space. The increase is not available for unrestricted inputs.

For the weak response at 75% with 32 calibrations per state the same rule would issue on 65.28% of runs with **29.14%** error among releases if the detector contrast were asserted incorrectly. For identical columns at equality it would give **50%** error among releases. The program cannot test the unknown true effect from these same counts. Near the boundary, use validated populations when available or withhold.

### Supplementary boundary check

After the planned study we added [a second implementation](../experiments/selective/crosscheck.py) using only the Python standard library. It aggregates the calibration counts by their sum and relative order before accumulating source tails. In the two equal-column designs the central count is an integer multiple of the calibration sum. The minimum absolute departure for a release is 16 source counts with 32 calibrations and one count with 256. The rational correct and wrong masses matched all 50 saved fingerprints.

We then fixed $|a-b|=0.70$ and $|x-0.50|=0.20$. We varied the smaller response from zero to 30% in one-point increments, used both orientations and both truths, and repeated this for both budgets. On these [248 boundary cases](../results/selective/boundary.json), the highest conditional error rounded up was 0.03195% with 32 observations per state and 0.00000775% with 256. Correct release probability exceeded 98.66% in every case. These are exploratory extrema on a finite grid. Only the more conservative analytic bound applies throughout the domain.

### Independent cohorts and transfer

Each seed used 2,048 fresh validation and 2,048 further evaluation cases per population. Each case had 512 main draws and 32 calibration observations per state. [run.py](../experiments/selective/run.py) sampled exact integer binomial CDFs and compared all 32,768 unfiltered answers against installed inference, including empty projections. Reported test ratios are descriptive. In each row the two entries correspond to seeds 274133 and 630941.

| Population | Validation support above / at or below | Directions enabled | Retained test releases | Wrong retained |
|---|---|---|---|---|
| Uniform mix of 25 thin cells | 117 / 92 and 119 / 115 | Both, both | 223 and 215 | 0 and 0 |
| Asymmetric at equality | 0 / 0 and 0 / 0 | Neither, neither | 0 and 0 | Undefined rate |
| Optical simulation | 1048 / 1000 and 1030 / 1018 | Both, both | 2048 and 2048 | 0 and 0 |
| Shifted optical simulation | 1047 / 1001 and 995 / 1053 | Neither, neither | 0 and 0 | Undefined rate |

For the mixture, the largest certified direction-specific upper limit in the first cohort was 3.931% rounded up. The population includes a subgroup with 79.84% selective risk. This illustrates how conditioning on a further subgroup changes the question. A separate guarantee there would require its own validation support and error allocation.

The last two populations use the pooled [optical frequencies](optical.md), with sampling **with replacement** from empirical responses. We generated known mixture probabilities of 25% and 75% with equal probability. The shifted arm swapped source responses in 10% of experiments, leaving calibration alone. Reusing the clean gate without revalidation would have retained **204/2048 and 211/2048** wrong directions, about 9.96% and 10.30%. Fresh validation blocked both directions on both seeds. This is a controlled stress test. It supplies no evidence for detecting arbitrary drift, or for the validity of the reference labels on a live detector. The example records are the first optical validation cohort and the first above case of its evaluation sample, selected for demonstration.

The [discrete cutoffs](../results/selective/cutoffs.csv) record each transition through 2,048 raw releases. Direct integer sums verified the maximal passing error count and its first failing neighbor for every size, including zero. For the complete evidence see the [summary](../results/selective/summary.json). To replay after installing `.[dev]`, run

~~~sh
python -m experiments.selective.run
python -I -S experiments/selective/crosscheck.py
python -m pytest -q -W error tests/test_selective.py tests/test_selective_study.py
~~~

The experiment compares all saved artifacts byte for byte. `--write` is reserved for deliberate regeneration.

## Proof boundary

[SelectiveBoundary.lean](../formal/Axiom/SelectiveBoundary.lean) proves the finite-model impossibility. [Selective.lean](../formal/Axiom/Selective.lean) includes the trinomial factorization, conditional count law given the joint masses, tail inversion after conditioning on the random direction count, simultaneous two-direction guarantee, aggregation, sign-event reductions and conditional ratio bound. `validation` takes the conditional binomial law as a premise. Clipping the auxiliary match count outside the conditioning stratum makes the support statement valid even on zero-weight atoms. The binomial endpoint test uses the existing verified integer contract.

The independence and sampling assumptions, the application of Hoeffding's inequality and the real-exponential majorant are mathematical arguments outside the Lean kernel. The parser, JSON and CSV bindings, implementation, numerical experiments and correspondence between physical claims and model parameters also remain outside the kernel. The full [formal audit](formal-verification.md) is separate from the portable Python checks.
