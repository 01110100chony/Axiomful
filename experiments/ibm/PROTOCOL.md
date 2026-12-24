# IBM repetition-code audit

Freeze before computing readout rates or AXIOM results. This is retrospective
and public. File layouts, catalogue totals and metadata were inspected. No
independent timestamp, blind selection or new IBM job is claimed.

Use Samuel Stein, [Zenodo 20768087 v0.1](https://doi.org/10.5281/zenodo.20768087),
CC BY 4.0. Require the three device tarballs with Zenodo MD5 values in device order
fez, kingston and pittsburgh of 27ce2827dde0713a436179121bfd7173,
7ed09b461e962c174cedb6c7ee44018b and be1614be0ab19664517b760a8b2bf5bd.
Record SHA-256 too. Require 41, 155 and 156 snapshots respectively and account for
3,779,584 shots across the two circuits per snapshot. Fail closed on disagreement.
Keep all distances, rounds, bases and shot budgets. Validate logical labels from
metadata and register dimensions against the supplied circuit descriptions.
One observation per shot is the strict majority of final data bits on the
numerically lexicographically first physical chain. The distances are odd.
Ignore syndrome bits. This fixed lossy decoder is part of the channel.
Parallel chains would duplicate the experimental unit.

Estimate the probability x of **requesting logical zero**. An X-basis command
also uses the archive's logical label. No perfect physical preparation,
pre-measurement population, isolated readout error or ideal circuit fidelity
is inferred. Test x > 1/2 with target 0, fixed binary AXIOM and nominal
alpha 0.05 per analysis. Replay every nonempty proof against external counts.
Keep empty projections as refusals and misses. Never retry with another method.

1. Primary hardware check. Within every snapshot use the first half of
each labelled circuit in file order as calibration and the remaining half of
each circuit separately as the source. This gives pure inputs x = 0, 1.
Index order is not a timestamp. Check containment of the known endpoint and
direction. Report per-state shifts in zero-readout frequency. Test equality of
halves with the exact two-sided conditional hypergeometric test (sum masses
no larger than observed) under within-circuit exchangeability. Bonferroni
at 0.05 over 704 tests. No inference of independence from a null result.
2. Transfer challenge. Within identical device, distance, rounds, basis
and selected physical chain group, sort jobs by numeric suffix. Pair each
with its cyclic predecessor for calibration, excluding singleton groups
from this arm only. Keep the same halves for source and calibration. No
chronological claim. Compare paired losses and gains of containment on the
eligible subset. Report number unmatched. Diagnose response changes with
two-sided Fisher tests between the actual calibration and source samples,
Bonferroni at 0.05 across this separate family of two per eligible snapshot.
Neither family controls the combined search at 5%.
3. Offline mixtures. Repeat within snapshot with a uniform random permutation
of each circuit's indices before the half split. Use one independent random
integer in [0,99] for each position of the second half. Take that position's
zero-circuit measurement when the integer is below 25, 50, 55 or 75
respectively, otherwise use the one-circuit measurement. Share the uniforms
across settings. Use Python 3.12 random.Random with string seed
`axiom-ibm-1/<snapshot path>/<stream>`, streams 0, 1 (shuffle), mix
(randrange). No reuse within a case. Truth is the mixing probability,
not the realized share. No synthetic detector outputs. This is a constructed
source. Record realized shares separately. Repeat on the file-order halves
with the same selectors as a paired sensitivity analysis.
4. For randomized splits also compute a distribution-free archive benchmark.
Project three clipped frequency bands of radius sqrt(5/(2n)) for each
analysis and sqrt(13/(2n)) for simultaneous protection over all 1,408
randomized mixtures, rounding radii up at 1e-10. Justify by a without-replacement
moment bound over the offline randomization conditional on fixed archives.
Do not apply this guarantee to the ordered split or future hardware.
5. Report per device and pooled counts by arm and truth, containment, mean
nonempty width, issued, wrong, inconclusive, refused, wrong among issued
(undefined at zero), and wrong for two forced baselines, raw frequency > 1/2
and clipped linear inversion using the same calibration (abstain at zero
denominator). Include interval containment and wrong directions by basis.
Compare abstention alongside error. Rows sharing shots, calibration, devices
or preparation schedules are dependent. Report descriptive counts without
independent-trial confidence intervals, selective certification or claims of
superiority. Preserve all cases and an auditable path from archive to decision.
No pass quota or tuning. An incompatibility is a scientific result.
