module

public import Axiom.Sequential

@[expose] public section
set_option autoImplicit false
namespace Axiom.Sequential
open Finset Axiom.Temporal
open scoped Classical

variable {X : Type}

abbrev Stop := Option (ℕ × Bool)

def verdict : Stop → Certificate.Verdict
  | none => .inconclusive
  | some (_, true) => .above
  | some (_, false) => .atOrBelow

noncomputable def first (s : List X → X → ℝ) : List X → Stop
  | [] => none
  | z :: h => match first s h with
    | some a => some a
    | none =>
      if 20 ≤ capital s true (z :: h) then some (h.length+1, true)
      else if 20 ≤ capital s false (z :: h) then some (h.length+1, false)
      else none

variable {s p : List X → X → ℝ}

theorem irreversible {h : List X} {a : ℕ × Bool} (hit : first s h = some a) (z : X) :
    first s (z :: h) = some a := by
  rw [first, hit]

theorem first_crossed {t : ℕ} {up : Bool} {h : List X} (hit : first s h = some (t, up)) :
    ever (fun u => 20 ≤ capital s up u) h := by
  induction h with
  | nil => simp [first] at hit
  | cons z h ih =>
    rw [first] at hit
    cases old : first s h with
    | some a =>
      simp only [old, Option.some.injEq] at hit
      exact Or.inl (ih (old.trans (congrArg some hit)))
    | none =>
      simp only [old] at hit
      apply Or.inr
      split at hit
      · simp only [Option.some.injEq, Prod.mk.injEq] at hit
        rwa [← hit.2]
      · split at hit
        · simp only [Option.some.injEq, Prod.mk.injEq] at hit
          rwa [← hit.2]
        · contradiction

variable [Fintype X]

def Sign (p s : List X → X → ℝ) (x : ℝ) : Prop :=
  ∀ h, (x ≤ 1/2 → mean (p h) (s h) ≤ 0) ∧ (1/2 < x → 0 ≤ mean (p h) (s h))

theorem stopping_risk (k : Kernel p) (hs : ∀ h z, -8 ≤ s h z ∧ s h z ≤ 8)
    {x : ℝ} (sign : Sign p s x) (n : ℕ) :
    mass p (fun h => ¬ Certificate.Consistent (verdict (first s h)) x (1/2)) n [] ≤ 1/20 := by
  by_cases low : x ≤ 1/2
  · refine le_trans (mass_mono k ?_ n []) (uniform_crossing k hs true ?_ n)
    · intro h bad
      cases e : first s h with
      | none => rw [e] at bad; exact (bad trivial).elim
      | some a =>
        obtain ⟨t, d⟩ := a
        cases d
        · rw [e] at bad; exact (bad low).elim
        · exact first_crossed e
    · intro h
      simp only [factor, ↓reduceIte]
      linarith only [(sign h).1 low]
  · have hi := lt_of_not_ge low
    refine le_trans (mass_mono k ?_ n []) (uniform_crossing k hs false ?_ n)
    · intro h bad
      cases e : first s h with
      | none => rw [e] at bad; exact (bad trivial).elim
      | some a =>
        obtain ⟨t, d⟩ := a
        cases d
        · exact first_crossed e
        · rw [e] at bad; exact (bad hi).elim
    · intro h
      simp only [factor, Bool.false_eq_true, ↓reduceIte]
      linarith only [(sign h).2 hi]

theorem conditional_sign {r : List X → Record X} {x : ℝ} {a b : List X → Slot → ℝ}
    (law : ∀ h, LocalLaw (r h) (p h) x (a h) (b h)) :
    Sign p (fun h => score (r h)) x := by
  intro h
  rw [mean_score (law h)]
  constructor
  · intro low
    exact mul_nonpos_of_nonpos_of_nonneg
      (mul_nonpos_of_nonneg_of_nonpos (by norm_num) (sub_nonpos.mpr low)) (law h).contrast
  · intro hi
    exact mul_nonneg (mul_nonneg (by norm_num) (sub_nonneg.mpr hi.le)) (law h).contrast

theorem randomized_stopping (r : List X → Record X) (x : ℝ) (a b : List X → Slot → ℝ)
    (law : ∀ h, LocalLaw (r h) (p h) x (a h) (b h)) (n : ℕ) :
    mass p (fun h => ¬ Certificate.Consistent
      (verdict (first (fun u => score (r u)) h)) x (1/2)) n [] ≤ 1/20 :=
  stopping_risk ⟨fun h => (law h).nonneg, fun h => (law h).total⟩
    (fun h => score_range (r h)) (conditional_sign law) n

end Axiom.Sequential
