module

public import Axiom.Model

/- The two signs use a common positive integer denominator for all multipliers. -/
@[expose] public section
set_option autoImplicit false

namespace Axiom
open Finset
variable {m n : ℕ}

structure Dual (m n : ℕ) where
  a : Table m n ℤ
  b : Table m n ℤ
  c : Fin m → ℤ
  d : Fin m → ℤ

variable (box : Box m n) (u : Dual m n)

def shift (j : Fin n) :=
  isum fun i => u.a i j * box.lo i j - u.b i j * box.hi i j

def offset := isum fun i => u.c i * box.left i - u.d i * box.right i

def cost (s : ℤ) (j : Fin n) := if j = box.target then s else 0

def coeff (s : ℤ) (i : Fin m) (j : Fin n) :=
  cost box s j + shift box u j + box.grid * (u.b i j - u.a i j) +
    box.grid * (u.d i - u.c i)

abbrev Positive : Prop :=
  (∀ i j, 0 ≤ u.a i j ∧ 0 ≤ u.b i j) ∧ (∀ i, 0 ≤ u.c i ∧ 0 ≤ u.d i)

/-- A claimed lower bound may be weaker than the minimum reduced cost. -/
abbrev DualOK (s k : ℤ) : Prop :=
  Positive u ∧ ∀ i j, k ≤ coeff box u s i j + offset box u

variable {box u} {z : Table m n ℝ}

theorem response_penalty (h : Feasible box z) (p : Positive u) (j : Fin n) :
    (shift box u j : ℝ) * col z j +
      ∑ i, (box.grid : ℝ) * ((u.b i j : ℝ) - u.a i j) * z i j ≤ 0 := by
  rw [shift, cast_isum, sum_mul, ← sum_add_distrib]
  apply sum_nonpos
  intro i _
  have a := mul_le_mul_of_nonneg_left (h.response i j).1
    (Int.cast_nonneg (R := ℝ) (p.1 i j).1)
  have b := mul_le_mul_of_nonneg_left (h.response i j).2
    (Int.cast_nonneg (R := ℝ) (p.1 i j).2)
  push_cast
  linarith only [a,b]

theorem measured_penalty (h : Feasible box z) (p : Positive u) :
    (offset box u : ℝ) * mass z +
      ∑ j, ∑ i, (box.grid : ℝ) * ((u.d i : ℝ) - u.c i) * z i j ≤ 0 := by
  rw [offset, cast_isum, sum_mul, sum_comm (s := univ) (t := univ)
    (f := fun j i => (box.grid : ℝ) * ((u.d i : ℝ) - u.c i) * z i j), ← sum_add_distrib]
  apply sum_nonpos
  intro i _
  rw [← mul_sum]
  have c := mul_le_mul_of_nonneg_left (h.measured i).1
    (Int.cast_nonneg (R := ℝ) (p.2 i).1)
  have d := mul_le_mul_of_nonneg_left (h.measured i).2
    (Int.cast_nonneg (R := ℝ) (p.2 i).2)
  unfold row at c d
  push_cast
  linarith only [c,d]

theorem reduced_sum (s : ℤ) :
    (∑ j, ∑ i, (coeff box u s i j : ℝ) * z i j) =
      (s : ℝ) * col z box.target +
      (∑ j, ((shift box u j : ℝ) * col z j +
        ∑ i, (box.grid : ℝ) * ((u.b i j : ℝ) - u.a i j) * z i j)) +
      ∑ j, ∑ i, (box.grid : ℝ) * ((u.d i : ℝ) - u.c i) * z i j := by
  have hc : (∑ j, (cost box s j : ℝ) * col z j) = (s : ℝ) * col z box.target := by
    simp [cost, ite_mul]
  rw [← hc, ← sum_add_distrib, ← sum_add_distrib]
  apply sum_congr rfl
  intro j _
  simp only [coeff, col, Int.cast_add, Int.cast_mul, Int.cast_sub,
    add_mul, sum_add_distrib, ← mul_sum]
  ring

/-- Weak duality for a signed, scaled target column, valid for all nonzero masses. -/
theorem dual_sound {s k : ℤ} (h : Feasible box z) (d : DualOK box u s k) :
    (k : ℝ) * mass z ≤ (s : ℝ) * col z box.target := by
  have avg : ((k : ℝ) - offset box u) * mass z ≤
      ∑ j, ∑ i, (coeff box u s i j : ℝ) * z i j := by
    rw [mass, mul_sum]
    apply sum_le_sum
    intro j _
    rw [col, mul_sum]
    apply sum_le_sum
    intro i _
    apply mul_le_mul_of_nonneg_right _ (h.nonneg i j)
    apply sub_le_iff_le_add.mpr
    exact_mod_cast d.2 i j
  rw [reduced_sum] at avg
  have r := sum_nonpos (s := univ) (fun j _ => response_penalty h d.1 j)
  linarith only [avg, r, measured_penalty h d.1]

end Axiom
