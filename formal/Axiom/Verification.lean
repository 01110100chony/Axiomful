module

public import Axiom.CalibrationGuard

/- Two-phase verification of ordinary events after observing their readouts. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Verification
open Finset Axiom.Recognition
open scoped Classical

def mean (q r s : ℝ) := q*r + (1-q)*s

noncomputable def mix (q r s : Recognition.Box) : Recognition.Box :=
  ⟨min (mean q.lo r.lo s.lo) (mean q.hi r.lo s.lo),
   max (mean q.lo r.hi s.hi) (mean q.hi r.hi s.hi)⟩

theorem endpoints {p l h : ℝ} (pl : l ≤ p) (ph : p ≤ h) (r s : ℝ) :
    min (mean l r s) (mean h r s) ≤ mean p r s ∧
    mean p r s ≤ max (mean l r s) (mean h r s) := by
  unfold mean
  rcases le_total s r with hr | hr
  · refine ⟨le_trans (min_le_left _ _) ?_, le_trans ?_ (le_max_right _ _)⟩
    · linarith only [mul_nonneg (sub_nonneg.mpr pl) (sub_nonneg.mpr hr)]
    · linarith only [mul_nonneg (sub_nonneg.mpr ph) (sub_nonneg.mpr hr)]
  · refine ⟨le_trans (min_le_right _ _) ?_, le_trans ?_ (le_max_left _ _)⟩
    · linarith only [mul_nonneg (sub_nonneg.mpr ph) (sub_nonneg.mpr hr)]
    · linarith only [mul_nonneg (sub_nonneg.mpr pl) (sub_nonneg.mpr hr)]

theorem prevalence {q r s : Recognition.Box} {p a b : ℝ} (hp : UnitRate p)
    (hq : q.Has p) (hr : r.Has a) (hs : s.Has b) :
    (mix q r s).Has (mean p a b) := by
  refine ⟨(endpoints hq.1 hq.2 r.lo s.lo).1.trans ?_,
    le_trans ?_ (endpoints hq.1 hq.2 r.hi s.hi).2⟩
  · exact add_le_add (mul_le_mul_of_nonneg_left hr.1 hp.1)
      (mul_le_mul_of_nonneg_left hs.1 (sub_nonneg.mpr hp.2))
  · exact add_le_add (mul_le_mul_of_nonneg_left hr.2 hp.1)
      (mul_le_mul_of_nonneg_left hs.2 (sub_nonneg.mpr hp.2))

noncomputable def rate (p a b : ℝ) := p*a / mean p a b

theorem monotone {p q a b c d : ℝ} (hp : 0 ≤ p) (hq : q ≤ 1)
    (ha : 0 ≤ a) (hd : 0 ≤ d) (pq : p ≤ q) (ac : a ≤ c) (db : d ≤ b)
    (hl : 0 < mean p a b) (hu : 0 < mean q c d) :
    rate p a b ≤ rate q c d := by
  unfold rate
  rw [div_le_div_iff₀ hl hu]
  have h₁ := mul_le_mul pq ac ha (hp.trans pq)
  have h₂ := mul_le_mul (sub_le_sub_left pq 1) db hd (sub_nonneg.mpr (pq.trans hq))
  have h₃ := mul_le_mul h₁ h₂ (mul_nonneg (sub_nonneg.mpr hq) hd)
    (mul_nonneg (hp.trans pq) (ha.trans ac))
  unfold mean
  linarith only [h₃]

noncomputable def column (q r s : Recognition.Box) : Recognition.Box :=
  ⟨rate q.lo r.lo s.hi, rate q.hi r.hi s.lo⟩

