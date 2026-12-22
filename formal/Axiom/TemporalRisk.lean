module

public import Axiom.RandomSlots

/- Slot responses can change even within one cycle. Conditioning is on the assigned
   role at a given slot, before observing the readout. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Temporal
open Finset Axiom.Generator Axiom.Paired
open scoped Classical

variable {X I : Type} [Fintype X] [Fintype I] [DecidableEq I]

structure LocalLaw (r : Record X) (w : X → ℝ) (x : ℝ) (a b : Slot → ℝ) : Prop where
  nonneg : ∀ z, 0 ≤ w z
  total : ∑ z, w z = 1
  uniform : UniformPair w r.first r.second
  controlA : ∀ t, weight w (fun z => r.first z = t ∧ r.zero z t) =
    weight w (fun z => r.first z = t) * a t
  controlB : ∀ t, weight w (fun z => r.second z = t ∧ r.zero z t) =
    weight w (fun z => r.second z = t) * b t
  main : ∀ t, weight w (fun z => unknown r t z ∧ r.zero z t) =
    weight w (unknown r t) * readout x (a t) (b t)
  contrast : 0 ≤ ∑ t, (a t - b t)

theorem mean_score {r : Record X} {w : X → ℝ} {x : ℝ} {a b : Slot → ℝ}
    (h : LocalLaw r w x a b) :
    mean w (score r) = (8/10)*(x-1/2)*∑ t, (a t - b t) := by
  have linear : mean w (score r) =
      mean w (hitsFor r (unknown r)) - 4 *
      (mean w (hitsFor r (fun t z => r.first z = t)) +
      mean w (hitsFor r (fun t z => r.second z = t))) := by
    unfold mean score
    rw [← sum_add_distrib, mul_sum, ← sum_sub_distrib]
    apply sum_congr rfl
    intro z _
    ring
  rw [linear, expected_hits, expected_hits, expected_hits]
  rw [← sum_add_distrib, mul_sum, ← sum_sub_distrib, mul_sum]
  apply sum_congr rfl
  intro t _
  rw [h.main, h.controlA, h.controlB, single_role h.uniform,
    single_role (uniform_swap h.uniform), other_role r h.uniform h.total]
  unfold readout
  ring

theorem randomized_risk (r : I → Record X) (p : I → X → ℝ) (x : ℝ)
    (a b : I → Slot → ℝ) (law : ∀ i, LocalLaw (r i) (p i) x (a i) (b i)) :
    weight (product p) (fun z => ¬ Certificate.Consistent
      (decide (fun i => score (r i)) z) x (1/2)) ≤ 1/20 := by
  apply directional_risk (fun i => (law i).nonneg) (fun i => (law i).total)
    (fun i => score_range (r i)) x
  intro i
  rw [mean_score (law i)]
  constructor
  · intro h
    exact mul_nonpos_of_nonpos_of_nonneg
      (mul_nonpos_of_nonneg_of_nonpos (by norm_num) (sub_nonpos.mpr h)) (law i).contrast
  · intro h
    exact mul_nonneg (mul_nonneg (by norm_num) (sub_nonneg.mpr h.le)) (law i).contrast

/-- At the null boundary, leaving controls unchanged and replacing one tenth
    of the unknown states toward zero biases a locked cycle score upward. -/
theorem phase_counterexample :
    8 * readout (1/2) 1 (1/10) - 4*(1+0) = 2/5 ∧
    (8/10 : ℝ) * (1/2-1/2) * (2+8*(1-1/10)) = 0 := by
  norm_num [readout]

theorem opposite_factors (v : ℝ) : factor true v * factor false v ≤ 1 := by
  simp only [factor, Bool.false_eq_true, ↓reduceIte]
  linarith only [sq_nonneg v]

omit [Fintype X] [DecidableEq I] in
theorem exclusive (s : I → X → ℝ) (hs : ∀ i z, -8 ≤ s i z ∧ s i z ≤ 8) (z : I → X) :
    ¬ (20 ≤ wealth s true z ∧ 20 ≤ wealth s false z) := by
  have bound : wealth s true z * wealth s false z ≤ 1 := by
    unfold wealth
    rw [← prod_mul_distrib]
    apply product_bound
    exact fun i => ⟨mul_nonneg (factor_nonneg (hs i _) true)
      (factor_nonneg (hs i _) false), opposite_factors _⟩
  intro h
  have e := mul_le_mul h.1 h.2 (by norm_num) (le_trans (by norm_num) h.1)
  linarith only [bound,e]

end Axiom.Temporal
