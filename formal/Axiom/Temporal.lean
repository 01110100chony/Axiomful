module

public import Axiom.PairedGenerator

/- Nonnegative products at one fixed horizon. The block laws may all differ. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Temporal
open Finset Axiom.Generator
open scoped Classical

variable {I X : Type} [Fintype I] [DecidableEq I] [Fintype X]

noncomputable def mean (w f : X → ℝ) := ∑ z, w z * f z

theorem expectation_product (p f : I → X → ℝ) :
    mean (product p) (product f) = ∏ i, mean (p i) (f i) := by
  unfold mean product
  simp only [← prod_mul_distrib]
  exact (Fintype.prod_sum (κ := fun _ : I => X) (fun i z => p i z * f i z)).symm

omit [DecidableEq I] in
theorem product_bound {g : I → ℝ} (h : ∀ i, 0 ≤ g i ∧ g i ≤ 1) : ∏ i, g i ≤ 1 := by
  classical
  induction (univ : Finset I) using Finset.induction_on with
  | empty => simp
  | @insert i s hi ih =>
    rw [prod_insert hi]
    exact (mul_le_mul_of_nonneg_left ih (h i).1).trans (by simpa using (h i).2)

theorem markov {w f : X → ℝ} (hw : ∀ z, 0 ≤ w z) (hf : ∀ z, 0 ≤ f z)
    (budget : mean w f ≤ 1) (event : X → Prop) (cross : ∀ z, event z → 20 ≤ f z) :
    weight w event ≤ 1/20 := by
  apply (le_div_iff₀ (by norm_num : (0:ℝ) < 20)).mpr
  apply le_trans _ budget
  unfold weight mean
  rw [sum_mul]
  apply sum_le_sum
  intro z _
  by_cases e : event z
  · simpa [e] using mul_le_mul_of_nonneg_left (cross z e) (hw z)
  · simpa [e] using mul_nonneg (hw z) (hf z)

noncomputable def factor (up : Bool) (s : ℝ) := (16 + if up then s else -s)/16

theorem factor_nonneg {s : ℝ} (h : -8 ≤ s ∧ s ≤ 8) (up : Bool) :
    0 ≤ factor up s := by
  cases up <;> simp only [factor, Bool.false_eq_true, ↓reduceIte] <;> linarith

theorem average_factor {w s : X → ℝ} (norm : ∑ z, w z = 1) (up : Bool) :
    mean w (fun z => factor up (s z)) = factor up (mean w s) := by
  cases up <;> simp [factor, mean, mul_div_assoc', mul_add, sum_add_distrib,
    ← sum_div, ← sum_mul, norm]

variable {p s : I → X → ℝ}

noncomputable def wealth (s : I → X → ℝ) (up : Bool) (z : I → X) :=
  ∏ i, factor up (s i (z i))

theorem product_test (hw : ∀ i z, 0 ≤ p i z) (hn : ∀ i, ∑ z, p i z = 1)
    (hs : ∀ i z, -8 ≤ s i z ∧ s i z ≤ 8) (up : Bool)
    (direction : ∀ i, factor up (mean (p i) (s i)) ≤ 1)
    (event : (I → X) → Prop) (cross : ∀ z, event z → 20 ≤ wealth s up z) :
    weight (product p) event ≤ 1/20 := by
  let f (i : I) (z : X) := factor up (s i z)
  have pos : ∀ i z, 0 ≤ f i z := fun i z => factor_nonneg (hs i z) up
  apply markov (product_nonneg hw) (product_nonneg pos) _ event cross
  rw [expectation_product]
  apply product_bound
  intro i
  constructor
  · exact sum_nonneg fun z _ => mul_nonneg (hw i z) (pos i z)
  · exact (average_factor (s := s i) (hn i) up).le.trans (direction i)

noncomputable def decide (s : I → X → ℝ) (z : I → X) : Certificate.Verdict :=
  if 20 ≤ wealth s true z then .above
  else if 20 ≤ wealth s false z then .atOrBelow
  else .inconclusive

/-- The wrong direction is fixed by the truth, before the observations. -/
theorem directional_risk (hw : ∀ i z, 0 ≤ p i z) (hn : ∀ i, ∑ z, p i z = 1)
    (hs : ∀ i z, -8 ≤ s i z ∧ s i z ≤ 8) (x : ℝ)
    (direction : ∀ i, (x ≤ 1/2 → mean (p i) (s i) ≤ 0) ∧
      (1/2 < x → 0 ≤ mean (p i) (s i))) :
    weight (product p) (fun z => ¬ Certificate.Consistent (decide s z) x (1/2)) ≤ 1/20 := by
  by_cases low : x ≤ 1/2
  · apply product_test hw hn hs true
    · intro i
      simp only [factor, ↓reduceIte]
      linarith only [(direction i).1 low]
    · intro z bad
      by_contra no
      unfold decide at bad
      rw [ite_eq_right no] at bad
      split at bad
      · exact bad low
      · exact bad True.intro
  · have hi := lt_of_not_ge low
    apply product_test hw hn hs false
    · intro i
      simp only [factor, Bool.false_eq_true, ↓reduceIte]
      linarith only [(direction i).2 hi]
    · intro z bad
      unfold decide at bad
      split at bad
      · exact (bad hi).elim
      · split at bad
        · assumption
        · exact (bad True.intro).elim

omit [DecidableEq I] in
theorem integer_cut (v : I → ℤ) :
    (20:ℝ) ≤ (∏ i, (v i : ℝ)/16) ↔ (20:ℤ)*16^Fintype.card I ≤ ∏ i, v i := by
  rw [prod_div_distrib, prod_const, card_univ, le_div_iff₀ (by positivity)]
  norm_cast

end Axiom.Temporal
