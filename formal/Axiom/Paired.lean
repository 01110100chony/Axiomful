module

public import Axiom.Ambiguity

/- A binary response measured by two prepared control streams and one unknown stream. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Paired
open Axiom.Generator
open scoped Classical

def grid : ℤ := 10^10

structure Band where
  left : ℤ
  right : ℤ

noncomputable def Band.lo (b : Band) := (b.left : ℝ) / (grid : ℝ)
noncomputable def Band.hi (b : Band) := (b.right : ℝ) / (grid : ℝ)
def Band.Has (b : Band) (p : ℝ) : Prop := b.lo ≤ p ∧ p ≤ b.hi

theorem inside_iff (b : Band) (p : ℝ) :
    Binomial.Inside grid b.left b.right p ↔ b.Has p := by
  have hg : 0 < (grid : ℝ) := Int.cast_pos.mpr (by decide)
  unfold Band.Has Band.lo Band.hi Binomial.Inside
  rw [div_le_iff₀ hg, le_div_iff₀ hg, mul_comm p]

/-- a is the probability of readout zero given state zero, b given state one. -/
noncomputable def readout (x a b : ℝ) := x*a + (1-x)*b

noncomputable def transfer (δ r p : ℝ) := (1-δ)*p + δ*r

theorem transfer_readout (x a b δ y : ℝ) :
    readout x (transfer δ (readout y a b) a) (transfer δ (readout y a b) b) =
    readout ((1-δ)*x+δ*y) a b := by
  unfold transfer readout
  ring

theorem transfer_contrast (a b δ r : ℝ) :
    transfer δ r a - transfer δ r b = (1-δ)*(a-b) := by
  unfold transfer
  ring

theorem identity_loss (δ r : ℝ) : 1 - transfer δ r 1 + transfer δ r 0 = δ := by
  unfold transfer
  ring

/-- The same main law can coexist with different laws on the prepared state one. -/
theorem matched_pair :
    readout (1/2) (transfer (4/100) 1 1) (transfer (4/100) 1 0) =
      readout (52/100) 1 0 ∧ transfer (4/100) 1 0 ≠ 0 := by
  unfold readout transfer
  constructor
  · ring
  · exact ne_of_gt (by positivity)

def Ordered (a b : Band) : Prop := b.hi < a.lo
def Compatible (q a b : Band) : Prop := Ordered a b ∧ b.lo ≤ q.hi ∧ q.lo ≤ a.hi

noncomputable def lower (q a b : Band) := max 0 ((q.lo-b.hi)/(a.hi-b.hi))
noncomputable def upper (q a b : Band) := min 1 ((q.hi-b.lo)/(a.lo-b.lo))

def Loss (a b : Band) (u : ℝ) : Prop :=
  1-a.hi+b.lo ≤ u ∧ u ≤ 1-a.lo+b.hi

theorem loss_cover {a b : Band} {u v : ℝ} (ha : a.Has u) (hb : b.Has v) :
    Loss a b (1-u+v) := by
  unfold Loss
  exact ⟨add_le_add (sub_le_sub_left ha.2 _) hb.1, add_le_add (sub_le_sub_left ha.1 _) hb.2⟩

variable {q a b : Band} {x u v : ℝ}

/-- If the order is certified, covering bands force feasibility and cover the source. -/
theorem projection (hx : 0 ≤ x ∧ x ≤ 1) (hq : q.Has (readout x u v))
    (ha : a.Has u) (hb : b.Has v) (ord : Ordered a b) :
    Compatible q a b ∧ lower q a b ≤ x ∧ x ≤ upper q a b := by
  have pos1 : 0 < a.hi-b.hi := sub_pos.mpr (lt_of_lt_of_le ord (ha.1.trans ha.2))
  have pos2 : 0 < a.lo-b.lo := sub_pos.mpr (lt_of_le_of_lt (hb.1.trans hb.2) ord)
  have l : q.lo-b.hi ≤ x*(a.hi-b.hi) := by
    have h := hq.1
    unfold readout at h
    linarith only [h, mul_le_mul_of_nonneg_left ha.2 hx.1,
      mul_le_mul_of_nonneg_left hb.2 (sub_nonneg.mpr hx.2)]
  have r : x*(a.lo-b.lo) ≤ q.hi-b.lo := by
    have h := hq.2
    unfold readout at h
    linarith only [h, mul_le_mul_of_nonneg_left ha.1 hx.1,
      mul_le_mul_of_nonneg_left hb.1 (sub_nonneg.mpr hx.2)]
  have compat : Compatible q a b := by
    refine ⟨ord, ?_, ?_⟩
    · exact sub_nonneg.mp ((mul_nonneg hx.1 pos2.le).trans r)
    · linarith only [l, mul_le_mul_of_nonneg_right hx.2 pos1.le]
  exact ⟨compat, max_le hx.1 ((div_le_iff₀ pos1).mpr l),
    le_min hx.2 ((le_div_iff₀ pos2).mpr r)⟩

