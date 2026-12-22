module

public import Axiom.AdaptiveRisk

@[expose] public section
set_option autoImplicit false
namespace Axiom.Adaptive
open Axiom.Binomial

variable {m d : ℕ}

/-- At a common positive scale, choose the tighter dual separately for each sign.
    For a one-sided change, repeat the old dual and bound on the other side. -/
def tighten (c : Certificate m d) (plus minus : Dual m d) (k r : ℤ) : Certificate m d :=
  { c with
    plus := if c.lowerRaw ≤ k then plus else c.plus
    minus := if c.negUpperRaw ≤ r then minus else c.minus
    lowerRaw := max c.lowerRaw k
    negUpperRaw := max c.negUpperRaw r }

theorem best_dual {box : Box m d} {s u v : ℤ} {x y : Dual m d}
    (h : DualOK box x s u) (g : DualOK box y s v) :
    DualOK box (if u ≤ v then y else x) s (max u v) := by
  split
  · rename_i hv
    rw [max_eq_right hv]
    exact g
  · rename_i hu
    rw [max_eq_left (le_of_not_ge hu)]
    exact h

theorem tighten_valid {c : Certificate m d} {plus minus : Dual m d} {k r : ℤ}
    (hc : c.Valid) (hp : DualOK c.box plus c.scale k) (hn : DualOK c.box minus (-c.scale) r) :
    (tighten c plus minus k r).Valid := by
  obtain ⟨grid,den,w,lo,hi,spare⟩ := hc
  exact ⟨grid,den,w,best_dual lo hp,best_dual hi hn,spare⟩

theorem intersection (c : Certificate m d) (plus minus : Dual m d) (k r : ℤ) :
    (tighten c plus minus k r).lower = max c.lower k ∧
    (tighten c plus minus k r).upper = min c.upper (-r) ∧
    (tighten c plus minus k r).scale = c.scale := by
  have neg : -max c.negUpperRaw r = min (-c.negUpperRaw) (-r) := by
    rcases le_total c.negUpperRaw r with h | h
    · rw [max_eq_right h, min_eq_right (neg_le_neg h)]
    · rw [max_eq_left h, min_eq_left (neg_le_neg h)]
  refine ⟨(max_assoc 0 c.lowerRaw k).symm, ?_, rfl⟩
  change min c.scale (-max c.negUpperRaw r) = min (min c.scale (-c.negUpperRaw)) (-r)
  rw [neg, min_assoc]

theorem same_box {Ω : Type} (M : Menu Ω m d) (β : Bool → ℝ) (o : Ω)
    (c : Certificate m d) (plus minus : Dual m d) (k r : ℤ) :
    CheckedBox M β .refine o (tighten c plus minus k r).box ↔ CheckedBox M β .stop o c.box :=
  Iff.rfl

end Axiom.Adaptive
