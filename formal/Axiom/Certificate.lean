module

public import Axiom.Dual
public import Axiom.Realize

@[expose] public section
set_option autoImplicit false
namespace Axiom
open Finset
variable {m n : ℕ}

structure Certificate (m n : ℕ) where
  box : Box m n
  witness : Table m n ℤ
  spare : Table m n ℤ
  denominator : ℤ
  plus : Dual m n
  minus : Dual m n
  lowerRaw : ℤ
  negUpperRaw : ℤ

namespace Certificate
variable (c : Certificate m n)

def scale := c.denominator * c.box.grid
def lower := max 0 c.lowerRaw
def upper := min c.scale (-c.negUpperRaw)

abbrev Valid : Prop :=
  0 < c.box.grid ∧ 0 < c.denominator ∧ WitnessOK c.box c.witness ∧
  DualOK c.box c.plus c.scale c.lowerRaw ∧
  DualOK c.box c.minus (-c.scale) c.negUpperRaw ∧ SupportOK c.box c.spare

inductive Verdict where
  | above | atOrBelow | inconclusive
  deriving DecidableEq, Repr

def decideAt (p q : ℤ) : Verdict :=
  if p * c.scale < c.lower * q then .above
  else if c.upper * q ≤ p * c.scale then .atOrBelow
  else .inconclusive

variable {c}

theorem scale_pos (h : c.Valid) : 0 < (c.scale : ℝ) := by
  exact Int.cast_pos.mpr (mul_pos h.2.1 h.1)

theorem nonempty (h : c.Valid) : ∃ z, Feasible c.box z :=
  ⟨_, witness_sound h.2.2.1⟩

theorem realizable (h : c.Valid) : ∃ R x, Covered c.box R x := by
  obtain ⟨z, hz⟩ := nonempty h
  obtain ⟨R,x,ok,_⟩ := realize h.1 h.2.2.2.2.2 hz
  exact ⟨R,x,ok⟩

theorem enclosure {z : Table m n ℝ} (h : c.Valid) (f : Feasible c.box z) :
    (c.lower : ℝ) * mass z ≤ c.scale * col z c.box.target ∧
    (c.scale : ℝ) * col z c.box.target ≤ c.upper * mass z := by
  have nn : ∀ j, 0 ≤ col z j := fun j => sum_nonneg fun i _ => f.nonneg i j
  have sub : col z c.box.target ≤ mass z :=
    single_le_sum (f := col z) (fun j _ => nn j) (mem_univ _)
  have lo := dual_sound f h.2.2.2.1
  have hi := dual_sound f h.2.2.2.2.1
  rw [Int.cast_neg, neg_mul] at hi
  constructor
  · unfold lower
    rcases le_total 0 c.lowerRaw with l | l
    · rw [max_eq_right l]
      exact lo
    · rw [max_eq_left l, Int.cast_zero, zero_mul]
      exact mul_nonneg (scale_pos h).le (nn _)
  · unfold upper
    rcases le_total c.scale (-c.negUpperRaw) with l | l
    · rw [min_eq_left l]
      exact mul_le_mul_of_nonneg_left sub (scale_pos h).le
    · rw [min_eq_right l, Int.cast_neg, neg_mul]
      linarith only [hi]

theorem ordered (h : c.Valid) : c.lower ≤ c.upper := by
  obtain ⟨z, f⟩ := nonempty h
  obtain ⟨l,u⟩ := enclosure h f
  exact Int.cast_le (R := ℝ) |>.mp (le_of_mul_le_mul_right (l.trans u) f.positive)

/-- Conditional on genuine simultaneous coverage, this is an interval for the physical target. -/
theorem physical {R : Table m n ℝ} {x : Fin n → ℝ} (h : c.Valid)
    (f : Covered c.box R x) :
    (c.lower : ℝ) / c.scale ≤ x c.box.target ∧ x c.box.target ≤ (c.upper : ℝ) / c.scale := by
  have v := enclosure h f.lift
  rw [f.unit, f.column, mul_one, mul_one] at v
  rw [div_le_iff₀ (scale_pos h), le_div_iff₀ (scale_pos h), mul_comm (x _)]
  exact v

def Consistent (v : Verdict) (truth threshold : ℝ) : Prop :=
  match v with
  | .above => threshold < truth
  | .atOrBelow => truth ≤ threshold
  | .inconclusive => True

theorem sound {R : Table m n ℝ} {x : Fin n → ℝ} (h : c.Valid)
    (f : Covered c.box R x) (p q : ℤ) (hq : 0 < q) :
    Consistent (c.decideAt p q) (x c.box.target) ((p : ℝ) / q) := by
  have v := physical h f
  have hq' : 0 < (q : ℝ) := Int.cast_pos.mpr hq
  unfold decideAt
  split
  · rename_i l
    change (p : ℝ) / q < x c.box.target
    apply lt_of_lt_of_le _ v.1
    rw [div_lt_div_iff₀ hq' (scale_pos h)]
    exact_mod_cast l
  · split
    · rename_i u
      change x c.box.target ≤ (p : ℝ) / q
      apply le_trans v.2
      rw [div_le_div_iff₀ (scale_pos h) hq']
      exact_mod_cast u
    · exact True.intro

theorem undecided_iff (p q : ℤ) :
    c.decideAt p q = .inconclusive ↔
      c.lower * q ≤ p * c.scale ∧ p * c.scale < c.upper * q := by
  unfold decideAt
  split_ifs <;> simp_all

end Certificate
end Axiom
