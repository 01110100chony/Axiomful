module

public import Axiom.PairedRisk

/- Invert a bounded mixture of an unknown-path rate and a visible-control rate.
   The bounds may differ from point values due to finite sampling. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Recognition
open Axiom.Paired
open scoped Classical

def UnitRate (x : ℝ) := 0 ≤ x ∧ x ≤ 1

structure Box where
  lo : ℝ
  hi : ℝ

def Box.Has (b : Box) (x : ℝ) := b.lo ≤ x ∧ x ≤ b.hi
def Box.Valid (b : Box) := 0 ≤ b.lo ∧ b.lo ≤ b.hi ∧ b.hi ≤ 1

def blend (r u v : ℝ) := u + r*(v-u)

def Reach (h v : Box) (R u : ℝ) := UnitRate u ∧
  ∃ r a, 0 ≤ r ∧ r ≤ R ∧ v.Has a ∧ h.Has (blend r u a)

noncomputable def floorRate (R l a : ℝ) : ℝ :=
  if R = 1 then (if l ≤ a then 0 else l)
  else max 0 (min l ((l-R*a)/(1-R)))

noncomputable def expand (h v : Box) (R : ℝ) : Box :=
  ⟨floorRate R h.lo v.hi, 1-floorRate R (1-h.hi) (1-v.lo)⟩

variable {h v : Box} {u R : ℝ}

theorem floor_iff (cap : UnitRate R) {l a : ℝ} (hl : 0 ≤ l) :
    floorRate R l a ≤ u ↔ 0 ≤ u ∧ (l ≤ u ∨ l ≤ blend R u a) := by
  unfold floorRate blend
  split
  next full =>
    subst R
    rw [show u + 1*(a-u) = a by ring]
    by_cases ok : l ≤ a
    · simp [ok]
    · simp [ok, and_iff_right_of_imp (fun e => hl.trans e)]
  next nfull =>
    have pos : 0 < 1-R := sub_pos.mpr (lt_of_le_of_ne cap.2 nfull)
    rw [max_le_iff, min_le_iff, div_le_iff₀ pos]
    have eq : l-R*a ≤ u*(1-R) ↔ l ≤ u+R*(a-u) := by constructor <;> intro e <;> linarith
    rw [eq]

theorem expand_iff (cap : UnitRate R) (hh : h.Valid) :
    (expand h v R).Has u ↔ UnitRate u ∧ (h.lo ≤ u ∨ h.lo ≤ blend R u v.hi) ∧
      (u ≤ h.hi ∨ blend R u v.lo ≤ h.hi) := by
  unfold Box.Has expand UnitRate
  simp only [floor_iff cap hh.1, le_sub_comm (a := u) (b := (1:ℝ)),
    floor_iff cap (sub_nonneg.mpr hh.2.2)]
  have eq : blend R (1-u) (1-v.lo) = 1-blend R u v.lo := by unfold blend; ring
  rw [eq, sub_nonneg, sub_le_sub_iff_left, sub_le_sub_iff_left]
  tauto

theorem reach_sound (cap : UnitRate R) (hh : h.Valid) (actual : Reach h v R u) :
    (expand h v R).Has u := by
  obtain ⟨bounds,r,a,hr,hrR,ha,hx⟩ := actual
  rw [expand_iff cap hh]
  refine ⟨bounds, ?_, ?_⟩
  · by_cases e : v.hi ≤ u
    · exact Or.inl (hx.1.trans (by unfold blend; exact add_le_of_nonpos_right (mul_nonpos_of_nonneg_of_nonpos hr (sub_nonpos.mpr (ha.2.trans e)))))
    · exact Or.inr (hx.1.trans (by
        unfold blend
        exact add_le_add le_rfl ((mul_le_mul_of_nonneg_left (sub_le_sub_right ha.2 u) hr).trans
          (mul_le_mul_of_nonneg_right hrR (sub_nonneg.mpr (le_of_not_ge e))))))
  · by_cases e : u ≤ v.lo
    · exact Or.inl (le_trans (by unfold blend; exact le_add_of_nonneg_right (mul_nonneg hr (sub_nonneg.mpr (e.trans ha.1)))) hx.2)
    · exact Or.inr (le_trans (by
        unfold blend
        exact add_le_add le_rfl ((mul_le_mul_of_nonpos_right hrR (sub_nonpos.mpr (le_of_not_ge e))).trans
          (mul_le_mul_of_nonneg_left (sub_le_sub_right ha.1 u) hr))) hx.2)

theorem reach_complete (cap : UnitRate R) (hh : h.Valid) (hv : v.Valid)
    (e : (expand h v R).Has u) : Reach h v R u := by
  obtain ⟨unit,lower,upper⟩ := (expand_iff cap hh).mp e
  refine ⟨unit, ?_⟩
  by_cases small : u < h.lo
  · have b := lower.resolve_left (not_le.mpr small)
    unfold blend at b
    have pos : 0 < v.hi-u := by
      by_contra! no
      linarith only [small,b,mul_nonpos_of_nonneg_of_nonpos cap.1 no]
    refine ⟨(h.lo-u)/(v.hi-u),v.hi,div_nonneg (sub_nonneg.mpr small.le) pos.le,
      (div_le_iff₀ pos).mpr (by linarith only [b]),⟨hv.2.1,le_rfl⟩,?_⟩
    rw [blend, div_mul_cancel₀ _ pos.ne', add_sub_cancel]
    exact ⟨le_rfl,hh.2.1⟩
  by_cases large : h.hi < u
  · have b := upper.resolve_left (not_le.mpr large)
    unfold blend at b
    have pos : 0 < u-v.lo := by
      by_contra! no
      linarith only [large,b,mul_nonneg cap.1 (show 0 ≤ v.lo-u by linarith only [no])]
    refine ⟨(u-h.hi)/(u-v.lo),v.lo,div_nonneg (sub_nonneg.mpr large.le) pos.le,
      (div_le_iff₀ pos).mpr (by linarith only [b]),⟨le_rfl,hv.2.1⟩,?_⟩
    rw [blend, show v.lo-u = -(u-v.lo) by ring, mul_neg, div_mul_cancel₀ _ pos.ne',
      show u + -(u-h.hi) = h.hi by ring]
    exact ⟨hh.2.1,le_rfl⟩
  exact ⟨0,v.lo,le_rfl,cap.1,⟨le_rfl,hv.2.1⟩,by
    simpa [blend,Box.Has] using And.intro (le_of_not_gt small) (le_of_not_gt large)⟩

theorem expanded_valid (cap : UnitRate R) (hh : h.Valid) (hv : v.Valid) :
    (expand h v R).Valid := by
  have atLo : (expand h v R).Has h.lo :=
    (expand_iff cap hh).mpr ⟨⟨hh.1,hh.2.1.trans hh.2.2⟩,Or.inl le_rfl,Or.inl hh.2.1⟩
  have ord := atLo.1.trans atLo.2
  exact ⟨(reach_complete cap hh hv (u := (expand h v R).lo) ⟨le_rfl,ord⟩).1.1,ord,
    (reach_complete cap hh hv (u := (expand h v R).hi) ⟨ord,le_rfl⟩).1.2⟩

end Axiom.Recognition
