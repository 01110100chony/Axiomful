module

public import Axiom.TemporalRisk

/- Locked controls in the phase-up example. Each independent cycle has Q ~ Bin(8,11/20)
   and score Q - 4. An inverse product bounds the chance of avoiding a false answer. -/
@[expose] public section
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 1800000
namespace Axiom.Temporal.Phase
open Finset Axiom.Generator
open scoped Classical

abbrev Count := Fin 9
abbrev Cycles := Fin 512

def num (k : Count) : ℕ := Nat.choose 8 k.val * 11^k.val * 9^(8-k.val)
def invNum (k : Count) : ℕ := num k * 16 * (21162960 / (12+k.val))

noncomputable def mass (k : Count) : ℝ := (num k : ℝ) / 20^8
noncomputable def reciprocal (k : Count) : ℝ := 16/(12+(k.val : ℝ))
noncomputable def scores (_ : Cycles) (k : Count) : ℝ := (k.val : ℝ) - 4

theorem total_num : ∑ k, num k = 20^8 := by decide +kernel
theorem inv_total : ∑ k, invNum k = 532555784187051744 := by decide +kernel

theorem inverse_step (k : Count) :
    mass k * reciprocal k = (invNum k : ℝ)/(20^8*21162960) := by
  have exactDiv : ∀ j : Count, invNum j * (12+j.val) = num j * 16 * 21162960 := by
    decide +kernel
  have he : (invNum k : ℝ) * (12+(k.val : ℝ)) = num k * 16 * (21162960:ℝ) := by
    exact_mod_cast exactDiv k
  unfold mass reciprocal
  rw [div_mul_div_comm, div_eq_div_iff (by positivity) (by positivity)]
  linarith only [he]

theorem mass_one : ∑ k, mass k = 1 := by
  unfold mass
  rw [← sum_div, ← Nat.cast_sum, total_num]
  norm_num

theorem inverse_mean : mean mass reciprocal ≤ 98299/100000 := by
  unfold mean
  simp_rw [inverse_step]
  rw [← sum_div, ← Nat.cast_sum, inv_total]
  norm_num

theorem inverse_decay : 20 * mean mass reciprocal ^ 512 < 31/10000 := by
  have nonneg : 0 ≤ mean mass reciprocal := by
    unfold mean mass reciprocal
    apply sum_nonneg
    intro k _
    positivity
  have a : mean mass reciprocal ^ 32 ≤ 57753/100000 := by
    apply le_trans (pow_le_pow_left₀ nonneg inverse_mean 32)
    norm_num
  rw [show 512 = 32 * 16 by decide, pow_mul]
  have b := pow_le_pow_left₀ (by positivity) a 16
  linarith only [b]

noncomputable def law := product (fun _ : Cycles => mass)
noncomputable def invWealth := product (fun _ : Cycles => reciprocal)

theorem inverse_one (z : Cycles → Count) : wealth scores true z * invWealth z = 1 := by
  unfold wealth invWealth product
  rw [← prod_mul_distrib]
  apply prod_eq_one
  intro i _
  simp only [factor, scores, reciprocal, ↓reduceIte]
  rw [show 16+((z i).val - 4 : ℝ) = 12+(z i).val by ring]
  rw [div_mul_div_comm]
  exact div_eq_of_eq_mul (by positivity) (by ring)

/-- A rigorous lower bound on the probability of a wrong report at x = 1/2. -/
theorem locked_failure :
    9969/10000 < weight law (fun z => ¬ Certificate.Consistent (Temporal.decide scores z)
      (1/2) (1/2)) := by
  have hw : ∀ z, 0 ≤ law z := product_nonneg (fun _ k => by unfold mass; positivity)
  have hv : ∀ z, 0 ≤ invWealth z := product_nonneg (fun _ k => by unfold reciprocal; positivity)
  have norm : ∑ z, law z = 1 := product_total (fun _ => mass_one)
  have small : 20 * mean law invWealth < 31/10000 := by
    unfold law invWealth
    rw [expectation_product, prod_const, card_univ, Fintype.card_fin]
    exact inverse_decay
  have cover : 1 ≤ weight law (fun z => ¬ Certificate.Consistent (Temporal.decide scores z)
      (1/2) (1/2)) + 20 * mean law invWealth := by
    unfold weight mean
    rw [mul_sum, ← sum_add_distrib, ← norm]
    apply sum_le_sum
    intro z _
    split
    · exact le_add_of_nonneg_right (mul_nonneg (by norm_num) (mul_nonneg (hw z) (hv z)))
    · rename_i good
      have bound : wealth scores true z ≤ 20 := by
        by_contra no
        apply good
        unfold Temporal.decide
        rw [ite_eq_left (lt_of_not_ge no).le]
        exact lt_irrefl _
      have le : 1 ≤ 20 * invWealth z := by
        exact (inverse_one z).symm.le.trans (mul_le_mul_of_nonneg_right bound (hv z))
      linarith only [mul_le_mul_of_nonneg_left le (hw z)]
  linarith only [small,cover]

end Axiom.Temporal.Phase
