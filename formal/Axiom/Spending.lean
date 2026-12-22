module

public import Axiom.Coverage
public import Mathlib.Data.Fintype.Option

@[expose] public section
set_option autoImplicit false
namespace Axiom.Adaptive
open Finset

/-- None is the main sample. Each prepared state has a calibration stream. -/
abbrev Stream (d : ℕ) := Option (Fin d)

inductive Action where
  | stop | refine | measure | calibrate
  deriving DecidableEq, Repr

/-- True denotes the measurement design. False denotes the calibration design. -/
def extend {d : ℕ} (b : Bool) (s : Stream d) : Bool :=
  match s with
  | none => b
  | some _ => !b

def charge {d : ℕ} (a : Action) (s : Stream d) : Bool :=
  match a with
  | .measure => true
  | .calibrate => false
  | .stop | .refine => s.isSome

theorem baseline_charge {d : ℕ} (s : Stream d) :
    extend (charge .stop s) s = false ∧ extend (charge .refine s) s = false := by
  cases s <;> exact ⟨rfl,rfl⟩

/-- Compare fixed investments after clearing any common price denominator. -/
def ticks (weighted : Bool) (main cal : ℕ) : ℕ :=
  if weighted ∧ 2 * min main cal ≤ max main cal then
    if main < cal then 49 else 1
  else 25

theorem ticks_bounds (weighted : Bool) (main cal : ℕ) :
    0 < ticks weighted main cal ∧ ticks weighted main cal < 50 := by
  unfold ticks
  split_ifs <;> decide

noncomputable def split (α : ℝ) (t : ℕ) (b : Bool) :=
  if b then α * (t : ℝ) / 50 else α * (50 - (t : ℝ)) / 50

theorem split_sum (α : ℝ) (t : ℕ) : split α t true + split α t false = α := by
  simp only [split, Bool.false_eq_true, ↓reduceIte]
  ring

theorem split_nonneg {α : ℝ} {t : ℕ} (ha : 0 ≤ α) (ht : t ≤ 50) (b : Bool) :
    0 ≤ split α t b := by
  have h : (t : ℝ) ≤ 50 := by exact_mod_cast ht
  unfold split
  split
  · positivity
  · exact div_nonneg (mul_nonneg ha (sub_nonneg.mpr h)) (by positivity)

noncomputable def level (β : Bool → ℝ) (a : Action) : ℝ :=
  match a with
  | .measure => β true
  | .calibrate => β false
  | .stop | .refine => min (β true) (β false)

theorem level_le {d : ℕ} (β : Bool → ℝ) (a : Action) (s : Stream d) :
    level β a ≤ β (charge a s) := by
  cases a <;> cases s <;> first | exact le_rfl | exact min_le_left _ _ | exact min_le_right _ _

variable {m d : ℕ}

noncomputable def share (priority : Bool) (z i : Fin m) : ℝ :=
  if priority then
    if i = z then 3/4 else 1 / (4 * ((m : ℝ) - 1))
  else 1 / m

theorem share_nonneg (hm : 2 ≤ m) (priority : Bool) (z i : Fin m) :
    0 ≤ share priority z i := by
  have h : 1 < (m : ℝ) := by exact_mod_cast (by omega : 1 < m)
  have h' := sub_pos.mpr h
  unfold share
  split_ifs <;> positivity

theorem share_sum (hm : 2 ≤ m) (priority : Bool) (z : Fin m) :
    ∑ i, share priority z i = 1 := by
  have h : 1 < (m : ℝ) := by exact_mod_cast (by omega : 1 < m)
  cases priority with
  | false =>
    simp only [share, Bool.false_eq_true, ↓reduceIte, sum_const, card_univ, Fintype.card_fin,
      nsmul_eq_mul]
    rw [← mul_div_assoc, mul_one, div_self (by linarith)]
  | true =>
    let c : ℝ := 1 / (4 * ((m : ℝ) - 1))
    have eq (i : Fin m) : share true z i = c + if i = z then 3/4 - c else 0 := by
      by_cases hi : i = z <;> simp [share,hi,c]
    simp only [eq, sum_add_distrib, sum_const, card_univ, Fintype.card_fin, nsmul_eq_mul,
      sum_ite_eq', mem_univ, ↓reduceIte]
    have e : ((m : ℝ)-1) * c = 1/4 := by
      unfold c
      rw [← mul_div_assoc, mul_one, div_eq_div_iff (by positivity) (by positivity)]
      ring
    linarith only [e]

noncomputable def perTail (d : ℕ) (β : ℝ) (priority : Bool) (z i : Fin m) :=
  β / (2 * ((d : ℝ) + 1)) * share priority z i

theorem perTail_le (hm : 2 ≤ m) (β : Bool → ℝ) (a : Action) (s : Stream d)
    (priority : Bool) (z i : Fin m) :
    perTail d (level β a) priority z i ≤ perTail d (β (charge a s)) priority z i := by
  exact mul_le_mul_of_nonneg_right
    (div_le_div_of_nonneg_right (level_le β a s) (by positivity)) (share_nonneg hm priority z i)

theorem stream_budget (hm : 2 ≤ m) (d : ℕ) (β : ℝ) (priority : Bool) (z : Fin m) :
    ∑ i, 2 * perTail d β priority z i = β / ((d : ℝ)+1) := by
  unfold perTail
  rw [← mul_sum, ← mul_sum, share_sum hm, mul_one, ← mul_div_assoc,
    div_eq_div_iff (by positivity) (by positivity)]
  ring

theorem branch_budget (d : ℕ) (β : ℝ) :
    (∑ _ : Stream d, β / ((d : ℝ)+1)) = β := by
  simp only [Stream, sum_const, card_univ, Fintype.card_option, Fintype.card_fin, nsmul_eq_mul,
    Nat.cast_add, Nat.cast_one]
  rw [mul_comm, div_mul_cancel₀ _ (by positivity)]

end Axiom.Adaptive
