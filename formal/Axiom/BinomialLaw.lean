module

public import Axiom.TailCheck

/- The law on real parameters and the exact conversion at rational endpoints. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial
open Finset

noncomputable def pmf (n j : ℕ) (p : ℝ) :=
  (n.choose j : ℝ) * p ^ j * (1-p) ^ (n-j)

noncomputable def prob (n k : ℕ) (p : ℝ) :=
  ∑ j ∈ range (n+1), if k ≤ j then pmf n j p else 0

variable {n k a b : ℕ} {p q : ℝ}

theorem prob_zero (n : ℕ) (p : ℝ) : prob n 0 p = 1 := by
  have e := add_pow p (1-p) n
  rw [show p + (1-p) = 1 by ring, one_pow] at e
  rw [e]
  simp only [prob, pmf, Nat.zero_le, ↓reduceIte]
  apply sum_congr rfl
  intro j _
  ring

theorem pmf_pascal (p : ℝ) (n j : ℕ) :
    pmf (n+1) (j+1) p = p * pmf n j p + (1-p) * pmf n (j+1) p := by
  unfold pmf
  rw [Nat.choose_succ_succ, Nat.cast_add, Nat.succ_sub_succ_eq_sub]
  by_cases hj : j < n
  · have e : (1-p) ^ (n-j) = (1-p) ^ (n-(j+1)) * (1-p) := by
      rw [← pow_succ, show n - (j+1) + 1 = n-j by omega]
    rw [e, pow_succ]
    ring
  · rw [Nat.choose_eq_zero_of_lt (by omega : n < j+1), Nat.cast_zero, pow_succ]
    ring

theorem prob_pascal (n k : ℕ) (p : ℝ) :
    prob (n+1) (k+1) p = p * prob n k p + (1-p) * prob n (k+1) p := by
  have shift : prob n (k+1) p =
      ∑ j ∈ range (n+1), if k ≤ j then pmf n (j+1) p else 0 := by
    have z : pmf n (n+1) p = 0 := by simp [pmf]
    unfold prob
    rw [sum_range_succ', sum_range_succ (fun j => if k ≤ j then pmf n (j+1) p else 0) n]
    simp [z]
  rw [shift, prob, sum_range_succ', prob, mul_sum, mul_sum, ← sum_add_distrib]
  simp only [Nat.succ_le_succ_iff, show ¬ k+1 ≤ 0 by omega, ↓reduceIte, add_zero]
  apply sum_congr rfl
  intro i _
  split
  · exact pmf_pascal p n i
  · ring

theorem prob_step (n k : ℕ) (hp : 0 ≤ p) (hp' : p ≤ 1) :
    prob n (k+1) p ≤ prob n k p := by
  apply sum_le_sum
  intro j _
  have nn : 0 ≤ pmf n j p :=
    mul_nonneg (mul_nonneg (by positivity) (pow_nonneg hp _)) (pow_nonneg (sub_nonneg.mpr hp') _)
  split_ifs <;> first | exact le_rfl | exact nn | omega

theorem prob_mono (n k : ℕ) (hp : 0 ≤ p) (hpq : p ≤ q) (hq : q ≤ 1) :
    prob n k p ≤ prob n k q := by
  induction n generalizing k with
  | zero =>
    cases k
    · rw [prob_zero, prob_zero]
    · simp [prob]
  | succ n ih =>
    cases k with
    | zero => rw [prob_zero, prob_zero]
    | succ k =>
      rw [prob_pascal, prob_pascal]
      have diff := mul_nonneg (sub_nonneg.mpr hpq)
        (sub_nonneg.mpr (prob_step n k hp (hpq.trans hq)))
      have gain := add_le_add (mul_le_mul_of_nonneg_left (ih k) (hp.trans hpq))
        (mul_le_mul_of_nonneg_left (ih (k+1)) (sub_nonneg.mpr hq))
      linarith only [diff, gain]

theorem scale_pmf (hd : 0 < a + b) {j : ℕ} (hj : j ≤ n) :
    pmf n j ((a : ℝ) / (a+b)) * ((a : ℝ)+b)^n = (mass n a b j : ℝ) := by
  have d : 0 < (a : ℝ) + b := by exact_mod_cast hd
  have h : 1 - (a : ℝ)/(a+b) = b / ((a : ℝ)+b) := by
    apply (eq_div_iff d.ne').mpr
    rw [sub_mul, one_mul, div_mul_cancel₀ _ d.ne']
    ring
  unfold pmf mass
  rw [h, div_pow, div_pow, mul_assoc (n.choose j : ℝ), div_mul_div_comm, ← pow_add, Nat.add_sub_of_le hj,
    mul_assoc, div_mul_cancel₀ _ (pow_pos d n).ne']
  push_cast
  ring

theorem scale_prob (n k : ℕ) (hd : 0 < a+b) :
    prob n k ((a : ℝ)/(a+b)) * ((a : ℝ)+b)^n = (tail n a b k : ℝ) := by
  simp only [prob, sum_mul, tail, block, select, atLeast, zero_add, decide_eq_true_eq,
    Nat.cast_sum]
  apply sum_congr rfl
  intro j hj
  split
  · exact scale_pmf hd (Nat.le_of_lt_succ (mem_range.mp hj))
  · simp
end Axiom.Binomial
