module

public import Axiom.PairedRisk

/- Error allocation for a separate fixed partition into four stationary epochs. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Epochs
open Finset Axiom.Paired Axiom.Binomial
open scoped Classical

abbrev Epoch := Fin 4

theorem epoch_spending :
    ∑ s : Source, 2 * budget (numerator s) 800 = 1/80 := by
  rw [Fintype.sum_option, Fin.sum_univ_two]
  norm_num [numerator, budget]

theorem total_spending : (∑ _ : Epoch, (1:ℝ)/80) = 1/20 := by
  norm_num [Epoch]

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {x : ℝ}
variable (S : Epoch → Study Ω) (p : Epoch → Source → ℝ)

structure Piecewise (w : Ω → ℝ) (x : ℝ) : Prop where
  nonneg : ∀ o, 0 ≤ w o
  population : 0 ≤ x ∧ x ≤ 1
  law : ∀ i s, Marginal w ((S i).count s) ((S i).size s) (p i s)
  same : ∀ i, p i none = readout x (p i (some 0)) (p i (some 1))
  checks : ∀ i s o, (S i).issued o → Checks ((S i).size s) ((S i).count s o)
    (numerator s) 800 grid ((S i).bands o s).left ((S i).bands o s).right

noncomputable def vote (i : Epoch) (o : Ω) :=
  verdict ((S i).bands o none) ((S i).bands o (some 0)) ((S i).bands o (some 1)) 0

theorem local_risk (h : Piecewise S p w x) (i : Epoch) :
    weight w (fun o => (S i).issued o ∧ ¬ Certificate.Consistent (vote S i o) x (1/2)) ≤
      1/80 := by
  apply le_trans (finite_cover w h.nonneg _ (Miss (S i) (p i)) ?_)
  · rw [← epoch_spending]
    apply sum_le_sum
    intro s _
    have lt : numerator s < 800 := (rate_lt s).trans (by decide)
    have e := both_sides h.nonneg (h.law i s) lt (fun _ => grid)
      (fun o => ((S i).bands o s).left) (fun o => ((S i).bands o s).right)
      (S i).issued (h.checks i s)
    unfold Miss
    simpa only [inside_iff] using e
  · intro o fail
    by_contra no
    have inside (s : Source) : ((S i).bands o s).Has (p i s) := by
      by_contra bad
      exact no ⟨s,fail.1,bad⟩
    have main := inside none
    rw [h.same] at main
    exact fail.2 (sound h.population main (inside (some 0)) (inside (some 1)))

/-- Abstention on disagreement is allowed. Any asserted direction needs a local witness. -/
theorem combined_risk (h : Piecewise S p w x) (out : Ω → Certificate.Verdict)
    (support : ∀ o, out o ≠ .inconclusive → ∃ i, (S i).issued o ∧ vote S i o = out o) :
    weight w (fun o => ¬ Certificate.Consistent (out o) x (1/2)) ≤ 1/20 := by
  let bad := fun i o => (S i).issued o ∧ ¬ Certificate.Consistent (vote S i o) x (1/2)
  apply le_trans (finite_cover w h.nonneg _ bad ?_)
  · rw [← total_spending]
    exact sum_le_sum fun i _ => local_risk S p h i
  · intro o fail
    have dec : out o ≠ .inconclusive := by
      intro e
      rw [e] at fail
      exact fail True.intro
    obtain ⟨i,issued,eq⟩ := support o dec
    exact ⟨i,issued,by rwa [eq]⟩

end Axiom.Epochs
