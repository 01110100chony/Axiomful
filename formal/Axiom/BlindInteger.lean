module

public import Axiom.BlindAlarm

@[expose] public section
set_option autoImplicit false
namespace Axiom.Blind
open Axiom.Sequential
open scoped Classical

def high (a : State) : Bool :=
  decide (80 * (16 : ℤ)^a.n ≤ a.pos ∨ 80 * (16 : ℤ)^a.n ≤ a.neg)

variable {X : Type} (r : List X → X → Counts)

theorem cut80 {n : ℕ} {v : ℤ} {w : ℝ} (eq : (v : ℝ) = w * 16^n) :
    80 * (16 : ℤ)^n ≤ v ↔ 80 ≤ w := by
  have e : 80 * (16 : ℝ)^n ≤ (v : ℝ) ↔ 80 ≤ w := by
    rw [eq, mul_le_mul_iff_left₀ (by positivity)]
  exact_mod_cast e

theorem high_iff (j : Bool) (h : List X) :
    high (scan (inc r j) h) = true ↔
    80 ≤ component r (j,true) h ∨ 80 ≤ component r (j,false) h := by
  rw [high, decide_eq_true_eq, scan_length]
  exact or_congr (cut80 (scan_products (inc r j) h).1) (cut80 (scan_products (inc r j) h).2)

structure Watch where
  c : State
  d : State
  alarm : Bool

def watch : List X → Watch
  | [] => ⟨⟨0,1,1,none⟩,⟨0,1,1,none⟩,false⟩
  | z::h =>
    let prior := watch h
    let c := advance prior.c (inc r true h z)
    let d := advance prior.d (inc r false h z)
    ⟨c,d,prior.alarm || high c || high d⟩

theorem watch_products (h : List X) :
    (watch r h).c = scan (inc r true) h ∧ (watch r h).d = scan (inc r false) h := by
  induction h with
  | nil => exact ⟨rfl,rfl⟩
  | cons z h ih => simp only [watch, scan, ih.1, ih.2, and_self]

theorem watch_correct (h : List X) :
    (watch r h).alarm = true ↔ ever (trigger r) h := by
  induction h with
  | nil => simp [watch, ever, trigger, component, Sequential.capital]
  | cons z h ih =>
    have hit : trigger r (z::h) ↔
        (80 ≤ component r (true,true) (z::h) ∨ 80 ≤ component r (true,false) (z::h)) ∨
        (80 ≤ component r (false,true) (z::h) ∨ 80 ≤ component r (false,false) (z::h)) := by
      simp only [trigger, Side, Prod.exists, Bool.exists_bool]
      tauto
    rw [watch, ever, hit]
    simp only [Bool.or_eq_true, ih, (watch_products r h).1, (watch_products r h).2]
    rw [← scan, ← scan, high_iff, high_iff]
    tauto

theorem integer_alarm [Fintype X] {p : List X → X → ℝ}
    (k : Kernel p) (null : Matched r p) (n : ℕ) :
    Sequential.mass p (fun h => (watch r h).alarm = true) n [] ≤ 1/20 := by
  apply le_trans _ (false_alarm r k null n)
  exact mass_mono k (fun h => (watch_correct r h).mp) n []

end Axiom.Blind
