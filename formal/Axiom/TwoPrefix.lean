module

public import Axiom.Strata
public import Axiom.Spending

/- Simultaneous protection of both designs before the acquisition rule is applied. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Adaptive
open Finset Axiom.Binomial
open scoped Classical
variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ} {m d : ℕ}

def extreme (n k : ℕ) (p δ : ℝ) : Prop :=
  prob n k p ≤ δ ∨ prob n (n-k) (1-p) ≤ δ

theorem extreme_mass {K : Ω → ℕ} {n : ℕ} {p δ : ℝ}
    (hw : ∀ o, 0 ≤ w o) (hm : Marginal w K n p) (hδ : 0 ≤ δ) :
    weight w (fun o => extreme n (K o) p δ) ≤ 2 * δ := by
  let fails : Bool → Ω → Prop
    | false => fun o => prob n (K o) p ≤ δ
    | true => fun o => prob n (n-K o) (1-p) ≤ δ
  have l : weight w (fails false) ≤ δ := by
    apply tail_inversion w hw K _ δ hδ
    intro o ho
    rw [marginal_tail hm]
    exact ho
  have u : weight w (fails true) ≤ δ := by
    apply tail_inversion w hw (fun o => n - K o) _ δ hδ
    intro o ho
    rw [marginal_tail (reflected hm)]
    exact ho
  apply le_trans (finite_cover w hw _ fails ?_)
  · rw [Fintype.sum_bool, two_mul]
    exact add_le_add u l
  · intro o ho
    rcases ho with lo | hi
    · exact ⟨false,lo⟩
    · exact ⟨true,hi⟩

/-- Any checked box that excludes the truth must trigger one of the two tail events.
    Its endpoints need not agree with those of other boxes at the same prefix. -/
theorem exclusion {D L H : ℤ} {k n u v : ℕ} {p δ : ℝ}
    (hp : 0 ≤ p ∧ p ≤ 1) (hk : k ≤ n)
    (checked : Checks n k u v D L H) (rate : u < v) (limit : budget u v ≤ δ)
    (bad : ¬ Inside D L H p) : extreme n k p δ := by
  by_cases low : (L : ℝ) ≤ D * p
  · have high : (H : ℝ) < D * p := lt_of_not_ge (fun h => bad ⟨low,h⟩)
    right
    apply le_trans _ limit
    apply endpoint_failure checked.2 rate (Nat.sub_le _ _) (sub_nonneg.mpr hp.2)
    rw [Int.cast_sub]
    linarith only [high]
  · exact Or.inl ((endpoint_failure checked.1 rate hk hp.1 (lt_of_not_ge low)).trans limit)

/-- A single fixed menu of potential increments. The same baseline appears in both designs. -/
structure Menu (Ω : Type) (m d : ℕ) where
  base : Stream d → ℕ
  extra : Stream d → ℕ
  initial : Stream d → Fin m → Ω → ℕ
  increment : Stream d → Fin m → Ω → ℕ
  priority : Bool
  label : Stream d → Ω → Fin m

variable (M : Menu Ω m d)

def Menu.size (b : Bool) (s : Stream d) :=
  M.base s + if extend b s then M.extra s else 0

def Menu.count (b : Bool) (s : Stream d) (i : Fin m) (o : Ω) :=
  M.initial s i o + if extend b s then M.increment s i o else 0

omit [Fintype Ω] in
theorem same_baseline (s : Stream d) (i : Fin m) (o : Ω) (a : Action)
    (ha : a = .stop ∨ a = .refine) :
    M.count (charge a s) s i o = M.initial s i o ∧ M.size (charge a s) s = M.base s := by
  rcases ha with rfl | rfl <;>
    simp [Menu.count, Menu.size, (baseline_charge s).1, (baseline_charge s).2]

/-- A response column (some j) or the measured distribution (none). -/
def coord (s : Stream d) (i : Fin m) : Coord m d :=
  match s with
  | some j => .inl (i,j)
  | none => .inr i

structure DesignLaw (w : Ω → ℝ) (R : Table m d ℝ) (x : Fin d → ℝ) : Prop where
  nonneg : ∀ o, 0 ≤ w o
  total : ∑ o, w o = 1
  marginal : ∀ b s i, Marginal w (M.count b s i) (M.size b s) (truth R x (coord s i))
  external : ∀ b s i, Independent w (M.label s) (M.count b s i)

variable (R : Table m d ℝ) (x : Fin d → ℝ)

def streamBad (β : ℝ) (b : Bool) (s : Stream d) (z : Fin m) (o : Ω) :=
  ∃ i, extreme (M.size b s) (M.count b s i o) (truth R x (coord s i))
    (perTail d β M.priority z i)

def branchBad (β : Bool → ℝ) (b : Bool) (o : Ω) :=
  ∃ s, streamBad M R x (β b) b s (M.label s o) o

theorem stream_mass (hm : 2 ≤ m) (law : DesignLaw M w R x)
    {β : ℝ} (hβ : 0 ≤ β) (b : Bool) (s : Stream d) :
    weight w (fun o => streamBad M R x β b s (M.label s o) o) ≤ β / ((d : ℝ)+1) := by
  apply integrate law.nonneg law.total (M.label s) (streamBad M R x β b s)
  intro z hz
  let bad (i : Fin m) (o : Ω) := extreme (M.size b s) (M.count b s i o)
    (truth R x (coord s i)) (perTail d β M.priority z i)
  have hw := given_nonneg law.nonneg (M.label s) z
  apply le_trans (finite_cover _ hw _ bad (fun _ h => h))
  rw [← stream_budget hm d β M.priority z]
  apply sum_le_sum
  intro i _
  exact extreme_mass hw (given_marginal (law.marginal b s i) (law.external b s i) hz)
    (mul_nonneg (div_nonneg hβ (by positivity)) (share_nonneg hm M.priority z i))

theorem branch_mass (hm : 2 ≤ m) (law : DesignLaw M w R x)
    (β : Bool → ℝ) (b : Bool) (hβ : 0 ≤ β b) :
    weight w (branchBad M R x β b) ≤ β b := by
  let bad (s : Stream d) (o : Ω) := streamBad M R x (β b) b s (M.label s o) o
  apply le_trans (finite_cover _ law.nonneg _ bad (fun _ h => h))
  rw [← branch_budget d (β b)]
  exact sum_le_sum fun s _ => stream_mass M R x hm law hβ b s

theorem two_prefix_mass (hm : 2 ≤ m) (law : DesignLaw M w R x)
    (β : Bool → ℝ) (hβ : ∀ b, 0 ≤ β b) :
    weight w (fun o => ∃ b, branchBad M R x β b o) ≤ β true + β false := by
  apply le_trans (finite_cover _ law.nonneg _ (branchBad M R x β) (fun _ h => h))
  rw [Fintype.sum_bool]
  exact add_le_add (branch_mass M R x hm law β true (hβ true))
    (branch_mass M R x hm law β false (hβ false))

end Axiom.Adaptive
