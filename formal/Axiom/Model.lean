module

public import Mathlib.Basic.Real.Basic
public import Mathlib.Algebra.BigOperators.Fin
public import Mathlib.Algebra.Order.BigOperators.Group.Finset
public import Mathlib.Tactic.Linarith
public import Mathlib.Tactic.Ring
public import Mathlib.Tactic.Positivity
public import Mathlib.Algebra.BigOperators.Field
public import Mathlib.Data.Nat.Find

/- Homogeneous coordinates. No numerical solver and no floating point operations. -/
@[expose] public section
set_option autoImplicit false

namespace Axiom
open Finset
variable {m n : ℕ}

abbrev Table (m n : ℕ) (α : Type) := Fin m → Fin n → α

structure Box (m n : ℕ) where
  grid : ℤ
  target : Fin n
  lo : Table m n ℤ
  hi : Table m n ℤ
  left : Fin m → ℤ
  right : Fin m → ℤ

noncomputable def col (z : Table m n ℝ) (j : Fin n) := ∑ i, z i j
noncomputable def row (z : Table m n ℝ) (i : Fin m) := ∑ j, z i j
noncomputable def mass (z : Table m n ℝ) := ∑ j, col z j

structure Feasible (b : Box m n) (z : Table m n ℝ) : Prop where
  nonneg : ∀ i j, 0 ≤ z i j
  positive : 0 < mass z
  response : ∀ i j, (b.lo i j : ℝ) * col z j ≤ b.grid * z i j ∧
    (b.grid : ℝ) * z i j ≤ b.hi i j * col z j
  measured : ∀ i, (b.left i : ℝ) * mass z ≤ b.grid * row z i ∧
    (b.grid : ℝ) * row z i ≤ b.right i * mass z

/-- The physical premise includes simultaneous coverage of the true parameters. -/
structure Covered (b : Box m n) (R : Table m n ℝ) (x : Fin n → ℝ) : Prop where
  state : ∀ j, 0 ≤ x j
  total : ∑ j, x j = 1
  nonneg : ∀ i j, 0 ≤ R i j
  stochastic : ∀ j, ∑ i, R i j = 1
  response : ∀ i j, (b.lo i j : ℝ) ≤ b.grid * R i j ∧
    (b.grid : ℝ) * R i j ≤ b.hi i j
  measured : ∀ i, (b.left i : ℝ) ≤ b.grid * ∑ j, R i j * x j ∧
    (b.grid : ℝ) * ∑ j, R i j * x j ≤ b.right i

noncomputable def joint (R : Table m n ℝ) (x : Fin n → ℝ) : Table m n ℝ :=
  fun i j => R i j * x j

variable {b : Box m n} {R : Table m n ℝ} {x : Fin n → ℝ}

theorem Covered.column (h : Covered b R x) (j : Fin n) : col (joint R x) j = x j := by
  simp only [col, joint, ← sum_mul, h.stochastic, one_mul]

theorem Covered.unit (h : Covered b R x) : mass (joint R x) = 1 := by
  simp only [mass, h.column, h.total]

theorem Covered.lift (h : Covered b R x) : Feasible b (joint R x) := by
  refine ⟨fun i j => mul_nonneg (h.nonneg i j) (h.state j), ?_, ?_, ?_⟩
  · rw [h.unit]
    exact zero_lt_one
  · intro i j
    rw [h.column]
    simp only [joint, ← mul_assoc]
    exact ⟨mul_le_mul_of_nonneg_right (h.response i j).1 (h.state j),
      mul_le_mul_of_nonneg_right (h.response i j).2 (h.state j)⟩
  · intro i
    rw [h.unit, mul_one, mul_one]
    exact h.measured i

def isum {k : ℕ} (f : Fin k → ℤ) : ℤ := (List.ofFn f).sum

@[simp] theorem cast_isum {k : ℕ} (f : Fin k → ℤ) :
    (isum f : ℝ) = ∑ i, (f i : ℝ) := by
  simp [isum, Fin.sum_ofFn]

def total (w : Table m n ℤ) := isum fun j => isum fun i => w i j

noncomputable def realTable (w : Table m n ℤ) : Table m n ℝ := fun i j => w i j

abbrev WitnessOK (b : Box m n) (w : Table m n ℤ) : Prop :=
  (∀ i j, 0 ≤ w i j) ∧ 0 < total w ∧
  (∀ i j, b.lo i j * isum (fun k => w k j) ≤ b.grid * w i j ∧
    b.grid * w i j ≤ b.hi i j * isum (fun k => w k j)) ∧
  (∀ i, b.left i * total w ≤ b.grid * isum (w i) ∧
    b.grid * isum (w i) ≤ b.right i * total w)

theorem witness_sound {w : Table m n ℤ} (h : WitnessOK b w) :
    Feasible b (realTable w) := by
  have hm : (total w : ℝ) = mass (realTable w) := by
    simp only [total, cast_isum, mass, col, realTable]
  refine ⟨fun i j => Int.cast_nonneg (h.1 i j), ?_, ?_, ?_⟩
  · rw [← hm]
    exact Int.cast_pos.mpr h.2.1
  · intro i j
    obtain ⟨l,u⟩ := h.2.2.1 i j
    simpa only [Int.cast_mul, cast_isum, col, realTable] using
      And.intro (Int.cast_le (R := ℝ) |>.mpr l) (Int.cast_le (R := ℝ) |>.mpr u)
  · intro i
    obtain ⟨l,u⟩ := h.2.2.2 i
    simpa only [Int.cast_mul, cast_isum, hm, row, realTable] using
      And.intro (Int.cast_le (R := ℝ) |>.mpr l) (Int.cast_le (R := ℝ) |>.mpr u)

end Axiom
