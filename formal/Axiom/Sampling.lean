module

public import Axiom.Grid

@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial
open Finset
open scoped Classical

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {K : Ω → ℕ} {n : ℕ} {p : ℝ}

structure Marginal (w : Ω → ℝ) (K : Ω → ℕ) (n : ℕ) (p : ℝ) : Prop where
  unit : 0 ≤ p ∧ p ≤ 1
  support : ∀ o, K o ≤ n
  law : ∀ j, j ≤ n → weight w (fun o => K o = j) = pmf n j p

theorem reflected (h : Marginal w K n p) :
    Marginal w (fun o => n - K o) n (1-p) := by
  refine ⟨⟨sub_nonneg.mpr h.unit.2, sub_le_self _ h.unit.1⟩, fun o => Nat.sub_le _ _, ?_⟩
  intro j hj
  have evt : (fun o => n - K o = j) = (fun o => K o = n - j) := by
    funext o
    have := h.support o
    exact propext (by omega)
  rw [evt, h.law _ (Nat.sub_le _ _)]
  unfold pmf
  rw [Nat.choose_symm hj, Nat.sub_sub_self hj, sub_sub_cancel]
  ring

theorem marginal_tail (h : Marginal w K n p) (k : ℕ) :
    weight w (fun o => k ≤ K o) = prob n k p := by
  unfold prob
  have eq : ∀ j ∈ range (n+1), (if k ≤ j then pmf n j p else 0) =
      ∑ o, if K o = j then (if k ≤ K o then w o else 0) else 0 := by
    intro j hj
    rw [← h.law _ (Nat.le_of_lt_succ (mem_range.mp hj)), weight]
    split
    · rename_i hk
      apply sum_congr rfl
      intro o _
      by_cases e : K o = j <;> simp_all only [↓reduceIte]
    · rename_i hk
      symm
      apply sum_eq_zero
      intro o _
      by_cases e : K o = j <;> simp_all only [↓reduceIte]
  rw [sum_congr rfl eq, sum_comm]
  apply sum_congr rfl
  intro o _
  simp [mem_range.mpr (Nat.lt_succ_of_le (h.support o))]

noncomputable def budget (num den : ℕ) := (num : ℝ) / den

/-- Represent the signed grid values in the certificate by natural counts. -/
def Endpoint (n k num den : ℕ) (D L : ℤ) : Prop :=
  ∃ a b : ℕ, D = ((a + b : ℕ) : ℤ) ∧ L = (a : ℤ) ∧ 0 < a+b ∧
    check n a b k num den (2^112) (2^24) = true

theorem endpoint_failure {D L : ℤ} {k num den : ℕ} (h : Endpoint n k num den D L)
    (hr : num < den) (hn : k ≤ n) (hp : 0 ≤ p) (bad : (D : ℝ) * p < (L : ℝ)) :
    prob n k p ≤ budget num den := by
  obtain ⟨a,b,rfl,rfl,hd,hc⟩ := h
  push_cast at bad
  have d : 0 < (a : ℝ)+b := by exact_mod_cast hd
  have le : p ≤ (a : ℝ)/(a+b) := (le_div_iff₀ d).mpr (by rw [mul_comm]; exact bad.le)
  have hu : (a : ℝ)/(a+b) ≤ 1 := (div_le_iff₀ d).mpr (by simp)
  rcases (grid_iff _ hd hr (by positivity : 0 < (2:ℕ)^112) hn).mp hc with hz | ht
  · subst a
    have nn := mul_nonneg d.le hp
    rw [Nat.cast_zero] at bad nn
    exact False.elim ((not_lt.mpr nn) bad)
  · exact (prob_mono n k hp le hu).trans ht

theorem side_risk {num den : ℕ} (hw : ∀ o, 0 ≤ w o) (h : Marginal w K n p)
    (hr : num < den) (D L : Ω → ℤ) (issued : Ω → Prop)
    (ok : ∀ o, issued o → Endpoint n (K o) num den (D o) (L o)) :
    weight w (fun o => issued o ∧ (D o : ℝ) * p < (L o : ℝ)) ≤ budget num den := by
  apply tail_inversion w hw K _ _ (by unfold budget; positivity)
  intro o ho
  rw [marginal_tail h]
  exact endpoint_failure (ok o ho.1) hr (h.support o) h.unit.1 ho.2

end Axiom.Binomial
