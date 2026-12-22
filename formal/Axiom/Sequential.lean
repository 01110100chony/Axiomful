module

public import Axiom.TemporalRisk

/- A finite tree of conditional laws. Histories store the newest cycle first. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Sequential
open Finset Axiom.Temporal
open scoped Classical

variable {X : Type}

noncomputable def capital (s : List X → X → ℝ) (up : Bool) : List X → ℝ
  | [] => 1
  | z :: h => capital s up h * factor up (s h z)

def ever (P : List X → Prop) : List X → Prop
  | [] => P []
  | z :: h => ever P h ∨ P (z :: h)

def clearBefore (P : List X → Prop) : List X → Prop
  | [] => True
  | _ :: h => ¬ever P h

variable [Fintype X] {p s : List X → X → ℝ}

structure Kernel (p : List X → X → ℝ) : Prop where
  pos : ∀ h z, 0 ≤ p h z
  norm : ∀ h, ∑ z, p h z = 1

noncomputable def mass (p : List X → X → ℝ) (E : List X → Prop) : ℕ → List X → ℝ
  | 0, h => if E h then 1 else 0
  | n+1, h => ∑ z, p h z * mass p E n (z :: h)

theorem mass_one (k : Kernel p) (n : ℕ) (h : List X) :
    mass p (fun _ => True) n h = 1 := by
  induction n generalizing h with
  | zero => simp [mass]
  | succ n ih => simp [mass, ih, k.norm]

theorem mass_mono (k : Kernel p) {E F : List X → Prop} (sub : ∀ h, E h → F h)
    (n : ℕ) (h : List X) : mass p E n h ≤ mass p F n h := by
  induction n generalizing h with
  | zero =>
    by_cases e : E h
    · simp [mass, e, sub h e]
    · simp only [mass, e, ↓reduceIte]
      split <;> norm_num
  | succ n ih =>
    rw [mass, mass]
    exact sum_le_sum fun z _ => mul_le_mul_of_nonneg_left (ih _) (k.pos h z)

omit [Fintype X] in
theorem capital_nonneg (hs : ∀ h z, -8 ≤ s h z ∧ s h z ≤ 8) (up : Bool) (h : List X) :
    0 ≤ capital s up h := by
  induction h with
  | nil => simp [capital]
  | cons z h ih => exact mul_nonneg ih (factor_nonneg (hs h z) up)

theorem one_step (k : Kernel p) (hs : ∀ h z, -8 ≤ s h z ∧ s h z ≤ 8)
    (up : Bool) (drift : ∀ h, factor up (mean (p h) (s h)) ≤ 1) (h : List X) :
    (∑ z, p h z * (capital s up (z :: h) / 20)) ≤ capital s up h / 20 := by
  have e := (average_factor (s := s h) (k.norm h) up).le.trans (drift h)
  calc
    _ = capital s up h / 20 * mean (p h) (fun z => factor up (s h z)) := by
      rw [mean, mul_sum]
      apply sum_congr rfl
      intro z _
      rw [capital]
      ring
    _ ≤ _ := mul_le_of_le_one_right (div_nonneg (capital_nonneg hs up h) (by norm_num)) e

/-- Before a first crossing, current capital pays for all possible future hits. -/
theorem crossing_bound (k : Kernel p) (hs : ∀ h z, -8 ≤ s h z ∧ s h z ≤ 8)
    (up : Bool) (drift : ∀ h, factor up (mean (p h) (s h)) ≤ 1)
    (n : ℕ) (h : List X) (safe : clearBefore (fun t => 20 ≤ capital s up t) h) :
    mass p (ever (fun t => 20 ≤ capital s up t)) n h ≤ capital s up h / 20 := by
  induction n generalizing h with
  | zero =>
    rw [mass]
    split
    next hit =>
      have cur : 20 ≤ capital s up h := by
        cases h with
        | nil => exact hit
        | cons z t => exact Or.resolve_left hit safe
      linarith only [cur]
    next => exact div_nonneg (capital_nonneg hs up h) (by norm_num)
  | succ n ih =>
    by_cases cur : 20 ≤ capital s up h
    · have le := mass_mono k (E := ever (fun t => 20 ≤ capital s up t))
        (F := fun _ => True) (fun _ _ => trivial) (n+1) h
      rw [mass_one k] at le
      linarith only [cur, le]
    · have no : ¬ ever (fun t => 20 ≤ capital s up t) h := by
        cases h with
        | nil => exact cur
        | cons z t => exact not_or_intro safe cur
      rw [mass]
      apply le_trans _ (one_step k hs up drift h)
      exact sum_le_sum fun z _ => mul_le_mul_of_nonneg_left (ih _ no) (k.pos h z)

theorem uniform_crossing (k : Kernel p) (hs : ∀ h z, -8 ≤ s h z ∧ s h z ≤ 8)
    (up : Bool) (drift : ∀ h, factor up (mean (p h) (s h)) ≤ 1) (n : ℕ) :
    mass p (ever (fun t => 20 ≤ capital s up t)) n [] ≤ 1/20 :=
  crossing_bound k hs up drift n [] trivial

end Axiom.Sequential
