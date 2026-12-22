module

public import Axiom.BlindSignal

/- Anytime alarm for either sign of either matched control discrepancy.
   Four component products start at one and a single hit costs 80. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Blind
open Finset Axiom.Temporal Axiom.Sequential
open scoped Classical

abbrev Side := Bool × Bool
variable {X : Type} (r : List X → X → Counts)

def inc (j : Bool) (h : List X) (z : X) : ℤ := 8 * difference j (r h z)

noncomputable def component (i : Side) := capital (realScore (inc r i.1)) i.2

def trigger (h : List X) : Prop := ∃ i, 80 ≤ component r i h

noncomputable def fund (h : List X) := ∑ i, component r i h

theorem inc_bounds (j : Bool) (h : List X) (z : X) :
    -8 ≤ realScore (inc r j) h z ∧ realScore (inc r j) h z ≤ 8 := by
  have e : -8 ≤ inc r j h z ∧ inc r j h z ≤ 8 := by
    unfold inc
    have := difference_bounds j (r h z)
    omega
  unfold realScore
  exact_mod_cast e

theorem component_nonneg (i : Side) (h : List X) : 0 ≤ component r i h :=
  capital_nonneg (inc_bounds r i.1) i.2 h

theorem paid {h : List X} (hit : trigger r h) : 80 ≤ fund r h := by
  obtain ⟨i, e⟩ := hit
  exact e.trans (single_le_sum (f := fun j => component r j h)
    (fun j _ => component_nonneg r j h) (mem_univ i))

variable [Fintype X] {p : List X → X → ℝ}

def Matched (p : List X → X → ℝ) : Prop :=
  ∀ j h, mean (p h) (realScore (inc r j) h) = 0

theorem fair (k : Kernel p) (null : Matched r p) (i : Side) (h : List X) :
    (∑ z, p h z * component r i (z::h)) = component r i h := by
  have e := average_factor (s := realScore (inc r i.1) h) (k.norm h) i.2
  rw [null] at e
  have unit : factor i.2 0 = 1 := by cases i.2 <;> norm_num [factor]
  rw [unit] at e
  calc
    _ = component r i h * mean (p h) (fun z => factor i.2 (realScore (inc r i.1) h z)) := by
      rw [mean, mul_sum]
      apply sum_congr rfl
      intro z _
      unfold component
      rw [capital]
      ring
    _ = _ := by rw [e, mul_one]

theorem fund_step (k : Kernel p) (null : Matched r p) (h : List X) :
    (∑ z, p h z * (fund r (z::h) / 80)) = fund r h / 80 := by
  unfold fund
  simp only [mul_div_assoc', ← sum_div, mul_sum]
  rw [sum_comm]
  simp_rw [fair r k null]

theorem alarm_bound (k : Kernel p) (null : Matched r p) (n : ℕ) (h : List X)
    (safe : clearBefore (trigger r) h) :
    Sequential.mass p (ever (trigger r)) n h ≤ fund r h / 80 := by
  induction n generalizing h with
  | zero =>
    rw [Sequential.mass]
    split
    next hit =>
      have now : trigger r h := by
        cases h with
        | nil => exact hit
        | cons z t => exact Or.resolve_left hit safe
      linarith only [paid r now]
    next =>
      exact div_nonneg (sum_nonneg fun i _ => component_nonneg r i h) (by norm_num)
  | succ n ih =>
    by_cases now : trigger r h
    · have le := mass_mono k (E := ever (trigger r)) (F := fun _ => True)
        (fun _ _ => trivial) (n+1) h
      rw [mass_one k] at le
      linarith only [le, paid r now]
    · have no : ¬ ever (trigger r) h := by
        cases h with
        | nil => exact now
        | cons z t => exact not_or_intro safe now
      rw [Sequential.mass, ← fund_step r k null h]
      exact sum_le_sum fun z _ => mul_le_mul_of_nonneg_left (ih _ no) (k.pos h z)

theorem false_alarm (k : Kernel p) (null : Matched r p) (n : ℕ) :
    Sequential.mass p (ever (trigger r)) n [] ≤ 1/20 := by
  have e : fund r [] = 4 := by norm_num [fund, component, capital, Side]
  have b := alarm_bound r k null n [] trivial
  rw [e] at b
  norm_num at b
  exact b

end Axiom.Blind
