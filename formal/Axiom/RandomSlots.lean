module

public import Axiom.Temporal

/- Uniform sampling of two distinct preparation slots, with eight remaining slots. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Temporal
open Finset Axiom.Adaptive
open scoped Classical

abbrev Slot := Fin 10

structure Record (X : Type) where
  first : X → Slot
  second : X → Slot
  distinct : ∀ z, first z ≠ second z
  zero : X → Slot → Prop

variable {X : Type} (r : Record X)

def unknown (t : Slot) (z : X) : Prop :=
  r.first z ≠ t ∧ r.second z ≠ t

noncomputable def hitsFor (role : Slot → X → Prop) (z : X) : ℝ :=
  ∑ t, if role t z ∧ r.zero z t then 1 else 0

noncomputable def score (z : X) : ℝ :=
  hitsFor r (unknown r) z - 4 * (hitsFor r (fun t u => r.first u = t) z +
    hitsFor r (fun t u => r.second u = t) z)

theorem unknown_count (z : X) :
    (∑ t, if unknown r t z then (1:ℝ) else 0) = 8 := by
  have tab (t : Slot) : (if unknown r t z then (1:ℝ) else 0) =
      1 - (if r.first z = t then 1 else 0) - (if r.second z = t then 1 else 0) := by
    have h := r.distinct z
    by_cases l : r.first z = t
    · have ne : r.second z ≠ t := fun e => h (l.trans e.symm)
      simp [unknown,l,ne]
    · by_cases v : r.second z = t <;> simp [unknown,l,v]
  simp_rw [tab]
  rw [sum_sub_distrib, sum_sub_distrib]
  norm_num [Slot]

theorem hits_range (role : Slot → X → Prop) (z : X) :
    0 ≤ hitsFor r role z ∧ hitsFor r role z ≤ ∑ t, if role t z then (1:ℝ) else 0 := by
  constructor
  · unfold hitsFor
    apply sum_nonneg
    intro t _
    split <;> norm_num
  · unfold hitsFor
    apply sum_le_sum
    intro t _
    by_cases e : role t z <;> by_cases h : r.zero z t <;> simp [e,h]

theorem score_range (z : X) : -8 ≤ score r z ∧ score r z ≤ 8 := by
  have q := hits_range r (unknown r) z
  rw [unknown_count] at q
  have a := hits_range r (fun t u => r.first u = t) z
  have b := hits_range r (fun t u => r.second u = t) z
  have single (u : Slot) (D : DecidablePred (fun t => u = t)) :
      (∑ t, @ite ℝ (u = t) (D t) 1 0) = 1 := by
    rw [sum_eq_single u]
    · simp
    · intro t _ ne
      exact ite_eq_right (Ne.symm ne)
    · simp
  have aux (f : X → Slot) : hitsFor r (fun t v => f v = t) z ≤ 1 := by
    apply le_trans (hits_range r (fun t v => f v = t) z).2
    exact (single (f z) _).le
  have c := aux r.first
  have d := aux r.second
  unfold score
  constructor <;> linarith

variable [Fintype X] {w : X → ℝ}

def UniformPair (w : X → ℝ) (f g : X → Slot) : Prop :=
  ∀ i j, weight w (fun z => f z = i ∧ g z = j) = if i = j then 0 else 1/90

theorem uniform_swap {f g : X → Slot} (u : UniformPair w f g) : UniformPair w g f := by
  intro i j
  have flip : (fun z => g z = i ∧ f z = j) = (fun z => f z = j ∧ g z = i) :=
    funext fun _ => propext and_comm
  rw [flip, u]
  by_cases h : i = j <;> simp [h,Ne.symm]

theorem single_role {f g : X → Slot} (u : UniformPair w f g) (t : Slot) :
    weight w (fun z => f z = t) = 1/10 := by
  rw [← partition_weight w g]
  have swap := uniform_swap u
  have tab (i : Slot) : weight w (fun z => g z = i ∧ f z = t) =
      1/90 - (if t = i then 1/90 else 0) := by
    rw [swap]
    by_cases h : t = i <;> simp [h,Ne.symm]
  simp_rw [tab]
  rw [sum_sub_distrib]
  norm_num [Slot]

theorem other_role (u : UniformPair w r.first r.second) (hn : ∑ z, w z = 1) (t : Slot) :
    weight w (unknown r t) = 8/10 := by
  have h : weight w (unknown r t) = (∑ z, w z) -
      weight w (fun z => r.first z = t) - weight w (fun z => r.second z = t) := by
    unfold weight
    rw [← sum_sub_distrib, ← sum_sub_distrib]
    apply sum_congr rfl
    intro z _
    by_cases l : r.first z = t
    · have ne : r.second z ≠ t := fun e => r.distinct z (l.trans e.symm)
      simp [unknown,l,ne]
    · by_cases v : r.second z = t <;> simp [unknown,l,v]
  rw [h, hn, single_role u, single_role (uniform_swap u)]
  norm_num

theorem expected_hits (w : X → ℝ) (role : Slot → X → Prop) :
    mean w (hitsFor r role) = ∑ t, weight w (fun z => role t z ∧ r.zero z t) := by
  unfold mean hitsFor weight
  simp only [mul_sum]
  rw [sum_comm]
  apply sum_congr rfl
  intro t _
  apply sum_congr rfl
  intro z _
  by_cases hr : role t z <;> by_cases he : r.zero z t <;> simp [hr,he]

end Axiom.Temporal
