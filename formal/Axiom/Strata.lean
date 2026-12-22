module

public import Axiom.Coverage

/- For a fixed stream, condition only on its own priority label. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Adaptive
open Finset Axiom.Binomial
open scoped Classical
variable {Ω Z : Type} [Fintype Ω] {w : Ω → ℝ} {label : Ω → Z}

theorem event_mono (hw : ∀ o, 0 ≤ w o) {A B : Ω → Prop} (h : ∀ o, A o → B o) :
    weight w A ≤ weight w B := by
  unfold weight
  apply sum_le_sum
  intro o _
  by_cases ha : A o
  · simp [ha, h o ha]
  · simp only [ha, ↓reduceIte]
    split
    · exact hw o
    · exact le_rfl

noncomputable def part (w : Ω → ℝ) (label : Ω → Z) (z : Z) :=
  weight w (fun o => label o = z)

noncomputable def given (w : Ω → ℝ) (label : Ω → Z) (z : Z) (o : Ω) :=
  if label o = z then w o / part w label z else 0

theorem partition_weight [Fintype Z] (w : Ω → ℝ) (label : Ω → Z) (A : Ω → Prop) :
    (∑ z, weight w (fun o => label o = z ∧ A o)) = weight w A := by
  unfold weight
  rw [sum_comm]
  apply sum_congr rfl
  intro o _
  by_cases ha : A o <;> simp [ha]

theorem part_sum [Fintype Z] (label : Ω → Z) (h : ∑ o, w o = 1) : ∑ z, part w label z = 1 := by
  simp [part, weight, sum_comm, h]

theorem part_nonneg (hw : ∀ o, 0 ≤ w o) (label : Ω → Z) (z : Z) :
    0 ≤ part w label z := by
  apply sum_nonneg
  intro o _
  split
  · exact hw o
  · exact le_rfl

theorem given_nonneg (hw : ∀ o, 0 ≤ w o) (label : Ω → Z) (z : Z) (o : Ω) :
    0 ≤ given w label z o := by
  unfold given
  split
  · exact div_nonneg (hw o) (part_nonneg hw label z)
  · exact le_rfl

theorem given_weight (w : Ω → ℝ) (label : Ω → Z) (z : Z) (A : Ω → Prop) :
    weight (given w label z) A =
    weight w (fun o => label o = z ∧ A o) / part w label z := by
  unfold weight
  rw [Finset.sum_div]
  apply sum_congr rfl
  intro o _
  by_cases ha : A o <;> by_cases hz : label o = z <;> simp [given,ha,hz]

/-- A separate conditioning argument for each protected stream. -/
theorem integrate [Fintype Z] (hw : ∀ o, 0 ≤ w o) (ht : ∑ o, w o = 1)
    (label : Ω → Z) (A : Z → Ω → Prop) (r : ℝ)
    (bound : ∀ z, 0 < part w label z → weight (given w label z) (A z) ≤ r) :
    weight w (fun o => A (label o) o) ≤ r := by
  rw [← partition_weight w label, ← one_mul r, ← part_sum label ht, sum_mul]
  apply sum_le_sum
  intro z _
  rcases (part_nonneg hw label z).eq_or_lt with he | hp
  · rw [← he, zero_mul, he]
    exact event_mono hw (fun _ ho => ho.1)
  · have eq : (fun o => label o = z ∧ A (label o) o) =
        (fun o => label o = z ∧ A z o) := by
      funext o
      by_cases hz : label o = z <;> simp [hz]
    have hb := bound z hp
    rw [given_weight, div_le_iff₀ hp, mul_comm r] at hb
    rw [eq]
    exact hb

/-- Independence is required only between this label and this potential count.
    Independence across categories or between actions is unnecessary. -/
def Independent (w : Ω → ℝ) (label : Ω → Z) (K : Ω → ℕ) :=
  ∀ z j, weight w (fun o => label o = z ∧ K o = j) =
    part w label z * weight w (fun o => K o = j)

theorem independent_constant (z : Z) (ht : ∑ o, w o = 1) (K : Ω → ℕ) :
    Independent w (fun _ => z) K := by
  intro t j
  by_cases h : z = t
  · subst t
    have same : (fun o => z = z ∧ K o = j) = (fun o => K o = j) := by
      funext o
      simp
    have one : part w (fun _ => z) z = 1 := by simp [part, weight, ht]
    rw [same, one, one_mul]
  · simp [part, weight, h]

/-- Any priority computed from independent external data preserves the required law. -/
theorem independent_map [Fintype Z] {Y : Type} {K : Ω → ℕ}
    (h : Independent w label K) (f : Z → Y) :
    Independent w (fun o => f (label o)) K := by
  intro y j
  change weight w (fun o => f (label o) = y ∧ K o = j) =
    weight w (fun o => f (label o) = y) * weight w (fun o => K o = j)
  rw [← partition_weight w label (fun o => f (label o) = y ∧ K o = j),
    ← partition_weight w label (fun o => f (label o) = y), sum_mul]
  apply sum_congr rfl
  intro z _
  by_cases hz : f z = y
  · have eq : ∀ A : Ω → Prop, (fun o => label o = z ∧ f (label o) = y ∧ A o) =
        (fun o => label o = z ∧ A o) := by
      intro A
      funext o
      by_cases he : label o = z <;> simp [he,hz]
    have eq' : (fun o => label o = z ∧ f (label o) = y) = (fun o => label o = z) := by
      funext o
      by_cases he : label o = z <;> simp [he,hz]
    rw [eq (fun o => K o = j), eq']
    exact h z j
  · have no (o : Ω) : ¬ (label o = z ∧ f (label o) = y) := by
      rintro ⟨e,v⟩
      exact hz (e ▸ v)
    simp [weight, ← and_assoc, no]

theorem given_marginal {K : Ω → ℕ} {n : ℕ} {p : ℝ}
    (hm : Marginal w K n p) (hi : Independent w label K)
    {z : Z} (hp : 0 < part w label z) : Marginal (given w label z) K n p := by
  refine ⟨hm.unit, hm.support, ?_⟩
  intro j hj
  rw [given_weight, hi, mul_comm, mul_div_cancel_right₀ _ hp.ne', hm.law j hj]

end Axiom.Adaptive
