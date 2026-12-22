module

public import Axiom.Challenge

/- One precommitted split. The tag and source marginals need no independence
   across streams. The probability of issuing a decision is never a divisor. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Challenge
open Finset Axiom.Binomial Axiom.Adaptive Axiom.Paired Axiom.Recognition
open scoped Classical

def cost (j : Probe) : ℕ := if j = 2 then 2 else 4

theorem tag_budget : ∑ j, budget (cost j) 1000 = 1/100 := by
  norm_num [Probe,Fin.sum_univ_succ,cost,budget]

theorem source_budget : ∑ i, 2 * budget (Recognition.ticks i) 1000 = 1/25 := by
  norm_num [Channel,Fin.sum_univ_succ,Recognition.ticks,budget]

structure Run (Ω : Type) where
  size : Channel → ℕ
  n : ℕ
  count : Channel → Ω → ℕ
  hits : Probe → Ω → ℕ
  bands : Ω → Channel → Band
  lower : Ω → Probe → ℤ
  cap : Ω → ℝ
  issued : Ω → Prop

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {p : Channel → ℝ} {f : Probe → ℝ}
  {S : Run Ω} {x r d : ℝ}

noncomputable def limit (S : Run Ω) (z : Ω) (j : Probe) :=
  (S.lower z j : ℝ) / (grid : ℝ)

structure VerifiedRun (S : Run Ω) (w : Ω → ℝ) (p : Channel → ℝ) (f : Probe → ℝ) : Prop where
  nonneg : ∀ z, 0 ≤ w z
  law : ∀ i, Marginal w (S.count i) (S.size i) (p i)
  probe : ∀ j, Marginal w (S.hits j) S.n (f j)
  valid : ∀ z, S.issued z → ∀ i, (box (S.bands z i)).Valid
  tails : ∀ i z, S.issued z → Checks (S.size i) (S.count i z) (Recognition.ticks i) 1000
    grid (S.bands z i).left (S.bands z i).right
  one : ∀ j z, S.issued z → Endpoint S.n (S.hits j z) (cost j) 1000 grid (S.lower z j)
  checked : ∀ z, S.issued z → Accepts (1-limit S z 0) (1-limit S z 1)
    (limit S z 2) (S.cap z)

def failTag (S : Run Ω) (f : Probe → ℝ) (j : Probe) (z : Ω) :=
  S.issued z ∧ (grid : ℝ) * f j < (S.lower z j : ℝ)

theorem tag_side (ok : VerifiedRun S w p f) (j : Probe) :
    weight w (failTag S f j) ≤ budget (cost j) 1000 := by
  exact side_risk ok.nonneg (ok.probe j) (by unfold cost; split <;> decide)
    (fun _ => grid) (fun z => S.lower z j) S.issued (ok.one j)

def safe (S : Run Ω) (r d : ℝ) (z : Ω) := r ≤ S.cap z ∧ d ≤ S.cap z

theorem tag_risk (ok : VerifiedRun S w p f) (link : Linked p f x r d) :
    weight w (fun z => S.issued z ∧ ¬ safe S r d z) ≤ 1/100 := by
  apply le_trans (finite_cover w ok.nonneg _ (failTag S f) ?_)
  · rw [← tag_budget]
    exact sum_le_sum fun j _ => tag_side ok j
  · intro z bad
    by_contra none
    have lower : ∀ j, limit S z j ≤ f j := by
      intro j
      have g : 0 < (grid : ℝ) := Int.cast_pos.mpr (by decide)
      unfold limit
      rw [div_le_iff₀ g,mul_comm]
      exact le_of_not_gt (fun h => none ⟨j,bad.1,h⟩)
    have a := ok.checked z bad.1
    apply bad.2
    exact ⟨transfer_bound link.c a (le_max_of_le_left (sub_le_sub_left (lower 0) _)) (lower 2),
      transfer_bound link.b a (le_max_of_le_right (sub_le_sub_left (lower 1) _)) (lower 2)⟩

def failSource (S : Run Ω) (p : Channel → ℝ) (i : Channel) (z : Ω) :=
  S.issued z ∧ ¬ (S.bands z i).Has (p i)

theorem source_risk (ok : VerifiedRun S w p f) :
    weight w (fun z => S.issued z ∧ ¬ Reliable (S.bands z) p) ≤ 1/25 := by
  apply le_trans (finite_cover w ok.nonneg _ (failSource S p) ?_)
  · rw [← source_budget]
    apply sum_le_sum
    intro i _
    have lt : Recognition.ticks i < 1000 := lt_trans (tick_bound i) (by decide)
    have risk := both_sides ok.nonneg (ok.law i) lt (fun _ => grid)
      (fun z => (S.bands z i).left) (fun z => (S.bands z i).right) S.issued (ok.tails i)
    unfold failSource
    simpa only [inside_iff] using risk
  · intro z bad
    by_contra none
    apply bad.2
    apply on_coverage (ok.valid z bad.1)
    intro i
    by_contra miss
    exact none ⟨i,bad.1,miss⟩

def validResult (S : Run Ω) (x r d : ℝ) (z : Ω) :=
  safe S r d z ∧ (estimate (S.bands z) (S.cap z)).Has x ∧
    Certificate.Consistent (report (estimate (S.bands z) (S.cap z))) x (1/2)

theorem joint_risk (ok : VerifiedRun S w p f) (link : Linked p f x r d) :
    weight w (fun z => S.issued z ∧ ¬ validResult S x r d z) ≤ 1/20 := by
  let bad : Bool → Ω → Prop
    | true => fun z => S.issued z ∧ ¬ safe S r d z
    | false => fun z => S.issued z ∧ ¬ Reliable (S.bands z) p
  apply le_trans (finite_cover w ok.nonneg _ bad ?_)
  · rw [Fintype.sum_bool]
    exact (add_le_add (tag_risk ok link) (source_risk ok)).trans (by norm_num)
  · intro z fail
    by_cases h : safe S r d z
    · refine ⟨false,fail.1,?_⟩
      intro good
      exact fail.2 ⟨h,good x (S.cap z) (model link h.1 h.2 (ok.checked z fail.1).1)⟩
    · exact ⟨true,fail.1,h⟩

end Axiom.Challenge
