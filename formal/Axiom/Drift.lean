module

public import Axiom.Stationary

/- Before the main readout, replace a state by a draw from y with probability δ.
   All calibrations continue to probe the original columns of R. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Generator
open Finset Axiom.Adaptive
open scoped Classical
variable {N m d : ℕ} {x y : Fin d → ℝ} {δ ρ t : ℝ} {R : Table m d ℝ}

noncomputable def mix (x y : Fin d → ℝ) (δ : ℝ) (j : Fin d) :=
  (1-δ) * x j + δ * y j

theorem mixed_physical (hx : Physical R x) (hy : Physical R y)
    (hd : 0 ≤ δ) (hu : δ ≤ 1) : Physical R (mix x y δ) := by
  refine ⟨fun j => add_nonneg (mul_nonneg (sub_nonneg.mpr hu) (hx.state j))
    (mul_nonneg hd (hy.state j)), ?_, hx.response, hx.stochastic⟩
  simp only [mix, sum_add_distrib, ← mul_sum, hx.total, hy.total]
  ring

/-- The main readout law equals the clean readout of a different population. -/
theorem mixed_readout (R : Table m d ℝ) (x y : Fin d → ℝ) (δ : ℝ) (i : Fin m) :
    rowLaw R (mix x y δ) none i = (1-δ) * rowLaw R x none i + δ * rowLaw R y none i := by
  change (∑ j, R i j * mix x y δ j) =
    (1-δ) * (∑ j, R i j * x j) + δ * (∑ j, R i j * y j)
  rw [mul_sum, mul_sum, ← sum_add_distrib]
  apply sum_congr rfl
  intro j _
  unfold mix
  ring

theorem guards {a b : ℝ} (hb : 0 ≤ b ∧ b ≤ 1) (hd : 0 ≤ δ) (hr : δ ≤ ρ)
    (hu : ρ < 1) (ht : 0 ≤ t ∧ t ≤ 1) :
    (a ≤ t → (1-δ)*a + δ*b ≤ t + ρ*(1-t)) ∧
    (t < a → (1-ρ)*t < (1-δ)*a + δ*b) := by
  constructor
  · intro h
    have h1 := mul_le_mul_of_nonneg_left h (sub_nonneg.mpr (hr.trans hu.le))
    have h2 := mul_le_mul_of_nonneg_left hb.2 hd
    have h3 := mul_le_mul_of_nonneg_right hr (sub_nonneg.mpr ht.2)
    linarith only [h1,h2,h3]
  · intro h
    have h1 := mul_lt_mul_of_pos_left h (sub_pos.mpr (hr.trans_lt hu))
    have h2 := mul_nonneg hd hb.1
    have h3 := mul_le_mul_of_nonneg_right hr ht.1
    linarith only [h1,h2,h3]

noncomputable def guarded (c : Certificate m d) (t ρ : ℝ) : Certificate.Verdict :=
  if t + ρ*(1-t) < (c.lower : ℝ) / c.scale then .above
  else if (c.upper : ℝ) / c.scale ≤ (1-ρ)*t then .atOrBelow
  else .inconclusive

theorem guarded_sound {c : Certificate m d} (hc : c.Valid)
    (cover : Covered c.box R (mix x y δ)) (hy : Physical R y)
    (hd : 0 ≤ δ) (hr : δ ≤ ρ) (hu : ρ < 1) (ht : 0 ≤ t ∧ t ≤ 1) :
    Certificate.Consistent (guarded c t ρ) (x c.box.target) t := by
  have h := Certificate.physical hc cover
  have by1 : y c.box.target ≤ 1 :=
    (single_le_sum (f := y) (fun i _ => hy.state i) (mem_univ _)).trans_eq hy.total
  have g := guards (a := x c.box.target) ⟨hy.state _, by1⟩ hd hr hu ht
  unfold guarded
  split
  · rename_i lo
    exact lt_of_not_ge (fun no => (not_lt.mpr (g.1 no)) (lo.trans_le h.1))
  · split
    · rename_i hi
      exact le_of_not_gt (fun no => (not_lt.mpr (h.2.trans hi)) (g.2 no))
    · exact True.intro

/-- The guarantee is about x although the observations have the law of mix x y δ. -/
theorem guarded_risk (D : Design N m d) (hm : 2 ≤ m) (hx : Physical R x) (hy : Physical R y)
    (hd : 0 ≤ δ) (hr : δ ≤ ρ) (hu : ρ < 1) (ht : 0 ≤ t ∧ t ≤ 1)
    (α : ℝ) (ha : 0 ≤ α) (weighted : Bool) (main cal : ℕ) (target : Fin d)
    (action : World N m d → Action) (report : World N m d → Certificate m d)
    (issued : World N m d → Prop)
    (ok : ∀ o, issued o → (report o).Valid ∧ (report o).box.target = target ∧
      CheckedBox (menu D) (split α (ticks weighted main cal)) (action o) o (report o).box) :
    weight (worldLaw R (mix x y δ) N) (fun o => issued o ∧ ¬ Certificate.Consistent
      (guarded (report o) t ρ) (x target) t) ≤ α := by
  have h := mixed_physical hx hy hd (hr.trans hu.le)
  have law := design_law D R _ h
  have hβ := split_nonneg ha (ticks_bounds weighted main cal).2.le
  have bound := two_prefix_mass (menu D) R _ hm law _ hβ
  rw [split_sum] at bound
  apply le_trans _ bound
  apply event_mono law.nonneg
  intro o fail
  obtain ⟨valid,target_eq,boxes⟩ := ok o fail.1
  by_contra good
  have cover := on_good_event (menu D) R _ hm law h boxes good
  have yes := guarded_sound valid cover hy hd hr hu ht
  rw [target_eq] at yes
  exact fail.2 yes

end Axiom.Generator
