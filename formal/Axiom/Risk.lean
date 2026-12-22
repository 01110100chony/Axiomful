module

public import Axiom.Certificate

/- Finite sample space. Tail error budgets are explicit assumptions. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom
open Finset
open scoped Classical
variable {Ω ι : Type} [Fintype Ω] [Fintype ι] {m n : ℕ}

noncomputable def weight (w : Ω → ℝ) (event : Ω → Prop) :=
  ∑ o, if event o then w o else 0

/-- No independence assumption. Each point charged on the left has at least
one nonnegative charge of the same size on the right. -/
theorem finite_cover (w : Ω → ℝ) (hw : ∀ o, 0 ≤ w o)
    (event : Ω → Prop) (bad : ι → Ω → Prop)
    (sub : ∀ o, event o → ∃ i, bad i o) :
    weight w event ≤ ∑ i, weight w (bad i) := by
  unfold weight
  rw [sum_comm (f := fun i o => if bad i o then w o else 0)]
  apply sum_le_sum
  intro o _
  have hn : ∀ i, 0 ≤ if bad i o then w o else 0 := by
    intro i
    split
    · exact hw o
    · exact le_rfl
  split
  · rename_i he
    obtain ⟨i, hi⟩ := sub o he
    have h := single_le_sum (f := fun j => if bad j o then w o else 0)
      (fun j _ => hn j) (mem_univ i)
    rw [ite_eq_left hi] at h
    exact h
  · exact sum_nonneg fun j _ => hn j

/-- Unconditional error of issued decisions. No division by the probability
of issuing a decision. For a probability interpretation the weights sum to one. -/
theorem false_decision_bound (w : Ω → ℝ) (hw : ∀ o, 0 ≤ w o)
    (c : Ω → Certificate m n) (R : Table m n ℝ) (x : Fin n → ℝ)
    (p q : ℤ) (hq : 0 < q) (issued : Ω → Prop)
    (valid : ∀ o, issued o → (c o).Valid)
    (bad : ι → Ω → Prop)
    (cover : ∀ o, issued o → (∀ i, ¬ bad i o) → Covered (c o).box R x)
    (rate : ι → ℝ) (α : ℝ)
    (tails : ∀ i, weight w (bad i) ≤ rate i)
    (budget : ∑ i, rate i ≤ α) :
    weight w (fun o => issued o ∧
      ¬ Certificate.Consistent ((c o).decideAt p q) (x (c o).box.target) ((p : ℝ) / q)) ≤ α := by
  apply le_trans _ budget
  apply le_trans _ (sum_le_sum (fun i _ => tails i))
  apply finite_cover w hw _ bad
  intro o ho
  by_contra no
  have good : ∀ i, ¬ bad i o := fun i hi => no ⟨i,hi⟩
  exact ho.2 (Certificate.sound (valid o ho.1) (cover o ho.1 good) p q hq)

/-- A failure implies a small inclusive tail for a fixed count statistic.
Choose the least observed count among failures. This also works for reflected counts. -/
theorem tail_inversion (w : Ω → ℝ) (hw : ∀ o, 0 ≤ w o)
    (k : Ω → ℕ) (bad : Ω → Prop) (δ : ℝ) (hd : 0 ≤ δ)
    (small : ∀ o, bad o → weight w (fun t => k o ≤ k t) ≤ δ) :
    weight w bad ≤ δ := by
  by_cases ex : ∃ o, bad o
  · have existsCount : ∃ a : ℕ, ∃ o, bad o ∧ k o = a := by
      obtain ⟨o,ho⟩ := ex
      exact ⟨k o,o,ho,rfl⟩
    obtain ⟨o,ho,he⟩ := Nat.find_spec existsCount
    apply le_trans _ (small o ho)
    unfold weight
    apply sum_le_sum
    intro t _
    by_cases ht : bad t
    · have inc : k o ≤ k t := by
        rw [he]
        exact Nat.find_min' existsCount ⟨t,ht,rfl⟩
      simp [ht,inc]
    · rw [ite_eq_right ht]
      split
      · exact hw t
      · exact le_rfl
  · have never : ∀ o, ¬ bad o := fun o ho => ex ⟨o,ho⟩
    simpa [weight,never] using hd

end Axiom
