module

public import Axiom.Binary

/- The one-tick test certifies grid optimality relative to a given tail budget. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Binary
open Axiom.Paired Axiom.Binomial Axiom.Recognition

variable {n k u v r s : ℕ} {D L H : ℤ}

theorem grid_test (hd : 0 < D) (hl : 0 ≤ L) (hh : L ≤ D)
    (hr : u < v) (hk : k ≤ n) :
    Endpoint n k u v D L ↔ L = 0 ∨ prob n k ((L : ℝ)/D) ≤ budget u v := by
  constructor
  · rintro ⟨a,b,rfl,rfl,pos,h⟩
    push_cast
    rw [Nat.cast_eq_zero]
    exact (grid_iff _ pos hr (by positivity) hk).mp h
  · intro h
    let a := L.toNat
    let b := (D-L).toNat
    have ha : (a : ℤ) = L := Int.toNat_of_nonneg hl
    have hb : (b : ℤ) = D-L := Int.toNat_of_nonneg (sub_nonneg.mpr hh)
    have he : D = ((a+b : ℕ) : ℤ) := by rw [Nat.cast_add,ha,hb]; ring
    have pos : 0 < a+b := by omega
    refine ⟨a,b,he,ha.symm,pos,?_⟩
    apply (grid_iff _ pos hr (by positivity) hk).mpr
    rw [he,← ha] at h
    push_cast at h
    rw [Nat.cast_eq_zero] at h
    exact h

/-- A tail accepted on a smaller budget cannot extend beyond the final tick
    accepted on the larger budget. This includes the zero-success boundary. -/
theorem tightest (hk : k ≤ n) (small : u < v) (large : r < s)
    (order : budget u v ≤ budget r s) (ok : Endpoint n k u v D H)
    (lo : 0 ≤ L) (next : ¬ Endpoint n k r s D (L+1)) : H ≤ L := by
  obtain ⟨a,b,hD,hH,hpos,_⟩ := id ok
  have hd : 0 < D := by omega
  have hh : H ≤ D := by omega
  by_contra! h
  have step : L+1 ≤ H := by omega
  apply next
  apply (grid_test hd (by omega) (step.trans hh) large hk).mpr
  rcases (grid_test hd (by omega) hh small hk).mp ok with hz | hp
  · omega
  have pos : (0 : ℝ) < D := by exact_mod_cast hd
  right
  apply le_trans _ (hp.trans order)
  apply prob_mono
  · positivity
  · exact div_le_div_of_nonneg_right (by exact_mod_cast step) pos.le
  · exact (div_le_one pos).mpr (by exact_mod_cast hh)

def Last (n k u v : ℕ) (b : Band) : Prop :=
  Checks n k u v grid b.left b.right ∧
  ¬ Endpoint n k u v grid (b.left+1) ∧ ¬ Endpoint n (n-k) u v grid (grid-b.right+1)

theorem band_nested {old new : Band} (hk : k ≤ n) (hv : u < v)
    (before : Checks n k u (v*12) grid old.left old.right) (after : Last n k u (v*6) new) :
    ∀ x, (box new).Has x → (box old).Has x := by
  have vs : u < v*12 := by omega
  have vl : u < v*6 := by omega
  have posv : 0 < v := by omega
  have order : budget u (v*12) ≤ budget u (v*6) := by
    unfold budget
    apply div_le_div_of_nonneg_left (by positivity) (by positivity)
    exact_mod_cast (show v*6 ≤ v*12 by omega)
  have nn {a l : ℕ} {t : ℤ} (h : Endpoint n a u l grid t) : 0 ≤ t := by
    obtain ⟨_,_,_,rfl,_,_⟩ := h
    positivity
  have left := tightest hk vs vl order before.1 (nn after.1.1) after.2.1
  have right := tightest (Nat.sub_le n k) vs vl order before.2 (nn after.1.2) after.2.2
  have high : new.right ≤ old.right := by omega
  have pos : 0 ≤ (grid : ℝ) := by unfold grid; norm_num
  intro x inside
  exact ⟨le_trans (div_le_div_of_nonneg_right (Int.cast_le.mpr left) pos) inside.1,
    le_trans inside.2 (div_le_div_of_nonneg_right (Int.cast_le.mpr high) pos)⟩

end Axiom.Binary
