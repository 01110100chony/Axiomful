# AXIOM 0.8 · Choosing a block after numerical triage

## Scope and design

The research question concerns the gain in **correct, decisive answers at fixed additional spending**. Recalibration collects more counts from known prepared states under a stationary response. A repair, drift correction or new detector would require a different model. The [cross region](regions-method.md) requires mutually independent streams including the potential extensions. Within each multinomial stream the categories are dependent. The target, strict threshold, region, two block sizes, prices, protection and rule are fixed before the baseline.

Use the [same numerical gate](triage-method.md) in all four arms. A decisive baseline stops immediately. Otherwise the inner witnesses can prove ambiguity. If needed, a tighter multiplier vector can resolve the question on the same boxes. Only subjects still pending may spend. The controls always measure or always recalibrate at that point. Both selectors use the [original resolution forecast](resolution-method.md). All four arms use the same initial region and keep its assignments frozen through both hypothetical projections and real extensions.

## Development

In [v0.7](regions-study.md), 16 losses shared a particular action change. That outcome-selected subset could exaggerate gains from a reversal. We took **all 1,263 pending cross cases** from that archive as development data. The [completion program](../experiments/choice/develop.py) checks the archive hashes, reuses the existing paired increments and verifies both terminal outcomes. It computes the missing path with the original assignments. No subject from this archive contributes to the new confidence intervals.

For a pending case, let S = 10¹². Let M and C be the original measurement and recalibration forecasts in integer ticks of 1/S. Let d₀ be the exact outer width after any same-data refinement. Let d_M and d_C denote the exact widths of the verified outward intervals on the projected counts. The projections reuse existing solves and do not enter the final scientific certificate as observations.

```text
D = M − C
H = M + C − S
W = round_even(S × (d_C − d_M) / d₀)
A = 20D + aW + bH + cS
```

The candidate selects measurement for A ≥ 0. A positive W favors measurement when a is positive. H allows the threshold for switching to vary with the combined forecast level. H centers two separate probabilities around a sum of one. The two actions can both succeed or both fail. A is a ranking score and has no probability interpretation. Width alone ignores how the interval moves relative to the threshold.

The [exploratory search](../experiments/choice/fit.py) considered 9 × 7 × 11 settings. It maximized 40 times the number correct minus changes from triage. The factor 40 was a development preference to discourage many overrides for small apparent gains. Ties favored fewer nonzero coefficients, then smaller absolute sum, then grid order. This objective differs from the prespecified confirmation endpoint.

The [selected weights](../results/choice-development/selection.json) were (40, −2, 0). All five leave-one-response-family-out fits selected those weights. The full development sample improved from 954 to 958 correct with 53 switches, five wins and one loss. These refits reuse the same populations and do not establish external performance. We fixed the rule and [protocol](../experiments/choice/PROTOCOL.md) locally before simulating confirmation. No independent timestamp or external registration is claimed. A subsequent repeat from the v0.7 archive reproduced all twelve [development stream hashes](../results/choice-development/hashes.json) and the selection file byte for byte.

## Portable implementation

Use `plan(..., policy="adjusted", region="cross")` or the [CLI example](../RESEARCH.md#does-a-width-adjustment-improve-the-choice). The [planner](../src/axiom/adaptive.py) and [standalone verifier](../standalone/verify.py) enforce equal total block spending, including the effects of indivisible blocks and any cap. The research tags are `axiom/adjusted-1` and `axiom/adjusted-weighted-1`. The experiment covers only symmetric protection, equal unit prices and the stated block sizes. Support for weighted protection in the verifier conveys no measured benefit in that setting.

When acquisition is needed the request retains the original forecast ticks. Its `adjustment` object records `reference_action`, `relative_width_ticks` and `signed_score`. The checker derives all three from the baseline and projections. Width arithmetic and rounding are rational. Stops and completed refinements have no adjustment and spend nothing. The independent [recalculation](../experiments/choice/check.py) builds the projected inequalities separately, recomputes the signed dual endpoints, uses a covariance matrix for the forecast variance and checks A = 18M − 22C + 40W + 2S. It also checks the original rule's comparison M ≥ C, which holds for the equal sizes, rates and costs in this study.

The coverage proof remains the [two-prefix cross argument](regions-method.md#finite-sample-argument). For each stream, condition only on the other baseline streams to fix its allocation. Sum the unconditional error bounds over streams at each of the two possible fixed extensions. Their error budgets sum to α. Each baseline stream occurs unchanged in one branch and has a baseline budget no larger than that branch's. The same assignments must be used throughout. Thus adaptive selection is allowed on the joint coverage event. A forecast error can lower power. Only the checked endpoint comparisons L > t or U ≤ t can issue a decisive answer. The unconditional error guarantee does not imply conditional coverage given a particular action or a decisive result.

## Paired inference

Each suite independently draws subjects from its frozen mixture. The pending event is determined before acquiring either potential block and shared by all arms. Conditional on the pending count n, those cases follow the mixture conditional on eligibility. That conditional distribution can have quite different response frequencies from the original mixture.

For two rules let Y be 1 for a correct decisive result and 0 for all other outcomes including failures. Define wins by Y₁ − Y₂ = 1 and losses by Y₁ − Y₂ = −1. The gain estimator is (wins − losses)/n. The two counts have binomial marginals with probabilities p₊ and p₋. No independence between them is required.

There are five comparisons per suite and two suites. Allocate 0.05/40 to each of four one-sided bounds per comparison. For each probability use Clopper–Pearson limits checked with integer binomial tails and outward rounding on a 10⁻¹⁰ grid. The [implementation](../experiments/acquisition/summarize.py) returns [L₊ − U₋, U₊ − L₋]. A union bound gives simultaneous coverage of at least 95% over the ten gains under this simulation design. Empty pending sets give no claim. These intervals concern Monte Carlo uncertainty in performance. They are separate from the scientific interval for each target. The [study report](choice-study.md) documents the replacement criterion and evaluation.
