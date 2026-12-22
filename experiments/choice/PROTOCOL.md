# AXIOM 0.8 · frozen acquisition comparison

## Development boundary

The 1,263 pending cross cases from v0.7 are development only, including all 211 highlighted switches. Using the stored potential increments, fit the missing branch under the same frozen cross assignments. On that archive choose one rule from 693 settings of three integer coefficients. Maximize 40 times correct decisions minus action changes from the incumbent, then prefer fewer nonzero coefficients and lower absolute sum, then grid order. This exploratory criterion discourages frequent overrides. Examine leave-one-response-family-out refits. A design probe used deterministic rounded population means to set challenging margins, without sampling trial outcomes. The selection report and design are frozen locally before new simulation.

## Arms

Hold the cross region, symmetric two-prefix protection, threshold, target, prices, full block sizes and the complete stop/refinement gate fixed at their v0.7 settings. At each pending baseline compare the existing triage rule, the adjusted candidate, always measure and always recalibrate. Fixed actions share the stop. No arm sees a future increment or simulated truth before choosing. Use native binary64 multiplier export. Both actions cost the full 12,288 units. No retries or trial replacement.

For equal spend, let M,C denote original forecast ticks, S = 10^12, H = M+C−S and W the nearest integer to S times projected calibration width minus projected measurement width, divided by the current interval width (ties to even). More precisely W = round(S (width_C − width_M) / width_initial). Choose measurement if 20(M−C) + 40W − 2H ≥ 0, calibration otherwise. Do not tune after simulation. The signed score has no probability interpretation.

## Independent confirmation

Generate 3,600 subjects per suite by PCG64 substreams spawned in suite then shard order. Use the inherited sampling design. Reference draws one of the ten original worlds uniformly and an independent fair swap of measured rows zero and three. Transfer draws one of twelve unseen worlds uniformly, then a uniform permutation of measured rows. Even world indices use threshold minus the stated margin, odd indices use plus. For transfer, non-target masses divide the remainder in proportions 45/35/20. Matrix entries are percentages. For a pair [u,v], the last row has u in each nuisance column and v in the target column. The first three rows split the remainder by 90/5/5 with the diagonal largest for nuisance columns, and equally for the target. This includes weak, reversed and tied contrasts. Draw main, calibration in column order, fix all choices, then always draw the two potential blocks in measure then calibrate order. Fit both extensions only for pending subjects.

## Endpoints and decision

Primary denominator is subjects requiring acquisition within each suite. It is common to all arms and determined before extension. Correct means a decisive verified answer on the right side. Failures have no correct answer. No promotion after any failed proof. Within each suite compare adjusted with triage and both with each fixed control. Report paired wins and losses with ten simultaneous two-sided intervals. Use binomial Clopper–Pearson bounds per discordance probability with tail 0.05/40, subtract opposite endpoints and round outward. Condition on the pending count. For zero pending, make no claim.

Recommend replacing triage only if the adjusted lower gain bound exceeds one percentage point against triage in both suites and exceeds zero against each fixed action in both suites. Assess triage itself separately against both fixed actions. Report unconditional rates, action mix, transitions, initial stops, incorrect answers, inconclusives, widths, cost, target coverage, paired regret against the better realized action and calibration of forecast probabilities descriptively. Never count the best realized action as a deployable selector. Report response-specific splits as descriptive only.

Verify each path independently of the solver, replay random inputs and the decision arithmetic, cross-check interval calculations and regenerate the complete simulation. Include a separate dependence sensitivity diagnostic with no coverage or efficacy claim under dependence. The freeze is local with no external registration.
