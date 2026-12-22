module

public import Axiom.Spending

/- Integer representation of the per-tail allowances for cross-language checks. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Adaptive
open Axiom.Binomial

def units (t : ℕ) (a : Action) : ℕ :=
  match a with
  | .measure => t
  | .calibrate => 50 - t
  | .stop | .refine => min t (50-t)

def allocation (m d u v t : ℕ) (a : Action) (priority top : Bool) : ℕ × ℕ :=
  let n := u * units t a
  let den := v * 50 * (2 * (d+1))
  if priority then
    if top then (n * 3, den * 4) else (n, den * (4 * (m-1)))
  else (n, den * m)

theorem initial_units (α : ℝ) (ha : 0 ≤ α) {t : ℕ} (ht : t ≤ 50) :
    min (split α t true) (split α t false) = α * (min t (50-t) : ℕ) / 50 := by
  simp only [split, Bool.false_eq_true, ↓reduceIte]
  rcases le_total t (50-t) with h | h
  · rw [min_eq_left h, min_eq_left]
    have e : (t : ℝ) ≤ ((50 - t : ℕ) : ℝ) := by exact_mod_cast h
    rw [Nat.cast_sub ht, Nat.cast_ofNat] at e
    exact div_le_div_of_nonneg_right (mul_le_mul_of_nonneg_left e ha) (by positivity)
  · rw [min_eq_right h, Nat.cast_sub ht, Nat.cast_ofNat, min_eq_right]
    have e : ((50 - t : ℕ) : ℝ) ≤ t := by exact_mod_cast h
    rw [Nat.cast_sub ht, Nat.cast_ofNat] at e
    exact div_le_div_of_nonneg_right (mul_le_mul_of_nonneg_left e ha) (by positivity)

theorem units_level (u v : ℕ) {t : ℕ} (ht : t ≤ 50) (a : Action) :
    level (split (budget u v) t) a = budget (u * units t a) (v * 50) := by
  have h : level (split (budget u v) t) a = budget u v * (units t a : ℝ) / 50 := by
    cases a with
    | stop | refine => exact initial_units _ (by unfold budget; positivity) ht
    | measure => rfl
    | calibrate => simp [level, split, units, Nat.cast_sub ht]
  rw [h]
  unfold budget
  push_cast
  rw [div_mul_eq_mul_div, div_div]

theorem allocation_eq {m : ℕ} (hm : 2 ≤ m) (d u v : ℕ) {t : ℕ} (ht : t ≤ 50)
    (a : Action) (priority : Bool) (z i : Fin m) :
    let pair := allocation m d u v t a priority (decide (i=z))
    budget pair.1 pair.2 = perTail d (level (split (budget u v) t) a) priority z i := by
  rw [units_level u v ht]
  have hn : 1 ≤ m := by omega
  simp only [allocation, perTail, share, budget, decide_eq_true_eq]
  split_ifs <;> simp only [Nat.cast_sub hn, Nat.cast_mul, Nat.cast_add, Nat.cast_ofNat,
    Nat.cast_one, div_div, div_mul_div_comm, mul_one]

end Axiom.Adaptive
