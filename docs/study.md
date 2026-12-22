# Does targeting calibration pay for the pilot?

**Only in the two synthetic readout settings tested.** Prediction reduced mean width by 0.511 and 0.692 percentage points relative to fixed uniform calibration. It increased width in every detector setting. There is no basis here for adopting it as a universal default.

## Design

The [protocol](../experiments/PROTOCOL.md) and [configuration](../experiments/protocol.json) were written and hashed locally before new outcomes were examined. The [run record](../results/study/environment.json) contains their SHA-256 digests. This was local prespecification without an external timestamp. Seed 90135713 generated six independent PCG64 streams using NumPy SeedSequence.spawn in configuration order. Each stream produced 300 replicates. Truth entered the simulator and evaluation only. All policies in a replicate received the same 16,384 main counts, the same 256 pilot draws per column and prefixes of the same independent fresh sequences. Budgets are 8,192 paid calibrations in every arm.

The readout response is the Kronecker product of [[.98,.07],[.02,.93]] and [[.97,.11],[.03,.89]]. Detector column j is proportional to exp(−(i−j)²/(2σ²)) on four bins. Readout middle-state masses are .03 and .02, detector middle masses .30 and .15. State 3 has the truth in the table and state 0 takes the remainder. The three original truths are retained and each scenario has an alternate truth on the other side of a fixed threshold. No claim of physical validation follows from these matrices.

| Policy | Design |
|---|---|
| U · uniforme | Fixed. Keep all 256 + 1792 per state. |
| D · uniforme_com_descarte | Pay for the pilot, discard it, keep 1792 fresh per state. |
| N · Neyman_local | Estimate masses by nonnegative least squares. Weight by estimated mass times local standard deviation of the target pseudoinverse row under each smoothed response column. |
| S · dual | Sum each endpoint's estimated mass times the response-box widths weighted by associated lower and upper multipliers. Raise each column score to 2/3 before allocation. |
| P · previsao | Project fresh counts from the smoothed pilot for D, N and S. Choose the first smallest projected numerical LP width. |

N, S and P use only 7,168 fresh observations for response inference. The discarded 1,024 cost 12.5% of the budget. N and S reserve 20% of fresh draws for uniform exploration. Smoothing adds 0.5 per cell. Largest remainders convert weights and projected counts to integers. Prediction cannot reclaim the pilot even when choosing D. Planning has no truth input. These scores are heuristics. The prediction rule optimizes projected width, which need not optimize actual width or decision probability.

## Mean widths and decisions

Widths are percentage points. The last column lists inconclusives out of 300 in the same order. All 30 cells had 300 verified intervals, 300 covered truths, zero false decisions and zero failures. The other 5,244 of 9,000 policy outcomes were decisive. Replicates within a policy and configuration are the sampling units. Outcomes across policies are paired.

| Response | θ | t | U | D | N | S | P | Inconclusive U / D / N / S / P |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Readout | .39 | .43 | 5.770 | 5.991 | 5.261 | 5.249 | 5.259 | 16 / 23 / 0 / 1 / 0 |
| Readout | .47 | .43 | 6.341 | 6.595 | 5.656 | 5.667 | 5.648 | 33 / 50 / 18 / 10 / 12 |
| Detector .55 | .05 | .08 | 4.456 | 4.648 | 4.616 | 5.376 | 4.639 | 0 / 0 / 2 / 13 / 1 |
| Detector .55 | .11 | .08 | 5.322 | 5.541 | 5.558 | 5.513 | 5.527 | 96 / 129 / 140 / 124 / 128 |
| Detector 1.05 | .05 | .15 | 16.333 | 16.588 | 17.476 | 16.770 | 16.624 | 285 / 294 / 293 / 296 / 292 |
| Detector 1.05 | .25 | .15 | 36.902 | 37.519 | 37.864 | 38.099 | 37.794 | 300 / 300 / 300 / 300 / 300 |

## Paired decomposition

For each replicate, **net gain U−P = selection gain D−P minus discard penalty D−U**. Positive net gain favors prediction. The estimates below use 300 pairs each, in percentage points. Brackets give the paired mean ± 1.96 times the sample standard deviation of differences divided by √300. These pointwise Monte Carlo intervals describe simulation precision. They are distinct from the individual intervals for θ. See [all contrasts and standard errors](../results/study/contrasts.csv) in probability units.

