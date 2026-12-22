module

public import Axiom.SequentialInteger
public import Axiom.PhaseBound

/- An instrument that treats unknowns differently can imitate a different source.
   At x = 1/2 the score is Bin(8,11/20) minus four. -/
@[expose] public section
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 1800000
namespace Axiom.Sequential.Anticipation
open Finset Axiom.Temporal
open scoped Classical

abbrev K := Phase.Count
noncomputable def p (_ : List K) := Phase.mass
noncomputable def s (_ : List K) (k : K) : ℝ := (k.val : ℝ) - 4
noncomputable def inv (h : List K) := (capital s true h)⁻¹
noncomputable def down (h : List K) := (capital s false h / 20)^4
noncomputable def mu := mean Phase.mass Phase.reciprocal
def bad (h : List K) := ¬ Certificate.Consistent (verdict (first s h)) (1/2) (1/2)

theorem kernel : Kernel p := by
  refine ⟨?_, fun _ => Phase.mass_one⟩
  intro h k
  unfold p Phase.mass
  positivity

theorem inv_pos (h : List K) : 0 < capital s true h := by
  induction h with
  | nil => simp [capital]
  | cons z h ih =>
    rw [capital]
    apply mul_pos ih
    simp only [factor, s, ↓reduceIte]
    linarith only [Nat.cast_nonneg (α := ℝ) z.val]

theorem mu_nonneg : 0 ≤ mu := by
  unfold mu mean Phase.mass Phase.reciprocal
  apply sum_nonneg
  intro z _
  positivity

theorem inv_step (h : List K) (z : K) :
    inv (z :: h) = inv h * Phase.reciprocal z := by
  simp only [inv, capital, factor, s, Phase.reciprocal, ↓reduceIte, mul_inv, inv_div]
  rw [show 16 + ((z.val : ℝ)-4) = 12+z.val by ring]

theorem fourth_moment :
    (∑ z, Phase.mass z * (factor false (s [] z))^4) ≤ 1 := by
  let num := fun k : K => Phase.num k * (20-k.val)^4
  have count : ∑ k, num k ≤ 20^8 * 16^4 := by decide +kernel
  have term : ∀ k : K, Phase.mass k * (factor false (s [] k))^4 =
      (num k : ℝ) / (20^8 * 16^4) := by
    intro k
    have bound : k.val ≤ 20 := by omega
    simp only [Phase.mass, factor, s, Bool.false_eq_true, ↓reduceIte, num, Nat.cast_mul,
      Nat.cast_pow, Nat.cast_sub bound, Nat.cast_ofNat, div_pow, div_mul_div_comm]
    rw [show 16 + -((k.val : ℝ)-4) = 20-k.val by ring]
  simp_rw [term]
  rw [← sum_div, ← Nat.cast_sum, div_le_iff₀ (by positivity), one_mul]
  exact_mod_cast count

theorem down_step (h : List K) : (∑ z, p h z * down (z :: h)) ≤ down h := by
  refine le_trans (b := down h * (∑ z, Phase.mass z * (factor false (s [] z))^4)) ?_ ?_
  · rw [mul_sum]
    apply le_of_eq
    apply sum_congr rfl
    intro z _
    unfold down p
    rw [capital]
    unfold s
    ring
  · exact mul_le_of_le_one_right (by unfold down; positivity) fourth_moment

theorem no_hit {h : List K} (e : first s h = none) : capital s true h < 20 := by
  cases h with
  | nil => norm_num [capital]
  | cons z h =>
    rw [first] at e
    split at e
    · contradiction
    · split at e
      · contradiction
      · exact lt_of_not_ge (by assumption)

theorem nonneg (n : ℕ) (h : List K) : 0 ≤ mass p bad n h := by
  induction n generalizing h with
  | zero =>
    rw [mass]
    split <;> norm_num
  | succ n ih =>
    rw [mass]
    exact sum_nonneg fun z _ => mul_nonneg (kernel.pos h z) (ih _)

theorem cover (n : ℕ) (h : List K)
    (live : ∀ t, first s h = some (t,false) → 20 ≤ capital s false h) :
    1 ≤ mass p bad n h + 20 * inv h * mu^n + down h := by
  induction n generalizing h with
  | zero =>
    have iv : 0 ≤ inv h := inv_nonneg.mpr (inv_pos h).le
    have dn : 0 ≤ down h := by unfold down; positivity
    rw [mass, pow_zero, mul_one]
    by_cases e : bad h
    · rw [ite_eq_left e]
      linarith only [iv,dn]
    rw [ite_eq_right e]
    cases a : first s h with
    | none =>
      have b : 1 ≤ 20 * inv h := by
        rw [inv, ← div_eq_mul_inv, one_le_div (inv_pos h)]
        exact (no_hit a).le
      linarith only [b,dn]
    | some y =>
      obtain ⟨t, d⟩ := y
      cases d
      · have b : 1 ≤ down h := one_le_pow₀ (by linarith only [live t a] :
            (1:ℝ) ≤ capital s false h / 20)
        linarith only [iv,b]
      · exact (e (by unfold bad; rw [a]; exact lt_irrefl _)).elim
  | succ n ih =>
    by_cases crossed : 20 ≤ capital s false h
    · have b : 1 ≤ down h := one_le_pow₀ (by linarith only [crossed] :
          (1:ℝ) ≤ capital s false h / 20)
      have nn := nonneg (n+1) h
      have iv : 0 ≤ inv h := inv_nonneg.mpr (inv_pos h).le
      have m := mu_nonneg
      exact le_add_of_nonneg_of_le (by positivity) b
    have child (z : K) : ∀ t, first s (z::h) = some (t,false) → 20 ≤ capital s false (z::h) := by
      intro t a
      rw [first] at a
      split at a
      next y old => exact (crossed (live t (old.trans a))).elim
      next =>
        split at a
        · simp at a
        · split at a
          · assumption
          · contradiction
    have step (z : K) : 1 ≤ mass p bad n (z::h) + 20 * inv (z::h) * mu^n + down (z::h) := by
      exact ih (z::h) (child z)
    have sum := sum_le_sum (s := univ) (fun z _ => mul_le_mul_of_nonneg_left (step z) (kernel.pos h z))
    simp only [mul_one, kernel.norm, mul_add, sum_add_distrib] at sum
    have identity : (∑ z, p h z * (20 * inv (z :: h) * mu^n)) = 20 * inv h * mu^(n+1) := by
      rw [pow_succ, ← mul_assoc]
      conv => rhs; arg 2; unfold mu mean
      rw [mul_sum]
      apply sum_congr rfl
      intro z _
      rw [inv_step]
      unfold p
      ring
    rw [identity] at sum
    rw [mass]
    exact sum.trans (add_le_add le_rfl (down_step h))

/-- Exposing the current roles breaks the guarantee even with randomized positions. -/
theorem anticipating_failure : 9969/10000 < mass p bad 512 [] := by
  have a : mu ^ 32 ≤ 57753/100000 := by
    apply le_trans (pow_le_pow_left₀ mu_nonneg Phase.inverse_mean 32)
    norm_num
  have b := pow_le_pow_left₀ (by have := mu_nonneg; positivity) a 16
  rw [← pow_mul, show 32*16 = 512 by decide] at b
  have c := cover 512 [] (by simp [first])
  simp only [inv, capital, inv_one, mul_one, down] at c
  linarith only [c, b]

end Axiom.Sequential.Anticipation
