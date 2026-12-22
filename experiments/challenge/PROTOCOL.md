# AXIOM 0.28 · Calibrated tag challenge

Freeze this file followed by protocol.json as LF UTF-8 before sampling. One fixed final analysis. No interim stopping, selecting a split after seeing data, extension or tuning. Synthetic independent binary observations given the assignments. x denotes the source probability of state 0. The question is strictly x > 1/2. All profile entries are percentages.

## Measurement

Recognition means routing a hidden preparation to the corresponding visible-control branch. At a separate test bench commit the route first. Then draw a fresh fair tag. The ordinary branch emits a fresh fair decoy independent of the tag. On the control branch the test output copies the tag with probability s_i, otherwise inverts it. Randomly interleave probes of hidden roles C,D and forced control-branch positives P. Record matches between tag and output. Probe routing probabilities h_C,h_D give match probabilities 1/2 + h_i (s_i - 1/2). The positive match probability is s_P. Never expose roles to the classifier or tags before commitment.

For supported transfer, operational recognition r_i <= h_i and s_P <= s_i separately for both roles. Require stationary binomial marginals, the 0.27 source mixture, decoy independence and a faithful route intervention. Without independent support for these premises the operational rule withholds. Test violations deliberately. In aware the detector recognizes the challenge and stops recognizing probes. In biased the forced positive overstates fidelity. Identical laws of clean at 55% and aware at 50% are an identification check.

## Inference

Split 5,120 observations into 3n challenges and (5120-3n)/10 complete ten-slot source cycles, each with six Q and one each A,B,C,D as in 0.27. Count all positives. Interrogations have equal unit cost. Test-bench installation and time are outside this comparison. Investigate n = 100, 320 (primary) and 640 per role. Use one-sided Clopper-Pearson upper match bounds U_C,U_D each at 0.004 and lower positive bound L at 0.002. If L <= 1/2 or any U < 1/2 use a common bound of one. Otherwise cap each ratio (U_i-1/2)/(L-1/2) at one and round up to thousandths. Use their maximum R. Compute the exact compatible source interval with the 0.27 projection using the five source bands at each tail (12,1,1,3,3)/1000. All binomial limits are rounded outward on the 10^-10 grid and checked by integer inequalities. Release above only for lower > 1/2 and at_or_below only for upper <= 1/2. Empty intervals withhold and count as misses.

## Comparisons

Eight paired arms. Withhold, three full 512-cycle 0.27 comparators with caps 100%, 25% and the actual maximum recognition (oracle), a naive n=320 ratio using empirical frequencies clipped to [0,1] and rounded upward (one if positive frequency <= 1/2), and the three calibrated splits. Use the original 0.27 source allocation for the full comparators. The naive ratio uses the same reduced source budget as calibrated. Neither naive nor oracle is an operational option. Apply even unsupported transfers as explicit stress tests. Contrast with the withhold arm in these settings.

Sample paired cumulative counts on independent source and challenge streams using PCG64DXSM SeedSequence([seed, zero-based profile index, x percent]). Use a row-major 8192 by 29 matrix of 53-bit uniforms per cell. First the four consecutive increasing source-cycle increments each in Q,A,B,C,D order, then the three increasing challenge increments each in C,D,P order. Invert each binomial CDF with exact integer cuts floored on the 53-bit grid. Save all stream hashes and end probes. For raw fixtures run a separate event-level emulator at n=320 using fixture_seed plus profile index, x=60 for up, quarter and asymmetric, 40 for down, 50 for aware and weak. No selection on result.

## Endpoints and criteria

For all arms report correct, wrong, inconclusive and paired correctness gains and losses versus the full 100% arm. For interval arms report noncoverage, empty sets, underestimated common bounds, and joint failures (underestimate or miss or wrong). For calibrated and naive arms report mean caps and quartiles plus paired correctness gains and losses against the oracle. All denominators include abstentions. Include paired gain and loss against the fixed 25% rule for the primary analysis. Means and quartiles are descriptive. Use simultaneous 99% Clopper-Pearson limits Bonferroni over all reported event rates, enlarged by 10^-10 per bound for discretization. Bound paired differences by subtraction of opposite discordance limits. All criteria use these simultaneous limits.

1. With supported transfer, all calibrated joint-failure upper limits below 5% and common-bound underestimate upper limits below 2%. The latter is a finite simulation check of the tighter 1% theorem.
2. In up at 60%, the primary paired correct-rate gain lower limit over the full 100% arm exceeds 50 percentage points.
3. In aware at 50%, the wrong-decision lower limit for the primary analysis under false transfer exceeds 75%. Withhold makes no mistakes or directional decisions.

Report failures. Do not extend a favorable result to recognition of mental states, arbitrary black boxes, adapted routing, untrusted probes, repeated looks or hardware.
