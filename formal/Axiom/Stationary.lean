module

public import Axiom.TrialLaw

/- Independent streams and precommitted sizes. Extra unused draws may be padded to N. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Generator
open Finset Axiom.Adaptive Axiom.Binomial
open scoped Classical

variable {N m d : ℕ}

abbrev World (N m d : ℕ) := Stream d → Path N m

structure Design (N m d : ℕ) where
  base : Stream d → ℕ
  extra : Stream d → ℕ
  fits : ∀ s, base s + extra s ≤ N
  priority : Bool
  choose : Stream d → (Stream d → Fin m → ℕ) → Fin m

variable (D : Design N m d) (R : Table m d ℝ) (x : Fin d → ℝ)

/-- Mask the protected stream before applying an arbitrary function to baseline counts. -/
def outside (s : Stream d) (w : World N m d) (t : Stream d) (i : Fin m) :=
  if t = s then 0 else hits i (w t) (D.base t)

def menu : Menu (World N m d) m d where
  base := D.base
  extra := D.extra
  initial s i w := hits i (w s) (D.base s)
  increment s i w := hits i (w s) (D.base s + D.extra s) - hits i (w s) (D.base s)
  priority := D.priority
  label s w := D.choose s (outside D s w)

theorem mask_invariant (s : Stream d) (w : World N m d) (y : Path N m) :
    (menu D).label s (Function.update w s y) = (menu D).label s w := by
  have eq : outside D s (Function.update w s y) = outside D s w := by
    funext t i
    by_cases h : t = s <;> simp [outside,h]
  exact congrArg (D.choose s) eq

theorem prefix_size (b : Bool) (s : Stream d) : (menu D).size b s ≤ N := by
  have := D.fits s
  simp only [Menu.size,menu]
  split <;> omega

theorem prefix_count (b : Bool) (s : Stream d) (i : Fin m) :
    (menu D).count b s i = fun w => hits i (w s) ((menu D).size b s) := by
  funext w
  simp only [Menu.count, Menu.size, menu]
  split
  · exact Nat.add_sub_of_le (hits_mono i (w s) (by omega))
  · simp

noncomputable def rowLaw (s : Stream d) (i : Fin m) := truth R x (coord s i)

theorem row_nonneg (h : Physical R x) (s : Stream d) (i : Fin m) :
    0 ≤ rowLaw R x s i := by
  cases s with
  | some j => exact h.response i j
  | none =>
    change 0 ≤ ∑ j, R i j * x j
    exact sum_nonneg fun j _ => mul_nonneg (h.response i j) (h.state j)

theorem row_total (h : Physical R x) (s : Stream d) :
    ∑ i, rowLaw R x s i = 1 := by
  cases s with
  | some j => exact h.stochastic j
  | none =>
    change ∑ i, ∑ j, R i j * x j = 1
    rw [sum_comm]
    simp only [← sum_mul, h.stochastic, one_mul, h.total]

noncomputable def streamLaw (N : ℕ) (s : Stream d) := pathLaw (rowLaw R x s) N

noncomputable def worldLaw (N : ℕ) := product (streamLaw R x N)

theorem stream_total (h : Physical R x) (N : ℕ) (s : Stream d) :
    ∑ u, streamLaw R x N s u = 1 :=
  product_total (fun _ => row_total R x h s)

/-- Both potential binomial laws and priority independence follow from the product generator. -/
theorem design_law (h : Physical R x) : DesignLaw (menu D) (worldLaw R x N) R x := by
  have norm := stream_total R x h N
  refine ⟨product_nonneg (fun s => product_nonneg (fun _ => row_nonneg R x h s)),
    product_total norm, ?_, ?_⟩
  · intro b s i
    rw [prefix_count]
    have bound : rowLaw R x s i ≤ 1 :=
      (single_le_sum (f := rowLaw R x s) (fun j _ => row_nonneg R x h s j)
        (mem_univ i)).trans_eq (row_total R x h s)
    have hi := iid_count (row_total R x h s) i ⟨row_nonneg R x h s i,bound⟩ (prefix_size D b s)
    refine ⟨hi.unit, fun o => hi.support (o s), ?_⟩
    intro j hj
    exact (marginal_event norm s (fun y => hits i y ((menu D).size b s) = j)).trans (hi.law j hj)
  · intro b s i
    rw [prefix_count]
    exact independent_label norm s ((menu D).label s)
      (fun y => hits i y ((menu D).size b s)) (mask_invariant D s)

theorem stationary_risk (hm : 2 ≤ m) (h : Physical R x)
    (α : ℝ) (ha : 0 ≤ α) (weighted : Bool) (main cal : ℕ)
    (target : Fin d) (p q : ℤ) (hq : 0 < q)
    (action : World N m d → Action) (report : World N m d → Certificate m d)
    (issued : World N m d → Prop)
    (ok : ∀ o, issued o → (report o).Valid ∧ (report o).box.target = target ∧
      CheckedBox (menu D) (split α (ticks weighted main cal)) (action o) o (report o).box) :
    weight (worldLaw R x N) (fun o => issued o ∧ ¬ Certificate.Consistent
      ((report o).decideAt p q) (x target) ((p : ℝ) / q)) ≤ α :=
  adaptive_risk (menu D) R x hm (design_law D R x h) h α ha weighted main cal target p q hq
    action report issued ok

end Axiom.Generator
