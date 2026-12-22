module

public import Axiom.Spending
public import Axiom.Strata

@[expose] public section
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 5000000
namespace Axiom.Adaptive.Controls
open Axiom.Binomial

/-- Number of length-11 fair-coin paths rejected at either of two looks.
    The initial block has five tosses and the additional block has six.
    The weight of the pair (j,k) is choose(5,j) choose(6,k). -/
def rejected (den : ℕ) : ℕ :=
  ((List.range 6).map fun j =>
    ((List.range 7).map fun k =>
      if tail 5 1 1 j * den ≤ 2^5 ∨ tail 11 1 1 (j+k) * den ≤ 2^11
      then Nat.choose 5 j * Nat.choose 6 k else 0).sum).sum

theorem naive_reuse : rejected 20 = 109 ∧ 2^11 < rejected 20 * 20 := by decide +kernel
theorem two_looks : rejected 40 = 12 ∧ rejected 40 * 20 ≤ 2^11 := by decide +kernel

theorem symmetric : ticks false 16384 8192 = 25 := by decide +kernel
theorem weighted_measure : ticks true 8192 16384 = 49 := by decide +kernel
theorem weighted_calibrate : ticks true 16384 8192 = 1 := by decide +kernel
theorem balanced : ticks true 16383 8192 = 25 := by decide +kernel

theorem main_sizes : extend true (none : Stream 4) = true ∧
    extend false (none : Stream 4) = false := by decide +kernel

theorem column_sizes : extend true (some (2 : Fin 4)) = false ∧
    extend false (some (2 : Fin 4)) = true := by decide +kernel

/-- Choosing the label from the protected observation can violate factorization. -/
theorem self_selection :
    ¬ Independent (fun _ : Bool => (1/2 : ℝ)) id (fun o => if o then 1 else 0) := by
  intro h
  have e := h true 1
  simp [weight, part] at e

end Axiom.Adaptive.Controls
