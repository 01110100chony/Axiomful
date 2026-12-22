module

public import Axiom.AdaptiveRisk

/- A finite product distribution, including zero-probability atoms. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Generator
open Finset Axiom.Adaptive
open scoped Classical

variable {I X : Type} [Fintype I] [DecidableEq I] [Fintype X]

noncomputable def product (p : I → X → ℝ) (x : I → X) := ∏ i, p i (x i)

omit [Fintype X] in
theorem product_nonneg {p : I → X → ℝ} (h : ∀ i u, 0 ≤ p i u) (x : I → X) :
    0 ≤ product p x := by
  unfold product
  induction (univ : Finset I) using Finset.induction_on with
  | empty => simp
  | @insert i s hi ih =>
    rw [prod_insert hi]
    exact mul_nonneg (h i _) ih

theorem product_total {p : I → X → ℝ} (h : ∀ i, ∑ u, p i u = 1) :
    ∑ x, product p x = 1 := by
  unfold product
  rw [← Fintype.prod_sum (κ := fun _ : I => X) p]
  simp [h]

/-- Replace one coordinate, returning its old value in the spare slot. -/
def exchange (s : I) : ((I → X) × X) ≃ ((I → X) × X) where
  toFun t := (Function.update t.1 s t.2, t.1 s)
  invFun t := (Function.update t.1 s t.2, t.1 s)
  left_inv t := by simp
  right_inv t := by simp

omit [Fintype X] in
theorem exchange_mass (p : I → X → ℝ) (s : I) (x : I → X) (y : X) :
    product p (Function.update x s y) * p s (x s) = product p x * p s y := by
  have e : (∏ j ∈ univ.erase s, p j (Function.update x s y j)) =
      ∏ j ∈ univ.erase s, p j (x j) := by
    apply prod_congr rfl
    intro j hj
    rw [Function.update_of_ne (mem_erase.mp hj).1]
  unfold product
  rw [← prod_erase_mul univ (fun i => p i (Function.update x s y i)) (mem_univ s),
    ← prod_erase_mul univ (fun i => p i (x i)) (mem_univ s), e, Function.update_self]
  ring

/-- An event ignoring s factors from any event on coordinate s. -/
theorem separate {p : I → X → ℝ} (h : ∀ i, ∑ u, p i u = 1) (s : I)
    (A : (I → X) → Prop) (B : X → Prop)
    (ignore : ∀ x y, A (Function.update x s y) = A x) :
    weight (product p) (fun x => A x ∧ B (x s)) =
      weight (product p) A * weight (p s) B := by
  let f (t : (I → X) × X) := if A t.1 ∧ B t.2 then product p t.1 * p s t.2 else 0
  have e := Equiv.sum_comp (exchange s) f
  rw [Fintype.sum_prod_type, Fintype.sum_prod_type] at e
  calc
    _ = ∑ x, ∑ y, f (exchange s (x,y)) := by
      unfold weight
      apply sum_congr rfl
      intro x _
      simp only [f, exchange, Equiv.coe_fn_mk, ignore, exchange_mass]
      by_cases ha : A x ∧ B (x s)
      · simp [ha, ← mul_sum, h]
      · simp [ha]
    _ = ∑ x, ∑ y, f (x,y) := e
    _ = _ := by
      unfold weight
      rw [sum_mul]
      apply sum_congr rfl
      intro x _
      rw [mul_sum]
      apply sum_congr rfl
      intro y _
      by_cases ha : A x <;> by_cases hb : B y <;> simp [f,ha,hb]

theorem marginal_event {p : I → X → ℝ} (h : ∀ i, ∑ u, p i u = 1)
    (s : I) (B : X → Prop) :
    weight (product p) (fun x => B (x s)) = weight (p s) B := by
  have e := separate h s (fun _ => True) B (fun _ _ => rfl)
  have unit : weight (product p) (fun _ => True) = 1 := by
    simpa [weight] using product_total h
  rw [unit, one_mul] at e
  simpa only [true_and] using e

theorem independent_label {p : I → X → ℝ} (h : ∀ i, ∑ u, p i u = 1)
    {Z : Type} (s : I) (label : (I → X) → Z) (K : X → ℕ)
    (ignore : ∀ x y, label (Function.update x s y) = label x) :
    Independent (product p) label (fun x => K (x s)) := by
  intro z j
  rw [marginal_event h s (fun y => K y = j)]
  exact separate h s (fun x => label x = z) (fun y => K y = j)
    (fun x y => by rw [ignore])

end Axiom.Generator
