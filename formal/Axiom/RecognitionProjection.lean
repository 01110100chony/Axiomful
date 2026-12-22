module

public import Axiom.Recognition

@[expose] public section
set_option autoImplicit false
namespace Axiom.Recognition
open Axiom.Paired
open scoped Classical

noncomputable def intersect (a b : Box) : Box := ⟨max a.lo b.lo, min a.hi b.hi⟩

/-- Clip x to [0,1] and slope * x ≤ rhs, including constant and reversed response. -/
noncomputable def cut (slope rhs : ℝ) : Box :=
  if 0 < slope then ⟨0, min 1 (rhs/slope)⟩
  else if slope < 0 then ⟨max 0 (rhs/slope), 1⟩
  else if 0 ≤ rhs then ⟨0,1⟩ else ⟨1,0⟩

noncomputable def project (q c d : Box) : Box :=
  intersect (cut (c.lo-d.lo) (q.hi-d.lo)) (cut (d.hi-c.hi) (d.hi-q.lo))

noncomputable def solve (q a b c d : Box) (R : ℝ) :=
  project q (expand c a R) (expand d b R)

def Possible (q a b c d : Box) (R x : ℝ) : Prop :=
  UnitRate x ∧ ∃ u v, Reach c a R u ∧ Reach d b R v ∧ q.Has (readout x u v)

theorem intersection_iff (a b : Box) (x : ℝ) :
    (intersect a b).Has x ↔ a.Has x ∧ b.Has x := by
  simp only [Box.Has,intersect,max_le_iff,le_min_iff]
  tauto

theorem cut_iff (s t x : ℝ) : (cut s t).Has x ↔ UnitRate x ∧ s*x ≤ t := by
  unfold Box.Has cut UnitRate
  split
  next h =>
    simp only [le_min_iff, le_div_iff₀ h, mul_comm x s]
    tauto
  next h =>
    split
    next g =>
      simp only [max_le_iff, div_le_iff_of_neg g, mul_comm x s]
      tauto
    next g =>
      have eq : s = 0 := le_antisymm (le_of_not_gt h) (le_of_not_gt g)
      subst s
      split
      next ok => simp [ok]
      next no =>
        simp only [zero_mul,no,and_false,iff_false]
        intro e
        linarith only [e.1,e.2]

theorem projected_iff (q c d : Box) (x : ℝ) :
    (project q c d).Has x ↔ UnitRate x ∧ readout x c.lo d.lo ≤ q.hi ∧
      q.lo ≤ readout x c.hi d.hi := by
  rw [project,intersection_iff,cut_iff,cut_iff]
  unfold readout
  constructor
  · rintro ⟨⟨hx,f⟩,_,g⟩
    exact ⟨hx,by linarith only [f],by linarith only [g]⟩
  · rintro ⟨hx,f,g⟩
    exact ⟨⟨hx,by linarith only [f]⟩,hx,by linarith only [g]⟩

theorem monotone_readout {x u v y z : ℝ} (hx : UnitRate x) (l : u ≤ y) (r : v ≤ z) :
    readout x u v ≤ readout x y z :=
  add_le_add (mul_le_mul_of_nonneg_left l hx.1)
    (mul_le_mul_of_nonneg_left r (sub_nonneg.mpr hx.2))

theorem inside_segment {b : Box} (valid : b.Valid) {t : ℝ} (ht : UnitRate t) :
    b.Has (blend t b.lo b.hi) := by
  have ord := sub_nonneg.mpr valid.2.1
  unfold blend Box.Has
  exact ⟨le_add_of_nonneg_right (mul_nonneg ht.1 ord), by
    linarith only [mul_le_of_le_one_left ord ht.2]⟩

theorem project_exact {q c d : Box} {x : ℝ} (hq : q.Valid) (hc : c.Valid) (hd : d.Valid) :
    (project q c d).Has x ↔ UnitRate x ∧ ∃ u v, c.Has u ∧ d.Has v ∧ q.Has (readout x u v) := by
  rw [projected_iff]
  constructor
  · rintro ⟨hx,lower,upper⟩
    refine ⟨hx,?_⟩
    by_cases atLo : q.lo ≤ readout x c.lo d.lo
    · exact ⟨c.lo,d.lo,⟨le_rfl,hc.2.1⟩,⟨le_rfl,hd.2.1⟩,atLo,lower⟩
    let l := readout x c.lo d.lo
    let u := readout x c.hi d.hi
    have low : l < q.lo := lt_of_not_ge atLo
    have high : q.lo ≤ u := upper
    have pos : 0 < u-l := sub_pos.mpr (low.trans_le high)
    let t := (q.lo-l)/(u-l)
    have ht : UnitRate t := ⟨div_nonneg (sub_nonneg.mpr low.le) pos.le,
      (div_le_one pos).mpr (sub_le_sub_right high l)⟩
    refine ⟨_,_,inside_segment hc ht,inside_segment hd ht,?_⟩
    have exactValue : readout x (blend t c.lo c.hi) (blend t d.lo d.hi) = q.lo := by
      calc
        _ = l + t*(u-l) := by unfold l u blend readout; ring
        _ = q.lo := by unfold t; rw [div_mul_cancel₀ _ pos.ne', add_sub_cancel]
    rw [exactValue]
    exact ⟨le_rfl,hq.2.1⟩
  · rintro ⟨hx,u,v,h1,h2,h3⟩
    exact ⟨hx,(monotone_readout hx h1.1 h2.1).trans h3.2,
      h3.1.trans (monotone_readout hx h1.2 h2.2)⟩

variable {q a b c d : Box} {R x : ℝ}

theorem sharp (hq : q.Valid) (ha : a.Valid) (hb : b.Valid) (hc : c.Valid)
    (hd : d.Valid) (cap : UnitRate R) :
    (solve q a b c d R).Has x ↔ Possible q a b c d R x := by
  rw [solve,project_exact hq (expanded_valid cap hc ha) (expanded_valid cap hd hb)]
  constructor
  · rintro ⟨hx,u,v,p,s,t⟩
    exact ⟨hx,u,v,reach_complete cap hc ha p,reach_complete cap hd hb s,t⟩
  · rintro ⟨hx,u,v,p,s,t⟩
    exact ⟨hx,u,v,reach_sound cap hc p,reach_sound cap hd s,t⟩

theorem nested {T : ℝ} (le : R ≤ T) (e : Possible q a b c d R x) :
    Possible q a b c d T x := by
  obtain ⟨hx,u,v,⟨hu,r,y,l1,l2,p1,p2⟩,⟨hv,s,z,m1,m2,q1,q2⟩,f⟩ := e
  exact ⟨hx,u,v,⟨hu,r,y,l1,l2.trans le,p1,p2⟩,⟨hv,s,z,m1,m2.trans le,q1,q2⟩,f⟩

noncomputable def report (b : Box) : Certificate.Verdict :=
  if b.hi < b.lo then .inconclusive
  else if 1/2 < b.lo then .above
  else if b.hi ≤ 1/2 then .atOrBelow
  else .inconclusive

theorem valid_report {z : Box} (inside : z.Has x) :
    Certificate.Consistent (report z) x (1/2) := by
  rw [report,ite_eq_right (not_lt.mpr (inside.1.trans inside.2))]
  split
  next e => exact lt_of_lt_of_le e inside.1
  next =>
    split
    next e => exact inside.2.trans e
    next => trivial

end Axiom.Recognition
