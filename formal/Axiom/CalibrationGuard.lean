module

public import Axiom.Binary

/- Old controls, current pilot, current cumulative controls and a single
   source count. Potential final counts exist even if acquisition stops. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Guard
open Finset Axiom.Binomial Axiom.Paired Axiom.Recognition
open scoped Classical

abbrev Index := Fin 7

noncomputable def intersection (a b : Recognition.Box) : Recognition.Box :=
  ⟨max a.lo b.lo, min a.hi b.hi⟩

noncomputable def current (pilot total : Recognition.Box) (last : Bool) : Recognition.Box :=
  if last then intersection pilot total else pilot

noncomputable def envelope (a : Recognition.Box) (g : ℝ) : Recognition.Box :=
  ⟨max 0 (a.lo-g), min 1 (a.hi+g)⟩

noncomputable def difference (a b : Recognition.Box) : Recognition.Box :=
  ⟨max 0 (max (a.lo-b.hi) (b.lo-a.hi)), max (a.hi-b.lo) (b.hi-a.lo)⟩

noncomputable def largest (a b : Recognition.Box) : Recognition.Box :=
  ⟨max a.lo b.lo, max a.hi b.hi⟩

theorem at_look {a b : Recognition.Box} {p : ℝ} (h : a.Has p) (k : b.Has p) (last : Bool) :
    (current a b last).Has p := by
  cases last
  · exact h
  · exact ⟨max_le h.1 k.1, le_min h.2 k.2⟩

theorem shift {a b : Recognition.Box} {p r : ℝ} (ha : a.Has p) (hb : b.Has r) :
    (difference a b).Has |p-r| := by
  refine ⟨max_le (abs_nonneg _) (max_le ?_ ?_), abs_le.mpr ⟨?_, ?_⟩⟩
  · exact (sub_le_sub ha.1 hb.2).trans (le_abs_self _)
  · rw [abs_sub_comm]
    exact (sub_le_sub hb.1 ha.2).trans (le_abs_self _)
  · exact neg_le.mpr ((by rw [neg_sub]; exact sub_le_sub hb.2 ha.1 :
      -(p-r) ≤ b.hi-a.lo).trans (le_max_right _ _))
  · exact (sub_le_sub ha.2 hb.1).trans (le_max_left _ _)

theorem maximum {a b : Recognition.Box} {p r : ℝ} (ha : a.Has p) (hb : b.Has r) :
    (largest a b).Has (max p r) :=
  ⟨max_le_max ha.1 hb.1, max_le_max ha.2 hb.2⟩

theorem tolerance {d : Recognition.Box} {p : ℝ} (h : d.Has p) (t : ℝ) :
    (d.hi ≤ t → p ≤ t) ∧ (t < d.lo → t < p) :=
  ⟨fun ht => h.2.trans ht, fun ht => ht.trans_le h.1⟩

theorem gap {a : Recognition.Box} {p r g : ℝ} (ha : a.Has p) (hr : UnitRate r)
    (hg : |r-p| ≤ g) :
    (envelope a g).Valid ∧ (envelope a g).Has r := by
  obtain ⟨hl,hu⟩ := abs_le.mp hg
  have l : max 0 (a.lo-g) ≤ r := max_le hr.1 (by linarith only [ha.1,hl])
  have u : r ≤ min 1 (a.hi+g) := le_min hr.2 (by linarith only [ha.2,hu])
  exact ⟨⟨le_max_left _ _,l.trans u,min_le_left _ _⟩,l,u⟩

structure Rates where
  oldA : ℝ
  oldB : ℝ
  nowA : ℝ
  nowB : ℝ
  q : ℝ

noncomputable def rate (p : Rates) (i : Index) : ℝ :=
  ![p.q,p.oldA,p.oldB,p.nowA,p.nowB,p.nowA,p.nowB] i

noncomputable def drift (p : Rates) := max |p.oldA-p.nowA| |p.oldB-p.nowB|

noncomputable def estimate (b : Index → Recognition.Box) (last : Bool) :=
  largest (difference (b 1) (current (b 3) (b 5) last))
    (difference (b 2) (current (b 4) (b 6) last))

noncomputable def interval (b : Index → Recognition.Box) (last : Bool) (g : ℝ) :=
  Recognition.project (b 0) (envelope (current (b 3) (b 5) last) g)
    (envelope (current (b 4) (b 6) last) g)

def Reliable (b : Index → Recognition.Box) (p : Rates) := ∀ last : Bool,
  (estimate b last).Has (drift p) ∧
  ∀ x u v g : ℝ, UnitRate x → UnitRate u → UnitRate v →
    |u-p.nowA| ≤ g → |v-p.nowB| ≤ g → p.q = readout x u v →
    (interval b last g).Has x ∧
      ∀ t, Certificate.Consistent (Binary.decide (interval b last g) t) x t

theorem covered {b : Index → Recognition.Box} {p : Rates} (hq : (b 0).Valid)
    (h : ∀ i, (b i).Has (rate p i)) : Reliable b p := by
  intro last
  have ha : (current (b 3) (b 5) last).Has p.nowA := at_look (h 3) (h 5) last
  have hb : (current (b 4) (b 6) last).Has p.nowB := at_look (h 4) (h 6) last
  refine ⟨maximum (shift (h 1) ha) (shift (h 2) hb), ?_⟩
  intro x u v g hx hu hv du dv eq
  obtain ⟨au,mu⟩ := gap ha hu du
  obtain ⟨av,mv⟩ := gap hb hv dv
  have inside : (interval b last g).Has x := by
    apply (project_exact hq au av).mpr
    refine ⟨hx,u,v,mu,mv,?_⟩
    rw [← eq]
    exact h 0
  exact ⟨inside,Binary.decision_sound inside⟩

variable {Ω : Type} [Fintype Ω]

structure Study (Ω : Type) where
  size : Index → ℕ
  count : Index → Ω → ℕ
  bands : Ω → Index → Band

structure Verified (S : Study Ω) (w : Ω → ℝ) (p : Rates) : Prop where
  nonneg : ∀ z, 0 ≤ w z
  law : ∀ i, Marginal w (S.count i) (S.size i) (rate p i)
  valid : ∀ z, (box (S.bands z 0)).Valid
  tails : ∀ i z, Checks (S.size i) (S.count i z) 1 280
    grid (S.bands z i).left (S.bands z i).right

variable {S : Study Ω} {w : Ω → ℝ} {p : Rates}

def miss (S : Study Ω) (p : Rates) (i : Index) (z : Ω) :=
  ¬ (S.bands z i).Has (rate p i)

theorem one (h : Verified S w p) (i : Index) :
    weight w (miss S p i) ≤ 2 * budget 1 280 := by
  have e := both_sides h.nonneg (h.law i) (by decide : 1 < (280 : ℕ)) (fun _ => grid)
    (fun z => (S.bands z i).left) (fun z => (S.bands z i).right) (fun _ => True)
    (fun z _ => h.tails i z)
  unfold miss
  simpa only [inside_iff,true_and] using e

theorem allocation : ∑ _ : Index, 2 * budget 1 280 = 1/20 := by
  norm_num [Index, budget]

theorem simultaneous (h : Verified S w p) :
    weight w (fun z => ¬ Reliable (fun i => box (S.bands z i)) p) ≤ 1/20 := by
  apply le_trans (finite_cover w h.nonneg _ (miss S p) ?_)
  · rw [← allocation]
    exact sum_le_sum fun i _ => one h i
  · intro z bad
    by_contra no
    apply bad
    apply covered (h.valid z)
    intro i
    by_contra failure
    exact no ⟨i,failure⟩

end Axiom.Guard
