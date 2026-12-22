module

public import Axiom.BlindIdentity

@[expose] public section
set_option autoImplicit false
namespace Axiom.Blind
open Finset Axiom.Temporal Axiom.Sequential Axiom.Paired
open scoped Classical

/-- Counts of zero readouts. C and D are prepared as states zero and one. -/
structure Counts where
  q : Fin 7
  a : Fin 2
  b : Fin 2
  c : Fin 2
  d : Fin 2

def signal (z : Counts) : ℤ := (z.q.val : ℤ) - 3 * ((z.c.val : ℤ) + z.d.val)

def difference (j : Bool) (z : Counts) : ℤ :=
  if j then (z.c.val : ℤ) - z.a.val else (z.d.val : ℤ) - z.b.val

theorem signal_bounds (z : Counts) : -6 ≤ signal z ∧ signal z ≤ 6 := by
  unfold signal
  omega

theorem difference_bounds (j : Bool) (z : Counts) :
    -1 ≤ difference j z ∧ difference j z ≤ 1 := by
  unfold difference
  split <;> omega

variable {X : Type} [Fintype X] {p : List X → X → ℝ}
variable (r : List X → X → Counts)

def score (h : List X) (z : X) := signal (r h z)

structure Shared (p : List X → X → ℝ) (x : ℝ) : Prop where
  mix : ∀ h, mean (p h) (fun z => ((r h z).q.val : ℝ)) =
    6 * readout x (mean (p h) (fun z => ((r h z).c.val : ℝ)))
      (mean (p h) (fun z => ((r h z).d.val : ℝ)))
  contrast : ∀ h, mean (p h) (fun z => ((r h z).d.val : ℝ)) ≤
    mean (p h) (fun z => ((r h z).c.val : ℝ))

theorem signal_mean {x : ℝ} (law : Shared r p x) (h : List X) :
    mean (p h) (realScore (score r) h) = 6*(x-1/2) *
      (mean (p h) (fun z => ((r h z).c.val : ℝ)) -
       mean (p h) (fun z => ((r h z).d.val : ℝ))) := by
  have linear : mean (p h) (realScore (score r) h) =
      mean (p h) (fun z => ((r h z).q.val : ℝ)) - 3 *
      (mean (p h) (fun z => ((r h z).c.val : ℝ)) +
       mean (p h) (fun z => ((r h z).d.val : ℝ))) := by
    unfold mean
    rw [← sum_add_distrib, mul_sum, ← sum_sub_distrib]
    apply sum_congr rfl
    intro z _
    simp [realScore, score, signal]
    ring
  rw [linear, law.mix, readout]
  ring

theorem signal_sign {x : ℝ} (law : Shared r p x) : Sign p (realScore (score r)) x := by
  intro h
  rw [signal_mean r law]
  constructor
  · intro low
    exact mul_nonpos_of_nonpos_of_nonneg
      (mul_nonpos_of_nonneg_of_nonpos (by norm_num) (sub_nonpos.mpr low))
      (sub_nonneg.mpr (law.contrast h))
  · intro hi
    exact mul_nonneg (mul_nonneg (by norm_num) (sub_nonneg.mpr hi.le))
      (sub_nonneg.mpr (law.contrast h))

def release (supported alert : Bool) (evidence : Stop) : Stop :=
  if supported && !alert then evidence else none

theorem unsupported (alert : Bool) (evidence : Stop) : release false alert evidence = none := by
  simp [release]

theorem veto (supported : Bool) (evidence : Stop) : release supported true evidence = none := by
  simp [release]

/-- Withholding any subset of candidate answers cannot increase unconditional risk. -/
theorem released_risk {x : ℝ} (k : Kernel p) (law : Shared r p x)
    (supported alert : List X → Bool) (n : ℕ) :
    Sequential.mass p (fun h => ¬ Certificate.Consistent
      (verdict (release (supported h) (alert h) (scan (score r) h).seen)) x (1/2)) n [] ≤ 1/20 := by
  have hs : ∀ h z, -8 ≤ realScore (score r) h z ∧ realScore (score r) h z ≤ 8 := by
    intro h z
    unfold realScore score
    have e : -8 ≤ signal (r h z) ∧ signal (r h z) ≤ 8 := by
      have := signal_bounds (r h z)
      omega
    exact_mod_cast e
  apply le_trans _ (integer_stopping (score r) k hs (signal_sign r law) n)
  apply mass_mono k
  intro h bad
  unfold release at bad
  split at bad
  · exact bad
  · exact (bad trivial).elim

end Axiom.Blind
