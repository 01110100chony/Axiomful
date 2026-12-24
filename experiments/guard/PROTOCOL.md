# Detecting and controlling loss of calibration

Prospective computational specification for a retrospective stress test.
Freeze before running the new policy. The IBM counts, earlier transfer
results, four mistakes and file order diagnostics are known. The only
new randomness is in the synthetic study. No hardware submission,
independent hardware validation or claim of chronological drift.

## Policy and primary outcomes

Readout is binary, response is the probability of reading zero. Target
x is the probability of requesting command zero. Test x > 0.5.
Preplan one source count, two old calibration columns, two current
pilot columns, and two current cumulative columns after one optional
top-up. Seven two-sided marginal Clopper-Pearson intervals, each tail
1/280, give a joint 5% budget per experiment. Use AXIOM's outward grid.
Intersect pilot and cumulative current bands if continuing. Distinguish
evidence for any difference from evidence that maximum absolute column
change D exceeds 0.05. Classify D as within (upper <= 0.05), exceeded
(lower > 0.05), unresolved, or incompatible if current bands conflict.
Upper bounds concern both columns jointly. Merely failing to alarm
cannot authorize use of the old channel.

A direction requires current evidence. Expand each current band by
an externally justified maximum absolute gap g between current controls
and source responses. Use g=0 for the primary comparisons. Project
against the single source interval and release if decisive. Stop on
incompatibility. If ambiguous after the pilot, request exactly the
remaining controls and repeat once. On a terminal ambiguity abstain.
Do not borrow old counts. Record diagnostics at pilot and stopping time.
An unasserted model withholds all decisions. The study explicitly
evaluates the conditional rule even when assumptions may fail.

Compare (i) ordinary fixed binary AXIOM with old columns, (ii) that
rule inhibited only by a pilot alarm D > 0.05 or conflict, (iii) guarded
policy and (iv) ordinary fixed binary AXIOM with full current columns.
Ordinary rules use alpha 0.05. Report cost as fresh labelled shots across
both columns, including pilots. Count all decisions, wrong, withheld,
incompatible, interval misses and requested second looks. Error among
issued decisions is undefined at zero. Report the pilot and final status
frequencies. Do not rank unlike abstention rates by accuracy alone.

## Archived stress test

Use all original cyclic matches from the IBM study at 44f85ad passing
the QASM map check at both ends. Keep the 16 snapshots and five
ordered mixtures (25,45,50,55,75 percent) with identical original
selectors, initial calibration from the other snapshot's first half
and current controls from the source snapshot's first half. Take the
first 128 per state as pilot (primary), and separately 32 and 512 for
cost sensitivity. Never choose a size per outcome. Full current is
the entire first half. No source shot may enter a current calibration
in its own case. Check all 80 old and local outcomes against the stored
sensitivity records. Track each of the four known errors separately.
Also repeat all 80 at 128 with g=0.05. Report per snapshot and pooled.
These records overlap across cases and exhibit nonstationarity. No
frequency confidence claim. Ordered mixtures are constructed offline.
An empirical difference between two complete samples is no ground
truth for D.

## Independent model stress test

Use 4096 draws per profile for each of seeds 835097 and 219421. Fresh
streams are independent binomials for old A and B, pilot A and B,
increments A and B, and source with q=x*a_source+(1-x)*b_source.
Sizes per state are old 1024, pilot 128, full 1024. Source size 1024.
Use exact integer CDFs, Python 3.12 Random, seeded per profile and
replication. Share all counts between methods. Old response is
(0.96,0.04) unless otherwise stated. Source equals current controls
except where explicitly specified.

| Profile | x | Current controls | Other |
|---|---|---|---|
| stable | 0.75 | 0.96,0.04 | |
| tie | 0.50 | 0.96,0.04 | |
| tolerance | 0.50 | 0.96,0.09 | D exactly 0.05 |
| small | 0.50 | 0.96,0.12 | |
| up | 0.45 | 0.96,0.24 | |
| down | 0.55 | 0.76,0.04 | |
| reversed | 0.75 | 0.04,0.96 | |
| singular | 0.75 | 0.50,0.50 | |
| clean | 0.50 | 0.999,0.001 | old 0.999,0.001 |
| twin | 131/230 | 0.96,0.04 | |
| hidden | 0.45 | 0.96,0.04 | source 0.96,0.24, reuse twin observations exactly |

Repeat hidden with the correct gap g=0.20. Twin and hidden have equal
observable law. Show why controls cannot detect this violation even
with infinitely many trials. Include an exact small-sample audit of
all count paths for n=6, old 4, pilot 3 and full 6 on up, tie,
reversed and hidden with correct g.

For every seed and profile including the protected hidden case, bound
these seven Monte Carlo probabilities simultaneously by two-sided exact
binomial intervals at 99% family confidence over both seeds, all
profiles and endpoints (168 rates). Use outward grid limits. Track
wrong per experiment for four methods, guarded issuance, top-up and
guarded joint failure. The joint event counts any wrong drift bounds
at either used look, inconsistent bands, infeasible projection or missed
truth in any used guarded interval. Include every refusal of an
incompatible model. A valid model's joint rate must have upper limit
at most 5% to pass this stress check. Failure to resolve that rate is
reportable. Check the protected arm independently of the intentionally
invalid hidden arm. Compare structural agreement of twin and hidden
outputs. Report negative results without retuning, including whether
an unprotected historical direction escapes the alarm. No claim of
conditional risk control or general dominance.