| Response, θ | Net gain U−P | Selection D−P | Discard D−U |
|---|---:|---:|---:|
| Readout .39 | 0.511 [0.495, 0.527] | 0.732 [0.715, 0.748] | 0.221 [0.214, 0.227] |
| Readout .47 | 0.692 [0.677, 0.707] | 0.946 [0.930, 0.963] | 0.254 [0.247, 0.261] |
| Detector .55, .05 | −0.183 [−0.194, −0.172] | 0.0094 [−0.0002, 0.0190] | 0.193 [0.185, 0.200] |
| Detector .55, .11 | −0.205 [−0.215, −0.195] | 0.013 [0.006, 0.020] | 0.218 [0.211, 0.225] |
| Detector 1.05, .05 | −0.291 [−0.337, −0.244] | −0.036 [−0.081, 0.010] | 0.255 [0.230, 0.280] |
| Detector 1.05, .25 | −0.892 [−1.045, −0.740] | −0.275 [−0.427, −0.124] | 0.617 [0.523, 0.711] |

The prespecified recovery criterion requires a positive lower endpoint for U−P and zero failures for both arms. On readout, the gains from choosing a plan outweighed discarded information. At detector σ = .55 and θ = .11 the small positive selection gain was swamped by discard. At σ = 1.05 and θ = .25 selection itself hurt even at equal inference size. Every policy failed to resolve that threshold in every replicate despite zero erroneous decisions. Observed coverage alone is a poor measure of usefulness.

## Runtime and audit

The local three-process study took 71.89 seconds wall time on an AMD Ryzen 5 3400G, four cores and eight logical processors. [Per-cell means](../results/study/summary.csv) include planning and inference with checking. Mean P planning took 28.96–30.58 ms per replicate across cells, versus 7.04–7.56 ms for S and 0.26–0.29 ms for N. P timing includes candidate planning. U and D require no fitted plan. Inference means ranged from 11.95 to 22.17 ms. Within-process caching and fixed policy order favor later arms, especially P, which duplicates a candidate’s calibration. These measurements do not rank solver speeds or include physical acquisition costs. Binary64 multiplier export followed double-precision solves. No reduced-precision solver was tested.

The compressed JSON Lines files in [results/study](../results/study) follow replica then protocol policy order within each configuration. Each line is one complete certificate, or null on failure. [The isolated audit](../results/study/audit.json) rechecked all 9,000 proofs and corresponding trial records, including exact endpoints, decisions, coverage, shared Y, paid and retained totals, and consistency of nested prefix counts. Aggregate counts alone cannot establish physical sampling provenance. Timing columns and the raw CSV hash may change across runs. The seed, allocation code and stored proofs support separate replay and rechecking.

A second full execution took 78.69 seconds on the same machine. [The replay comparison](../results/study/replay.json) found identical values in every trial field except the two excluded timing columns, with identical SHA-256 digests for each of the six decompressed proof streams. This tests repeatability on the recorded stack. It is not independent statistical evidence from another seed.

## Limits and next hypothesis

- The 300/300 coverage cells are compatible with conservative Bonferroni boxes. With zero events in 300 independent repeats the exact one-sided 95% upper limit for a per-cell event probability is 1−0.05^(1/300), about 0.994%. Neither zero true error nor universal coverage follows. Do not pool dependent arms as independent trials.
- Pointwise simulation intervals have no multiplicity correction. Scenarios and the rule came from exploratory work. Conclusions cover only these matrices, truth vectors, margins, budgets and costs. Physical transfer, model misspecification, losses and temporal drift remain untested.
- The dense implementation and witness rounding favor small problems. Exact checks certify a feasible point and an enclosure. They do not quantify the optimality gap. A failed witness is reported separately from an inconclusive interval.
- **Next hypothesis** — in the broad detector, spending an equal additional budget on fixed uniform calibration will reduce inconclusives more than adding main draws. Compare both to the unchanged design on fresh paired streams at several prespecified margins. Include narrower and broader margins to detect saturation, record each side of the threshold separately, and measure the numerical gap before funding refinement. Use fixed final sample sizes for each arm. An adaptive stopping policy would need its own coverage argument.