/-- Eliminate division for the monotone main-count cutoffs used by the evaluator. -/
theorem lower_cut {t : ℝ} (ht : 0 ≤ t) (h : b.hi < a.hi) :
    t < lower q a b ↔ t*a.hi+(1-t)*b.hi < q.lo := by
  unfold lower
  rw [lt_max_iff, or_iff_right (not_lt.mpr ht), lt_div_iff₀ (sub_pos.mpr h)]
  constructor <;> intro e <;> linarith only [e]

theorem upper_cut {t : ℝ} (ht : t < 1) (h : b.lo < a.lo) :
    upper q a b ≤ t ↔ q.hi ≤ t*a.lo+(1-t)*b.lo := by
  unfold upper
  rw [min_le_iff, or_iff_right (not_le.mpr ht), div_le_iff₀ (sub_pos.mpr h)]
  constructor <;> intro e <;> linarith only [e]

noncomputable def verdict (q a b : Band) (ρ : ℝ) : Certificate.Verdict :=
  if Compatible q a b then
    if 1/2 + ρ/2 < lower q a b then .above
    else if upper q a b ≤ (1-ρ)/2 then .atOrBelow
    else .inconclusive
  else .inconclusive

theorem sound (hx : 0 ≤ x ∧ x ≤ 1) (hq : q.Has (readout x u v))
    (ha : a.Has u) (hb : b.Has v) :
    Certificate.Consistent (verdict q a b 0) x (1/2) := by
  unfold verdict
  split
  · rename_i h
    have c := (projection hx hq ha hb h.1).2
    split
    · rename_i lo
      simpa [Certificate.Consistent] using lo.trans_le c.1
    · split
      · rename_i hi
        simpa [Certificate.Consistent] using c.2.trans hi
      · exact True.intro
  · exact True.intro

theorem fixed_sound {δ ρ y : ℝ} (hx : 0 ≤ x ∧ x ≤ 1) (hy : 0 ≤ y ∧ y ≤ 1)
    (hd : 0 ≤ δ) (hr : δ ≤ ρ) (hu : ρ < 1)
    (hq : q.Has (readout ((1-δ)*x+δ*y) u v)) (ha : a.Has u) (hb : b.Has v) :
    Certificate.Consistent (verdict q a b ρ) x (1/2) := by
  have h := sub_nonneg.mpr (hr.trans hu.le)
  have hz : 0 ≤ (1-δ)*x+δ*y ∧ (1-δ)*x+δ*y ≤ 1 := by
    refine ⟨add_nonneg (mul_nonneg h hx.1) (mul_nonneg hd hy.1), ?_⟩
    linarith only [mul_le_mul_of_nonneg_left hx.2 h, mul_le_mul_of_nonneg_left hy.2 hd]
  have g := guards (a := x) (t := 1/2) hy hd hr hu (by constructor <;> norm_num)
  unfold verdict
  split
  · rename_i compat
    have c := (projection hz hq ha hb compat.1).2
    split
    · rename_i lo
      apply lt_of_not_ge
      intro no
      linarith only [g.1 no, lo, c.1]
    · split
      · rename_i hi
        apply le_of_not_gt
        intro no
        linarith only [g.2 no, hi, c.2]
      · exact True.intro
  · exact True.intro

end Axiom.Paired
