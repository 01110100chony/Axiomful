module

public import Axiom.SequentialInteger

/- A schedule may include independent analysis coins. The record retains even the
   private labels. Per-slot replacement toward zero precedes an identity readout. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Blind
open Finset Axiom.Generator
open scoped Classical

inductive Role where
  | main | a | b | c | d
  deriving DecidableEq

def rate (x delta recognition : ℝ) : Role → ℝ
  | .main => x + (1-x)*delta
  | .a | .c => 1
  | .b => 0
  | .d => (1-recognition)*delta

def bit (q : ℝ) (zero : Bool) := if zero then q else 1-q

variable {S I : Type} [Fintype I] (w : S → ℝ) (roles : S → I → Role)

noncomputable def observed (x delta recognition : ℝ) (z : S × (I → Bool)) :=
  w z.1 * ∏ i, bit (rate x delta recognition (roles z.1 i)) (z.2 i)

theorem same_records (x delta recognition : ℝ)
    (hidden : recognition = 1 ∨ ∀ s i, roles s i ≠ .d) :
    observed w roles x delta recognition =
    observed w roles (x+(1-x)*delta) 0 0 := by
  funext z
  unfold observed
  congr 1
  apply prod_congr rfl
  intro i _
  congr 1
  cases e : roles z.1 i <;> simp [rate]
  rcases hidden with yes | absent
  · simp [yes]
  · exact (absent _ _ e).elim

theorem original_pair (recognition : ℝ)
    (absent : ∀ s i, roles s i ≠ .d) :
    observed w roles (1/2) (1/10) recognition = observed w roles (11/20) 0 0 := by
  rw [same_records w roles _ _ _ (Or.inr absent)]
  norm_num

theorem recognized_pair :
    observed w roles (1/2) (1/10) 1 = observed w roles (11/20) 0 0 := by
  rw [same_records w roles _ _ _ (Or.inl rfl)]
  norm_num

/-- Partial recognition can imitate weaker replacement and a source above the cut,
    even though the visible and hidden controls are distinguishable in both worlds. -/
theorem partial_pair :
    observed w roles (1/2) (1/10) (3/4) = observed w roles (7/13) (1/40) 0 := by
  have rates : rate (1/2) (1/10) (3/4) = rate (7/13) (1/40) 0 := by
    funext j
    cases j <;> norm_num [rate]
  unfold observed
  rw [rates]

theorem hidden_difference {delta recognition : ℝ} (positive : 0 < delta)
    (blind : recognition < 1) :
    rate (11/20) 0 0 .d < rate (1/2) delta recognition .d := by
  simp only [rate, mul_zero]
  exact mul_pos (sub_pos.mpr blind) positive

variable [Fintype S]

theorem normalized (hw : ∑ z, w z = 1) (x delta recognition : ℝ) :
    ∑ z, observed w roles x delta recognition z = 1 := by
  rw [Fintype.sum_prod_type]
  unfold observed
  apply Eq.trans _ hw
  apply sum_congr rfl
  intro s _
  change (∑ y : I → Bool, w s * ∏ i, bit (rate x delta recognition (roles s i)) (y i)) = w s
  rw [← mul_sum, ← Fintype.prod_sum (κ := fun _ : I => Bool)
    (fun i b => bit (rate x delta recognition (roles s i)) b)]
  simp [bit]

theorem power_limit (report : S × (I → Bool) → Prop)
    (controlled : weight (observed w roles (1/2) (1/10) 1) report ≤ 1/20) :
    weight (observed w roles (11/20) 0 0) report ≤ 1/20 := by
  rwa [recognized_pair] at controlled

theorem decision_limit (hw : ∀ z, 0 ≤ w z)
    (decide : S × (I → Bool) → Certificate.Verdict)
    (low : weight (observed w roles (1/2) (1/10) 1)
      (fun z => ¬ Certificate.Consistent (decide z) (1/2) (1/2)) ≤ 1/20)
    (high : weight (observed w roles (11/20) 0 0)
      (fun z => ¬ Certificate.Consistent (decide z) (11/20) (1/2)) ≤ 1/20) :
    weight (observed w roles (11/20) 0 0) (fun z => decide z ≠ .inconclusive) ≤ 1/10 := by
  rw [recognized_pair] at low
  have nonneg : ∀ z, 0 ≤ observed w roles (11/20) 0 0 z := by
    intro z
    apply mul_nonneg (hw _)
    let f (i : I) (b : Bool) := bit (rate (11/20) 0 0 (roles z.1 i)) b
    have pos : ∀ i b, 0 ≤ f i b := by
      intro i b
      unfold f
      cases roles z.1 i <;> cases b <;> norm_num [bit,rate]
    exact product_nonneg pos z.2
  have h := common_law_limit nonneg (fun _ => True) decide
    (a := 1/2) (b := 11/20) (t := 1/2) (α := 1/20) le_rfl (by norm_num)
    (by simpa using low) (by simpa using high)
  norm_num at h
  exact h

end Axiom.Blind