theorem response {q r s : Recognition.Box} {p a b : ℝ} (vq : q.Valid) (vr : r.Valid)
    (vs : s.Valid) (hq : q.Has p) (hr : r.Has a) (hs : s.Has b)
    (pos : 0 < (mix q r s).lo) : (column q r s).Has (rate p a b) := by
  have unit : UnitRate p := ⟨vq.1.trans hq.1, hq.2.trans vq.2.2⟩
  have h := pos.trans_le (prevalence unit hq hr hs).1
  have l := pos.trans_le (prevalence (p := q.lo) ⟨vq.1,vq.2.1.trans vq.2.2⟩
    (q := q) (r := r) (s := s) ⟨le_rfl,vq.2.1⟩
    ⟨le_rfl,vr.2.1⟩ ⟨vs.2.1,le_rfl⟩).1
  have u := pos.trans_le (prevalence (p := q.hi) ⟨vq.1.trans vq.2.1,vq.2.2⟩
    (q := q) (r := r) (s := s) ⟨vq.2.1,le_rfl⟩
    ⟨vr.2.1,le_rfl⟩ ⟨le_rfl,vs.2.1⟩).1
  exact ⟨monotone vq.1 unit.2 vr.1 (vs.1.trans hs.1) hq.1 hr.1 hs.2 l h,
    monotone unit.1 vq.2.2 (vr.1.trans hr.1) vs.1 hq.2 hr.2 hs.1 h u⟩

theorem signed {r c : Recognition.Box} {u a : ℝ} (hr : r.Has u) (hc : c.Has a) :
    r.lo - c.hi ≤ u-a ∧ u-a ≤ r.hi - c.lo :=
  ⟨sub_le_sub hr.1 hc.2, sub_le_sub hr.2 hc.1⟩

theorem gap {r s c d : Recognition.Box} {u v a b : ℝ} (hr : r.Has u) (hs : s.Has v)
    (hc : c.Has a) (hd : d.Has b) :
    (Guard.largest (Guard.difference r c) (Guard.difference s d)).Has
      (max |u-a| |v-b|) :=
  Guard.maximum (Guard.shift hr hc) (Guard.shift hs hd)

variable {Ω : Type} [Fintype Ω]

def hgTail (N K m k : ℕ) :=
  ∑ j ∈ range (m+1), if k ≤ j then K.choose j * (N-K).choose (m-j) else 0

/-- The full count can include labels not returned by the authority.
    An upper-tail rejection at the observed lower count is conservative. -/
theorem incomplete {N K m : ℕ} {w : Ω → ℝ} (hw : ∀ z, 0 ≤ w z)
    (full seen : Ω → ℕ) (sub : ∀ z, seen z ≤ full z)
    (law : ∀ k, weight w (fun z => k ≤ full z) =
      (hgTail N K m k : ℝ) / N.choose m)
    (positive : 0 < N.choose m)
    (miss : Ω → Prop)
    (check : ∀ z, miss z → 280 * hgTail N K m (seen z) ≤ N.choose m) :
    weight w miss ≤ 1/280 := by
  apply tail_inversion w hw seen miss _ (by norm_num)
  intro z bad
  have incl : weight w (fun t => seen z ≤ seen t) ≤ weight w (fun t => seen z ≤ full t) := by
    unfold weight
    apply sum_le_sum
    intro t _
    by_cases good : seen z ≤ seen t
    · simp [good,good.trans (sub t)]
    · simp only [ite_eq_right good]
      split
      · exact hw t
      · exact le_rfl
  apply incl.trans
  rw [law, div_le_div_iff₀ (by exact_mod_cast positive) (by norm_num), one_mul, mul_comm]
  exact_mod_cast check z bad

/-- The four fixed-record tails and ten process tails need no independence. -/
theorem simultaneous {w : Ω → ℝ} (hw : ∀ z, 0 ≤ w z)
    (bad : Fin 14 → Ω → Prop) (failure : Ω → Prop)
    (cover : ∀ z, failure z → ∃ i, bad i z)
    (tails : ∀ i, weight w (bad i) ≤ 1/280) :
    weight w failure ≤ 1/20 := by
  apply (finite_cover w hw failure bad cover).trans
  apply le_trans (sum_le_sum (fun i _ => tails i))
  norm_num

end Axiom.Verification
