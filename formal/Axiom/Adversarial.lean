module

public import Axiom.Examples

@[expose] public section
set_option autoImplicit false
set_option maxRecDepth 4096
set_option maxHeartbeats 4000000

namespace Axiom.Adversarial
open Certificate

/-- An unused column with full support and a target exactly at the threshold. -/
def endpoint : Certificate 2 2 where
  box := ⟨1, 1, fun _ _ => 0, fun _ _ => 1, fun _ => 0, fun _ => 1⟩
  witness := fun i j => if i = 0 ∧ j = 1 then 1 else 0
  spare := fun i _ => if i = 0 then 1 else 0
  denominator := 1
  plus := ⟨fun _ _ => 0, fun _ _ => 0, fun _ => 0, fun _ => 0⟩
  minus := ⟨fun _ _ => 0, fun _ _ => 0, fun _ => 0, fun _ => 0⟩
  lowerRaw := 0
  negUpperRaw := -1

theorem endpoint_ok : endpoint.Valid := by decide +kernel

theorem lower_equality : endpoint.decideAt 0 1 = .inconclusive := by decide +kernel
theorem upper_equality : endpoint.decideAt 1 1 = .atOrBelow := by decide +kernel
theorem reject_zero_denominator : ¬ ({ endpoint with denominator := 0 } : Certificate 2 2).Valid := by decide +kernel
theorem reject_zero_mass : ¬ ({ endpoint with witness := fun _ _ => 0 } : Certificate 2 2).Valid := by decide +kernel
theorem reject_high_lower : ¬ ({ endpoint with lowerRaw := 1 } : Certificate 2 2).Valid := by decide +kernel
theorem reject_low_upper : ¬ ({ endpoint with negUpperRaw := 0 } : Certificate 2 2).Valid := by decide +kernel
theorem reject_empty_support : ¬ ({ endpoint with spare := fun _ _ => 0 } : Certificate 2 2).Valid := by decide +kernel
theorem reject_negative_multiplier : ¬ ({ endpoint with plus :=
    {endpoint.plus with a := fun _ _ => -1} } : Certificate 2 2).Valid := by decide +kernel

def impossible : Certificate 2 2 :=
  { endpoint with box := {endpoint.box with hi := fun _ j => if j = 0 then 0 else 1} }

-- Primal inequalities alone cannot detect an impossible zero-mass column.
theorem invisible_column : WitnessOK impossible.box impossible.witness := by decide +kernel
theorem reject_impossible_column : ¬ impossible.Valid := by decide +kernel

end Axiom.Adversarial
