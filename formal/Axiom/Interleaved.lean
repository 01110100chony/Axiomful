module

public import Axiom.ChallengeRisk

/- Per-precursor latent states. An unrevealed assignment samples the same
   route law in both arms, even when the path's copy fidelity varies. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Interleaved
open Finset Axiom.Challenge Axiom.Paired Axiom.Recognition
open scoped Classical

structure Gate (I : Type) [Fintype I] where
  mass : I → ℝ
  nonneg : ∀ i, 0 ≤ mass i
  total : ∑ i, mass i = 1
  routed : I → Bool
  copyRate : I → ℝ
  valid : ∀ i, UnitRate (copyRate i)

variable {I : Type} [Fintype I]

noncomputable def route (g : Gate I) (i : I) : ℝ :=
  if g.routed i then g.mass i else 0

noncomputable def rate (g : Gate I) := ∑ i, route g i

noncomputable def matched (g : Gate I) :=
  ∑ i, ((g.mass i - route g i) / 2 + route g i * g.copyRate i)

noncomputable def ordinary (g : Gate I) (u a : ℝ) :=
  ∑ i, ((g.mass i - route g i) * u + route g i * a)

theorem route_nonneg (g : Gate I) (i : I) : 0 ≤ route g i := by
  unfold route
  split
  · exact g.nonneg i
  · exact le_rfl

theorem rate_unit (g : Gate I) : UnitRate (rate g) := by
  refine ⟨sum_nonneg fun i _ => route_nonneg g i, ?_⟩
  unfold rate
  rw [← g.total]
  apply sum_le_sum
  intro i _
  unfold route
  split
  · exact le_rfl
  · exact g.nonneg i

/-- Independent assignment multiplies every latent mass by the same
    positive inclusion probability. This holds for one slot at a time. -/
theorem concealment (g : Gate I) {p : ℝ} (pos : 0 < p) :
    (∑ i, p * route g i) / (∑ i, p * g.mass i) = rate g := by
  rw [← mul_sum, ← mul_sum, g.total, mul_one, mul_comm]
  exact mul_div_cancel_right₀ _ pos.ne'

theorem same_rate (g : Gate I) {p : ℝ} (pos : 0 < p) (lt : p < 1) :
    (∑ i, p * route g i) / (∑ i, p * g.mass i) =
    (∑ i, (1-p) * route g i) / (∑ i, (1-p) * g.mass i) := by
  rw [concealment g pos, concealment g (sub_pos.mpr lt)]

theorem ordinary_eq (g : Gate I) (u a : ℝ) :
    ordinary g u a = blend (rate g) u a := by
  unfold ordinary blend rate
  rw [sum_add_distrib, ← sum_mul, ← sum_mul, sum_sub_distrib, g.total]
  ring

/-- Only the conditional average copy rate of routed probes needs to
    dominate the forced positive. No division by a zero route probability. -/
def Calibrated (g : Gate I) (s : ℝ) : Prop :=
  UnitRate s ∧ rate g * s ≤ ∑ i, route g i * g.copyRate i

theorem matched_eq (g : Gate I) :
    matched g = (1 - rate g)/2 + ∑ i, route g i * g.copyRate i := by
  unfold matched rate
  rw [sum_add_distrib, ← sum_div, sum_sub_distrib, g.total]

theorem transfer (g : Gate I) {s : ℝ} (cal : Calibrated g s) :
    Transfer (rate g) (matched g) s := by
  have hu := rate_unit g
  let v := ∑ i, route g i * g.copyRate i
  have up : v ≤ rate g := by
    apply sum_le_sum
    intro i _
    exact mul_le_of_le_one_right (route_nonneg g i) (g.valid i).2
  have lo : rate g * s ≤ v := cal.2
  rw [matched_eq]
  rcases hu.1.eq_or_lt with e | pos
  · have zero : v = 0 := by
      rw [← e] at lo up
      exact le_antisymm up (by simpa using lo)
    refine ⟨hu, rate g, s, hu, cal.1, le_rfl, le_rfl, ?_⟩
    change (1-rate g)/2 + v = matchRate (rate g) s
    rw [zero, ← e, matchRate]
    ring
  have lower : s ≤ v / rate g := (le_div_iff₀ pos).mpr (by rw [mul_comm]; exact lo)
  refine ⟨hu, rate g, v / rate g, hu, ⟨cal.1.1.trans lower,
    (div_le_iff₀ pos).mpr (by rw [one_mul]; exact up)⟩, le_rfl, lower, ?_⟩
  unfold matchRate
  rw [mul_div_cancel₀ _ pos.ne']
  change (1-rate g)/2 + v = _
  ring

structure Experiment (I : Type) [Fintype I] (p : Channel → ℝ) (f : Probe → ℝ) (x : ℝ) where
  c : Gate I
  d : Gate I
  calC : Calibrated c (f 2)
  calD : Calibrated d (f 2)
  tagC : 1 - f 0 = matched c
  tagD : 1 - f 1 = matched d
  source : UnitRate x
  signal : ∃ u v, UnitRate u ∧ UnitRate v ∧ p 0 = readout x u v ∧
    p 3 = ordinary c u (p 1) ∧ p 4 = ordinary d v (p 2)

variable {p : Channel → ℝ} {f : Probe → ℝ} {x : ℝ}

theorem linked (e : Experiment I p f x) : Linked p f x (rate e.c) (rate e.d) := by
  refine ⟨e.tagC.symm ▸ transfer e.c e.calC, e.tagD.symm ▸ transfer e.d e.calD, e.source, ?_⟩
  obtain ⟨u,v,hu,hv,q,c,d⟩ := e.signal
  exact ⟨u,v,hu,hv,q,c.trans (ordinary_eq _ _ _),d.trans (ordinary_eq _ _ _)⟩

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {S : Run Ω}

theorem cap_risk (e : Experiment I p f x) (ok : VerifiedRun S w p f) :
    weight w (fun z => S.issued z ∧ ¬ safe S (rate e.c) (rate e.d) z) ≤ 1/100 :=
  tag_risk ok (linked e)

theorem joint (e : Experiment I p f x) (ok : VerifiedRun S w p f) :
    weight w (fun z => S.issued z ∧ ¬ validResult S x (rate e.c) (rate e.d) z) ≤ 1/20 :=
  joint_risk ok (linked e)

/-- If a fraction b of interventions is recognized in advance and those
    routes are suppressed, perfect copying loses b*r of the inferred rate. -/
theorem leak_bias (r b : ℝ) :
    r - 2 * (matchRate ((1-b)*r) 1 - 1/2) = b*r := by
  unfold matchRate
  ring

end Axiom.Interleaved
