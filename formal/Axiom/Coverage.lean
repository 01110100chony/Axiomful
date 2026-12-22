module

public import Axiom.Sampling
public import Mathlib.Data.Fintype.Sum
public import Mathlib.Data.Fintype.Prod

@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial
open Finset
open scoped Classical

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {K : Ω → ℕ} {n : ℕ} {p : ℝ}

def Checks (n k num den : ℕ) (D L H : ℤ) :=
  Endpoint n k num den D L ∧ Endpoint n (n-k) num den D (D-H)

def Inside (D L H : ℤ) (p : ℝ) := (L : ℝ) ≤ D * p ∧ (D : ℝ) * p ≤ H

theorem both_sides {num den : ℕ} (hw : ∀ o, 0 ≤ w o) (h : Marginal w K n p)
    (hr : num < den) (D L H : Ω → ℤ) (issued : Ω → Prop)
    (ok : ∀ o, issued o → Checks n (K o) num den (D o) (L o) (H o)) :
    weight w (fun o => issued o ∧ ¬ Inside (D o) (L o) (H o) p) ≤ 2 * budget num den := by
  let bad : Bool → Ω → Prop
    | false => fun o => issued o ∧ (D o : ℝ) * p < (L o : ℝ)
    | true => fun o => issued o ∧ (D o : ℝ) * (1-p) < ((D o - H o : ℤ) : ℝ)
  have lo := side_risk hw h hr D L issued (fun o ho => (ok o ho).1)
  have hi := side_risk hw (reflected h) hr D (fun o => D o - H o) issued (fun o ho => (ok o ho).2)
  apply le_trans (finite_cover w hw _ bad ?_)
  · rw [Fintype.sum_bool, two_mul]
    exact add_le_add hi lo
  · intro o ho
    by_cases low : (L o : ℝ) ≤ D o * p
    · refine ⟨true,ho.1,?_⟩
      have high : (H o : ℝ) < D o * p := lt_of_not_ge (fun h' => ho.2 ⟨low,h'⟩)
      rw [Int.cast_sub]
      linarith only [high]
    · exact ⟨false,ho.1,lt_of_not_ge low⟩

/-- One calibrated response entry or one measured probability. -/
abbrev Coord (m d : ℕ) := (Fin m × Fin d) ⊕ Fin m

variable {m d : ℕ}

noncomputable def truth (R : Table m d ℝ) (x : Fin d → ℝ) : Coord m d → ℝ
  | .inl (i,j) => R i j
  | .inr i => ∑ j, R i j * x j

def lower (b : Box m d) : Coord m d → ℤ
  | .inl (i,j) => b.lo i j
  | .inr i => b.left i

def upper (b : Box m d) : Coord m d → ℤ
  | .inl (i,j) => b.hi i j
  | .inr i => b.right i

/-- Unconditional risk for fixed binomial marginals and predetermined error budgets.
    The data may influence which certificates are issued and how far boxes are widened. -/
theorem fixed_design (hw : ∀ o, 0 ≤ w o)
    (c : Ω → Certificate m d) (R : Table m d ℝ) (x : Fin d → ℝ)
    (state : ∀ j, 0 ≤ x j) (total : ∑ j, x j = 1)
    (response : ∀ i j, 0 ≤ R i j) (stochastic : ∀ j, ∑ i, R i j = 1)
    (u v : ℤ) (hv : 0 < v) (issued : Ω → Prop)
    (valid : ∀ o, issued o → (c o).Valid)
    (count : Coord m d → Ω → ℕ) (size num den : Coord m d → ℕ)
    (law : ∀ i, Marginal w (count i) (size i) (truth R x i))
    (rates : ∀ i, num i < den i)
    (checked : ∀ i o, issued o → Checks (size i) (count i o) (num i) (den i)
      (c o).box.grid (lower (c o).box i) (upper (c o).box i))
    (α : ℝ) (limit : ∑ i, 2 * budget (num i) (den i) ≤ α) :
    weight w (fun o => issued o ∧
      ¬ Certificate.Consistent ((c o).decideAt u v) (x (c o).box.target) ((u : ℝ) / v)) ≤ α := by
  let bad (i : Coord m d) (o : Ω) := issued o ∧
    ¬ Inside (c o).box.grid (lower (c o).box i) (upper (c o).box i) (truth R x i)
  apply false_decision_bound w hw c R x u v hv issued valid bad _ _ _ _ limit
  · intro o ho good
    have inside (i : Coord m d) : Inside (c o).box.grid (lower (c o).box i)
        (upper (c o).box i) (truth R x i) := by
      by_contra no
      exact good i ⟨ho,no⟩
    exact ⟨state,total,response,stochastic,fun i j => inside (.inl (i,j)),fun i => inside (.inr i)⟩
  · intro i
    exact both_sides hw (law i) (rates i) (fun o => (c o).box.grid)
      (fun o => lower (c o).box i) (fun o => upper (c o).box i) issued (checked i)

/-- Equal allocation to all 2*(m*d+m) tails exhausts the total allowance. -/
theorem uniform_budget (m d u v : ℕ) (hm : 0 < m) (hv : 0 < v) :
    (∑ _ : Coord m d, 2 * budget u (v * (2 * (m*d + m)))) = budget u v := by
  rw [sum_const, card_univ, nsmul_eq_mul]
  simp only [Coord, Fintype.card_sum, Fintype.card_prod, Fintype.card_fin, budget]
  push_cast
  have hc : 0 < (m : ℝ) * d + m := by positivity
  have hden : 0 < (v : ℝ) * (2 * (m * (d : ℝ) + m)) := by positivity
  rw [← mul_div_assoc, ← mul_div_assoc, div_eq_div_iff hden.ne' (by positivity)]
  ring

end Axiom.Binomial
