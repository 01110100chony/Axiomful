module

public import Axiom.SequentialRisk

/- The executable scanner uses signed integers and retains the first crossing. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Sequential
open Axiom.Temporal

structure State where
  n : ℕ
  pos : ℤ
  neg : ℤ
  seen : Stop

def advance (a : State) (d : ℤ) : State :=
  let n := a.n + 1
  let u := a.pos * (16+d)
  let v := a.neg * (16-d)
  let cut := 20 * (16 : ℤ)^n
  ⟨n,u,v, match a.seen with
    | some y => some y
    | none => if cut ≤ u then some (n, true)
              else if cut ≤ v then some (n, false)
              else none⟩

variable {X : Type} (d : List X → X → ℤ)

def scan : List X → State
  | [] => ⟨0,1,1,none⟩
  | z :: h => advance (scan h) (d h z)

noncomputable def realScore (d : List X → X → ℤ) (h : List X) (z : X) : ℝ := d h z

theorem scan_length (h : List X) : (scan d h).n = h.length := by
  induction h with
  | nil => rfl
  | cons z h ih => simp [scan, advance, ih]

theorem scan_products (h : List X) :
    (scan d h).pos = capital (realScore d) true h * (16 : ℝ)^h.length ∧
    (scan d h).neg = capital (realScore d) false h * (16 : ℝ)^h.length := by
  induction h with
  | nil => simp [scan, capital]
  | cons z h ih =>
    simp only [scan, advance, Int.cast_mul, Int.cast_add, Int.cast_sub, Int.cast_ofNat,
      ih.1, ih.2, List.length_cons, pow_succ, capital, factor, realScore,
      Bool.false_eq_true, ↓reduceIte]
    constructor <;> ring

theorem compare_integer {n : ℕ} {v : ℤ} {w : ℝ} (eq : (v : ℝ) = w * 16^n) :
    20 * (16 : ℤ)^n ≤ v ↔ 20 ≤ w := by
  have e : 20 * (16 : ℝ)^n ≤ (v : ℝ) ↔ 20 ≤ w := by
    rw [eq, mul_le_mul_iff_left₀ (by positivity)]
  exact_mod_cast e

theorem scan_first (h : List X) : (scan d h).seen = first (realScore d) h := by
  induction h with
  | nil => rfl
  | cons z h ih =>
    have pos := compare_integer (scan_products d (z :: h)).1
    have neg := compare_integer (scan_products d (z :: h)).2
    simp only [scan, advance, List.length_cons] at pos neg
    simp only [scan, advance, scan_length, ih, first, pos, neg]
    cases first (realScore d) h <;> rfl

theorem integer_stopping [Fintype X] {p : List X → X → ℝ} (k : Kernel p)
    (hs : ∀ h z, -8 ≤ realScore d h z ∧ realScore d h z ≤ 8)
    {x : ℝ} (sign : Sign p (realScore d) x) (n : ℕ) :
    mass p (fun h => ¬ Certificate.Consistent (verdict (scan d h).seen) x (1/2)) n [] ≤ 1/20 := by
  simp only [scan_first]
  exact stopping_risk k hs sign n

end Axiom.Sequential
