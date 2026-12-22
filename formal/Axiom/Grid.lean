module

public import Axiom.BinomialLaw
@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial
open Finset

variable {n k a b num den S : ℕ}

theorem full_tail (n a b : ℕ) : tail n a b 0 = (a+b)^n := by
  rw [tail_block (Nat.zero_le n), Nat.sub_zero, total_mass]

theorem empty_tail (b : ℕ) (hk : 1 ≤ k) (hn : k ≤ n) : tail n 0 b k = 0 := by
  rw [tail_block hn]
  apply sum_eq_zero
  intro r _
  simp [select, allHits, mass, zero_pow (show k+r ≠ 0 by omega)]

theorem certain_tail (a : ℕ) (hk : 1 ≤ k) (hn : k ≤ n) : tail n a 0 k = a^n := by
  have h := complement (a := a) (b := 0) hk hn
  rw [empty_tail a (by omega) (by omega), add_zero, add_zero] at h
  exact h

/-- Includes the 0-success endpoint convention. A budget below one is required. -/
theorem check_iff (cut : ℕ) (hd : 0 < a+b) (hr : num < den) (hs : 0 < S) (hn : k ≤ n) :
    check n a b k num den S cut = true ↔
      a = 0 ∨ tail n a b k * den ≤ (a+b)^n * num := by
  by_cases ha : a = 0
  · simp [ha, check]
  have big := Nat.mul_lt_mul_of_pos_left hr (pow_pos hd n)
  rw [or_iff_right ha]
  by_cases hk : k = 0
  · subst k
    rw [full_tail]
    simp [check, ha, not_le.mpr big]
  by_cases hb : b = 0
  · subst b
    rw [certain_tail a (by omega) hn]
    rw [Nat.add_zero] at big ⊢
    simp [check, ha, not_le.mpr big]
  exact interior num den cut hs (by omega) (by omega) (by omega) hn

theorem grid_iff (cut : ℕ) (hd : 0 < a+b) (hr : num < den) (hs : 0 < S) (hn : k ≤ n) :
    check n a b k num den S cut = true ↔
      a = 0 ∨ prob n k ((a : ℝ)/(a+b)) ≤ (num : ℝ)/den := by
  rw [check_iff cut hd hr hs hn]
  have d : 0 < (a : ℝ)+b := by exact_mod_cast hd
  have r : 0 < (den : ℝ) := by exact_mod_cast (show 0 < den by omega)
  apply or_congr_right
  rw [le_div_iff₀ r, ← mul_le_mul_iff_left₀ (pow_pos d n),
    mul_right_comm _ (den : ℝ), scale_prob n k hd, mul_comm (num : ℝ)]
  exact_mod_cast Iff.rfl

/-- Exact contract of the portable test, including the boundary at zero observations of success. -/
theorem portable_iff (hd : 0 < a+b) (hr : num < den) (hn : k ≤ n) :
    check n a b k num den (2^112) (2^24) = true ↔
      if k = 0 then a = 0 else tail n a b k * den ≤ (a+b)^n * num := by
  rw [check_iff _ hd hr (by positivity) hn]
  split
  · rename_i h
    subst k
    rw [full_tail, or_iff_left (not_le.mpr (Nat.mul_lt_mul_of_pos_left hr (pow_pos hd n)))]
  · exact or_iff_right_of_imp (by
      intro h
      subst a
      rw [empty_tail b (by omega) hn, zero_mul]
      exact Nat.zero_le _)

end Axiom.Binomial
