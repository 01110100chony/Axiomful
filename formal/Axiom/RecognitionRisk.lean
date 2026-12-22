module

public import Axiom.RecognitionProjection

/- One fixed five-stream design. All defensible external bounds share one coverage event. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Recognition
open Finset Axiom.Binomial Axiom.Adaptive Axiom.Paired
open scoped Classical

abbrev Channel := Fin 5

def ticks (i : Channel) : ℕ := if i = 0 then 12 else if i.val < 3 then 1 else 3
def size (i : Channel) : ℕ := if i = 0 then 3072 else 512

theorem allocation : ∑ i, 2 * budget (ticks i) 800 = 1/20 := by
  norm_num [Channel, Fin.sum_univ_succ, ticks, budget]

theorem tick_bound (i : Channel) : ticks i < 800 := by unfold ticks; split_ifs <;> decide

noncomputable def box (b : Band) : Box := ⟨b.lo,b.hi⟩

structure Model (p : Channel → ℝ) (x R : ℝ) : Prop where
  cap : UnitRate R
  source : UnitRate x
  link : ∃ u v r s, UnitRate u ∧ UnitRate v ∧ 0 ≤ r ∧ r ≤ R ∧ 0 ≤ s ∧ s ≤ R ∧
    p 0 = readout x u v ∧ p 3 = blend r u (p 1) ∧ p 4 = blend s v (p 2)

noncomputable def estimate (b : Channel → Band) (R : ℝ) :=
  solve (box (b 0)) (box (b 1)) (box (b 2)) (box (b 3)) (box (b 4)) R

def Reliable (b : Channel → Band) (p : Channel → ℝ) :=
  ∀ x R, Model p x R → (estimate b R).Has x ∧
    Certificate.Consistent (report (estimate b R)) x (1/2)

theorem on_coverage {b : Channel → Band} {p : Channel → ℝ}
    (ok : ∀ i, (box (b i)).Valid) (cover : ∀ i, (b i).Has (p i)) : Reliable b p := by
  intro x R model
  obtain ⟨u,v,r,s,hu,hv,r0,rR,s0,sR,main,c,d⟩ := model.link
  have member : (estimate b R).Has x := by
    apply (sharp (ok 0) (ok 1) (ok 2) (ok 3) (ok 4) model.cap).mpr
    refine ⟨model.source,u,v,⟨hu,r,p 1,r0,rR,cover 1,?_⟩,
      ⟨hv,s,p 2,s0,sR,cover 2,?_⟩,?_⟩
    · rw [← c]; exact cover 3
    · rw [← d]; exact cover 4
    · rw [← main]; exact cover 0
  exact ⟨member,valid_report member⟩

variable {Ω : Type} [Fintype Ω]

structure Study (Ω : Type) where
  count : Channel → Ω → ℕ
  bands : Ω → Channel → Band
  issued : Ω → Prop

structure Verified (S : Study Ω) (w : Ω → ℝ) (p : Channel → ℝ) : Prop where
  nonneg : ∀ z, 0 ≤ w z
  law : ∀ i, Marginal w (S.count i) (size i) (p i)
  valid : ∀ z, S.issued z → ∀ i, (box (S.bands z i)).Valid
  tails : ∀ i z, S.issued z → Checks (size i) (S.count i z) (ticks i) 800
    grid (S.bands z i).left (S.bands z i).right

variable {S : Study Ω} {w : Ω → ℝ} {p : Channel → ℝ}

def failure (S : Study Ω) (p : Channel → ℝ) (i : Channel) (z : Ω) :=
  S.issued z ∧ ¬ (S.bands z i).Has (p i)

theorem channel_bound (verified : Verified S w p) (i : Channel) :
    weight w (failure S p i) ≤ 2 * budget (ticks i) 800 := by
  have e := both_sides verified.nonneg (verified.law i) (tick_bound i) (fun _ => grid)
    (fun z => (S.bands z i).left) (fun z => (S.bands z i).right) S.issued (verified.tails i)
  unfold failure
  simpa only [inside_iff] using e

theorem simultaneous (verified : Verified S w p) :
    weight w (fun z => S.issued z ∧ ¬ Reliable (S.bands z) p) ≤ 1/20 := by
  apply le_trans (finite_cover w verified.nonneg _ (failure S p) ?_)
  · rw [← allocation]
    exact sum_le_sum fun i _ => channel_bound verified i
  · intro z bad
    by_contra no
    apply bad.2
    apply on_coverage (verified.valid z bad.1)
    intro i
    by_contra miss
    exact no ⟨i,bad.1,miss⟩

end Axiom.Recognition
