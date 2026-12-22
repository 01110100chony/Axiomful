module

public import Axiom.TwoPrefix

/- Only the count arrays, fixed sizes, budget and labels constrain a checked report.
   No forecasting outcome or assumption of selector accuracy enters the proof. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Adaptive
open Finset Axiom.Binomial
open scoped Classical

variable {Ω : Type} [Fintype Ω] {m d : ℕ} {w : Ω → ℝ}
variable (M : Menu Ω m d) (R : Table m d ℝ) (x : Fin d → ℝ)

structure Physical (R : Table m d ℝ) (x : Fin d → ℝ) : Prop where
  state : ∀ j, 0 ≤ x j
  total : ∑ j, x j = 1
  response : ∀ i j, 0 ≤ R i j
  stochastic : ∀ j, ∑ i, R i j = 1

/-- The rational tail checks may use less than the allocated amount.
    The charge map picks the baseline for every stream at a stop or refinement. -/
def CheckedBox (β : Bool → ℝ) (a : Action) (o : Ω) (box : Box m d) : Prop :=
  ∀ s i, ∃ u v : ℕ, u < v ∧
    budget u v ≤ perTail d (level β a) M.priority (M.label s o) i ∧
    Checks (M.size (charge a s) s) (M.count (charge a s) s i o) u v
      box.grid (lower box (coord s i)) (upper box (coord s i))

theorem on_good_event (hm : 2 ≤ m) (law : DesignLaw M w R x) (phys : Physical R x)
    {β : Bool → ℝ} {a : Action} {o : Ω} {box : Box m d}
    (ok : CheckedBox M β a o box) (good : ¬ ∃ b, branchBad M R x β b o) :
    Covered box R x := by
  have inside (s : Stream d) (i : Fin m) :
      Inside box.grid (lower box (coord s i)) (upper box (coord s i)) (truth R x (coord s i)) := by
    by_contra no
    obtain ⟨u,v,rate,lim,checked⟩ := ok s i
    have h := law.marginal (charge a s) s i
    exact good ⟨charge a s,s,i,exclusion h.unit (h.support o) checked rate
      (lim.trans (perTail_le hm β a s M.priority (M.label s o) i)) no⟩
  exact ⟨phys.state,phys.total,phys.response,phys.stochastic,
    fun i j => inside (some j) i, fun i => inside none i⟩

/-- A simultaneous statement over every admissible certificate, including any
    number of numerical improvements of the same verified box. -/
theorem simultaneous (hm : 2 ≤ m) (law : DesignLaw M w R x) (phys : Physical R x)
    (β : Bool → ℝ) (hβ : ∀ b, 0 ≤ β b) (target : Fin d) (p q : ℤ) (hq : 0 < q) :
    weight w (fun o => ∃ (a : Action) (c : Certificate m d), c.Valid ∧
      c.box.target = target ∧ CheckedBox M β a o c.box ∧
      ¬ Certificate.Consistent (c.decideAt p q) (x target) ((p : ℝ) / q)) ≤
        β true + β false := by
  apply le_trans _ (two_prefix_mass M R x hm law β hβ)
  apply event_mono law.nonneg
  intro o failure
  obtain ⟨a,c,valid,ht,ok,no⟩ := failure
  by_contra good
  have yes := Certificate.sound valid (on_good_event M R x hm law phys ok good) p q hq
  rw [ht] at yes
  exact no yes

/-- The operating policy chooses one of the four actions. No conditioning on
    that choice or on the existence of a successful solve is performed. -/
theorem adaptive_risk (hm : 2 ≤ m) (law : DesignLaw M w R x) (phys : Physical R x)
    (α : ℝ) (ha : 0 ≤ α) (weighted : Bool) (main cal : ℕ)
    (target : Fin d) (p q : ℤ) (hq : 0 < q)
    (action : Ω → Action) (report : Ω → Certificate m d) (issued : Ω → Prop)
    (ok : ∀ o, issued o → (report o).Valid ∧ (report o).box.target = target ∧
      CheckedBox M (split α (ticks weighted main cal)) (action o) o (report o).box) :
    weight w (fun o => issued o ∧ ¬ Certificate.Consistent
      ((report o).decideAt p q) (x target) ((p : ℝ) / q)) ≤ α := by
  have hβ := split_nonneg ha (ticks_bounds weighted main cal).2.le
  have bound := simultaneous M R x hm law phys _ hβ target p q hq
  rw [split_sum] at bound
  apply le_trans _ bound
  apply event_mono law.nonneg
  intro o ho
  obtain ⟨valid,ht,boxes⟩ := ok o ho.1
  exact ⟨action o,report o,valid,ht,boxes,ho.2⟩

end Axiom.Adaptive
