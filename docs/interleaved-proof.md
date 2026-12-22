# AXIOM 0.29 · What random interleaving can establish

The operative question is whether the true probability of state 0 exceeds 1/2. Release a direction only when the entire nonempty compatible interval is on the corresponding side. Equality belongs to the lower side. The probability statement below includes abstentions.

## One precursor, two uses

In the 0.28 challenge the detector could recognize a separate testing phase and stop routing hidden controls there. In the interleaved design the controller uses **one acquisition**. For a given hidden preparation, the current slot is either an ordinary control or a tagged probe. The assignment must remain concealed from the instrument until it has irrevocably selected its route. A precomputed private schedule and a delayed reveal can implement this design if the physical system prevents leakage. Tags must be generated independently after commitment. Positive controls force the control branch and must be conservative for both hidden roles.

The argument is per precursor, conditional on membership in its ordinary and tagged pair. Exclude forced positives from the pair. Each of C and D contributes 416 ordinary and 320 tagged slots. Thus a fixed eligible position has marginal tag probability $320/736$. The selection indicators of different positions need not be independent. Sampling without replacement induces dependence.

For one position let $i$ be its latent state, with mass $w_i$, and let $a_i$ indicate a route through the control branch. Write $r=\sum_i w_i a_i$. If the tag assignment is independent of that state with probability $0<p<1$, then

$$
\frac{\sum_i p w_i a_i}{\sum_i p w_i}
= r =
\frac{\sum_i (1-p)w_i a_i}{\sum_i (1-p)w_i}.
$$

This is `Axiom.Interleaved.same_rate`. It is an equality of conditional probabilities. The realized fractions routed in the two samples can differ. Concealment at one slot does not imply independence of all count observations. A device can use feedback or position in the schedule, or remember how many probes remain. In particular, reserving fixed counts and revealing earlier labels can make a late assignment predictable. We require a memoryless stationary model or separate justification for the exact count marginals. Do not apply the guarantee to arbitrary adaptive routing.

## From routes to count probabilities

Let $u$ be the ordinary path's zero probability for a known state and $a$ its visible-control rate. Summing the two possible responses gives $u+r(a-u)$. A committed control route in state $i$ matches the tag with probability $s_i$. A decoy independent of the fresh fair tag matches it with probability $1/2$. The overall match probability is

$$
t=(1-r)/2+\sum_i w_i a_i s_i.
$$

Let $s_P$ denote forced-positive fidelity. Require $r s_P\le\sum_i w_i a_i s_i$ separately for C and D. This ordering is a physical assumption. The proof permits heterogeneous copy fidelity within each role. For $r>0$, the conditional mean fidelity is $\sum_i w_i a_i s_i/r$. When $r=0$, the match law is exactly one half, and the proof uses $s_P$ as an arbitrary admissible witness without division. The theorems `ordinary_eq`, `matched_eq`, `transfer` and `linked` connect these rates to the earlier challenge model.

## Scope of the guarantee

For each role the source and tag count marginals must be binomial at their specified sizes. One sufficient sampling model uses a private random permutation, independent fresh latent draws and readout noise for each event with fixed role-specific laws. Conditional on any permutation of final roles, averaging over fresh independent P precursor draws, each count is then a sum of a fixed number of independent Bernoulli variables with the same role-specific probability. Averaging over role permutations leaves each count law unchanged. Conditioning on the realized P precursor composition additionally requires equal fidelity across those precursors for this binomial argument. Lean takes these marginal laws as hypotheses. The 0.29 extension proves the finite-state route identities and the implication from those assumptions and verified tail inequalities to the risk bounds.

With the one-sided tag checks at 0.004, 0.004 and 0.002, `cap_risk` bounds the probability of issuing a cap below either routing rate by 1%. The five two-sided source bands spend a total of 4%. The theorem `joint` bounds by 5% the probability of issuing a checked result with an understated cap, a missed source probability or a wrong direction. This uses the common coverage event for all valid caps. No conditioning on a successful release is permitted. Omissions invalidate the fixed sample, and the checker must reject them. Selecting completed runs can still induce bias.

## A falsifiable failure mode

Suppose the detector suppresses routing on a fraction $b$ of tagged probes identified in advance, while the rest route at probability $r$. For perfect copying, $2(t-1/2)=(1-b)r$. The exact population underestimate is $br$ by `leak_bias`. With full advance information the probe looks like a fair decoy even at $r=1$. A route chosen after reveal can mimic the same law. Timestamp ordering can disprove a claimed protocol, but a fabricated log cannot establish causality. Suppressed probes can also disappear from a retained sample. This is why complete records and external support for the ordering are both required.

The software checks arithmetic and consistency. Its inputs cannot prove the physical assumptions, the authenticity of an intervention or that the controller kept the key private. The release contains synthetic evidence only.

## Exact diagnostic for a shared routing state

The [standalone diagnostic](../scripts/check_route_dependence.py) answers a different question from the prespecified paired comparisons. It was added during integration to test whether marginal concealment is sufficient. Run `python -I -S scripts/check_route_dependence.py` from the full repository. The probabilities are calculated by integer summation, with no sampling.

Fix perfect copy fidelity and a fair decoy. Compare independent routing coins on every hidden event with one fair routing coin shared across both roles and the entire run. The routing probability for a randomly chosen hidden event in the population is 1/2 in both models. Tag assignment is independent of the routing process. Each probe has match probability 3/4 in either model. In the shared model the two match counts are both 320 if the coin is one. Otherwise they are independently binomial with 320 trials and probability 1/2. They do not have binomial marginals at 3/4.

Using the actual 320-trial tag limits, the chance of reporting a bound below the **population** routing probability is about 0.0001071% under independent routing and **49.69685%** with the shared state. The script sums the joint masses by larger match count and applies the below-chance guard. This computation isolates failure of the cap guarantee. It makes no statement about source error or about bounding the realized route conditional on that run's latent state. An experiment with persistent run effects must define its estimand and use a sampling model that accounts for those effects.
