module

public import Axiom.Model

/- A spare stochastic column inside each response box handles zero mass. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom
open Finset
variable {m n : ℕ} {b : Box m n}

abbrev SupportOK (b : Box m n) (spare : Table m n ℤ) : Prop :=
  (∀ i j, 0 ≤ spare i j ∧ b.lo i j ≤ spare i j ∧ spare i j ≤ b.hi i j) ∧
  ∀ j, isum (fun i => spare i j) = b.grid

theorem spare_columns {spare : Table m n ℤ} (hd : 0 < b.grid) (ok : SupportOK b spare) :
    ∃ S : Table m n ℝ, (∀ i j, 0 ≤ S i j) ∧ (∀ j, ∑ i, S i j = 1) ∧
      ∀ i j, (b.lo i j : ℝ) ≤ b.grid * S i j ∧ (b.grid : ℝ) * S i j ≤ b.hi i j := by
  have hg : 0 < (b.grid : ℝ) := Int.cast_pos.mpr hd
  refine ⟨fun i j => (spare i j : ℝ) / b.grid, ?_, ?_, ?_⟩
  · exact fun i j => div_nonneg (Int.cast_nonneg (ok.1 i j).1) hg.le
  · intro j
    rw [← sum_div, ← cast_isum, ok.2, div_self hg.ne']
  · intro i j
    rw [mul_div_cancel₀ _ hg.ne']
    exact ⟨Int.cast_le.mpr (ok.1 i j).2.1, Int.cast_le.mpr (ok.1 i j).2.2⟩

theorem realize {w : Table m n ℤ} {z : Table m n ℝ}
    (hd : 0 < b.grid) (ok : SupportOK b w) (h : Feasible b z) :
    ∃ R x, Covered b R x ∧ ∀ i j, joint R x i j = z i j / mass z := by
  obtain ⟨S, hn, hs, hb⟩ := spare_columns hd ok
  let x := fun j => col z j / mass z
  let R := fun i j => if col z j = 0 then S i j else z i j / col z j
  have nn : ∀ j, 0 ≤ col z j := fun j => sum_nonneg fun i _ => h.nonneg i j
  have hj : ∀ i j, joint R x i j = z i j / mass z := by
    intro i j
    unfold joint R x
    split
    · rename_i hz
      have hle : z i j ≤ col z j :=
        single_le_sum (f := fun k => z k j) (fun k _ => h.nonneg k j) (mem_univ _)
      have zero := le_antisymm (hle.trans hz.le) (h.nonneg i j)
      rw [hz, zero, zero_div, mul_zero]
    · rename_i hz
      rw [← mul_div_assoc, div_mul_cancel₀ _ hz]
  refine ⟨R,x,?_,hj⟩
  constructor
  · exact fun j => div_nonneg (nn j) h.positive.le
  · unfold x
    rw [← sum_div]
    exact div_self h.positive.ne'
  · intro i j
    unfold R
    split
    · exact hn i j
    · exact div_nonneg (h.nonneg i j) (nn j)
  · intro j
    by_cases hz : col z j = 0
    · simpa only [R, hz, ite_true] using hs j
    · simp only [R, ite_eq_right hz, ← sum_div]
      exact div_self hz
  · intro i j
    unfold R
    split
    · exact hb i j
    · rename_i hz
      have pos := lt_of_le_of_ne (nn j) (Ne.symm hz)
      rw [← mul_div_assoc, le_div_iff₀ pos, div_le_iff₀ pos]
      exact h.response i j
  · intro i
    change (b.left i : ℝ) ≤ b.grid * ∑ j, joint R x i j ∧
      (b.grid : ℝ) * ∑ j, joint R x i j ≤ b.right i
    simp only [hj, ← sum_div]
    rw [← mul_div_assoc, le_div_iff₀ h.positive, div_le_iff₀ h.positive]
    exact h.measured i

end Axiom
