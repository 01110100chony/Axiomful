module

public import Axiom.RecognitionRisk

/- Fixed binary observations. One band per stream suffices for both categories. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Binary
open Finset Axiom.Binomial Axiom.Paired Axiom.Recognition
open scoped Classical

noncomputable def flip (z : Recognition.Box) : Recognition.Box := ⟨1-z.hi,1-z.lo⟩

theorem complement (z : Recognition.Box) (x : ℝ) : (flip z).Has (1-x) ↔ z.Has x := by
  simp only [Recognition.Box.Has,flip,sub_le_sub_iff_left]
  tauto

noncomputable def select (z : Recognition.Box) (second : Bool) : Recognition.Box :=
  if second then flip z else z

noncomputable def target (x : ℝ) (second : Bool) : ℝ :=
  if second then 1-x else x

theorem select_iff (z : Recognition.Box) (x : ℝ) (s : Bool) :
    (select z s).Has (target x s) ↔ z.Has x := by
  cases s
  · exact Iff.rfl
  · exact complement z x

/-- Both signs of the response slope, including zero, are allowed. -/
theorem exact_projection {q a b : Recognition.Box} (hq : q.Valid) (ha : a.Valid) (hb : b.Valid)
    (s : Bool) (x : ℝ) :
    (select (project q a b) s).Has (target x s) ↔
    UnitRate x ∧ ∃ u v, a.Has u ∧ b.Has v ∧ q.Has (readout x u v) := by
  rw [select_iff, project_exact hq ha hb]

/-- Any nested collection of three valid bands gives nested identified sets. -/
theorem monotone {q a b Q A B : Recognition.Box} (hq : q.Valid) (ha : a.Valid) (hb : b.Valid)
    (hQ : Q.Valid) (hA : A.Valid) (hB : B.Valid)
    (iq : ∀ x, q.Has x → Q.Has x) (ia : ∀ x, a.Has x → A.Has x) (ib : ∀ x, b.Has x → B.Has x)
    {s : Bool} {x : ℝ} (h : (select (project q a b) s).Has (target x s)) :
    (select (project Q A B) s).Has (target x s) := by
  obtain ⟨hx,u,v,hu,hv,hy⟩ := (exact_projection hq ha hb s x).mp h
  exact (exact_projection hQ hA hB s x).mpr ⟨hx,u,v,ia _ hu,ib _ hv,iq _ hy⟩

noncomputable def decide (z : Recognition.Box) (t : ℝ) : Certificate.Verdict :=
  if t < z.lo then .above else if z.hi ≤ t then .atOrBelow else .inconclusive

theorem decision_sound {z : Recognition.Box} {x : ℝ} (h : z.Has x) (t : ℝ) :
    Certificate.Consistent (decide z t) x t := by
  unfold decide
  split
  next l => exact lt_of_lt_of_le l h.1
  next =>
    split
    next r => exact h.2.trans r
    next => trivial

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {p : Source → ℝ} {S : Paired.Study Ω}
  {u v : ℕ}

structure Checked (S : Paired.Study Ω) (w : Ω → ℝ) (p : Source → ℝ) (u v : ℕ) : Prop where
  nonneg : ∀ o, 0 ≤ w o
  rate : u < v
  law : ∀ i, Marginal w (S.count i) (S.size i) (p i)
  valid : ∀ o, S.issued o → ∀ i, (box (S.bands o i)).Valid
  tails : ∀ i o, S.issued o → Checks (S.size i) (S.count i o) u (v*6)
    grid (S.bands o i).left (S.bands o i).right

theorem spending (u v : ℕ) (hv : 0 < v) :
    (∑ _ : Source, 2 * budget u (v*6)) = budget u v := by
  rw [Fintype.sum_option, Fin.sum_univ_two]
  unfold budget
  push_cast
  have h : (0 : ℝ) < v := by positivity
  have eq : (u : ℝ) / (v * 6) = ((u : ℝ) / v) / 6 := by
    rw [eq_div_iff (by norm_num : (6:ℝ) ≠ 0),div_mul_eq_mul_div,div_eq_div_iff (by positivity) h.ne']
    ring
  rw [eq]
  ring

theorem one_stream (c : Checked S w p u v) (i : Source) :
    weight w (Paired.Miss S p i) ≤ 2 * budget u (v*6) := by
  have rate : u < v*6 := by have := c.rate; omega
  have e := both_sides c.nonneg (c.law i) rate (fun _ => grid)
    (fun o => (S.bands o i).left) (fun o => (S.bands o i).right) S.issued (c.tails i)
  unfold Paired.Miss
  simpa only [inside_iff] using e

noncomputable def result (b : Source → Band) :=
  project (box (b none)) (box (b (some 0))) (box (b (some 1)))

def Reliable (b : Source → Band) (p : Source → ℝ) :=
  (∀ i, (b i).Has (p i) ∧ (flip (box (b i))).Has (1-p i)) ∧
  ∀ x, UnitRate x → p none = readout x (p (some 0)) (p (some 1)) →
    ∀ s, (select (result b) s).Has (target x s) ∧
      ∀ t, Certificate.Consistent (decide (select (result b) s) t) (target x s) t

theorem on_cover {b : Source → Band} (ok : ∀ i, (box (b i)).Valid)
    (cover : ∀ i, (b i).Has (p i)) : Reliable b p := by
  refine ⟨fun i => ⟨cover i,(complement _ _).mpr (cover i)⟩,?_⟩
  intro x hx eq s
  have good : (select (result b) s).Has (target x s) := by
    apply (exact_projection (ok none) (ok (some 0)) (ok (some 1)) s x).mpr
    refine ⟨hx,_,_,cover (some 0),cover (some 1),?_⟩
    rw [← eq]
    exact cover none
  exact ⟨good,decision_sound good⟩

/-- The same event covers both targets and all thresholds, without conditioning
    on issuance or requiring independence between the three streams. -/
theorem simultaneous (c : Checked S w p u v) :
    weight w (fun o => S.issued o ∧ ¬ Reliable (S.bands o) p) ≤ budget u v := by
  apply le_trans (finite_cover w c.nonneg _ (Paired.Miss S p) ?_)
  · rw [← spending u v (Nat.zero_le u |>.trans_lt c.rate)]
    exact sum_le_sum fun i _ => one_stream c i
  · intro o bad
    by_contra no
    apply bad.2
    apply on_cover (c.valid o bad.1)
    intro i
    by_contra miss
    exact no ⟨i,bad.1,miss⟩

end Axiom.Binary
