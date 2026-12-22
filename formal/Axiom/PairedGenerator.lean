module

public import Axiom.PairedRisk

/- A deterministic schedule collects one fixed prefix of each stream. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Paired
open Axiom.Generator Axiom.Adaptive Axiom.Binomial Finset

variable {N : ℕ}

def allocation (n h : ℕ) : Source → ℕ
  | none => n
  | some _ => h

def fixedDesign (n h : ℕ) (hn : n ≤ N) (hh : h ≤ N) : Design N 2 2 where
  base := allocation n h
  extra := fun _ => 0
  priority := false
  choose := fun _ _ => 0
  fits := by
    intro s
    cases s <;> simp [allocation,hn,hh]

def study (n h : ℕ) (bands : World N 2 2 → Source → Band) (issued : World N 2 2 → Prop) :
    Study (World N 2 2) where
  size := allocation n h
  count s o := hits 0 (o s) (allocation n h s)
  bands := bands
  issued := issued

variable {R : Table 2 2 ℝ} {x : Fin 2 → ℝ} {n h : ℕ}
variable {bands : World N 2 2 → Source → Band} {issued : World N 2 2 → Prop}

theorem observed_law (phys : Physical R x) :
    rowLaw R x none 0 = readout (x 0) (rowLaw R x (some 0) 0) (rowLaw R x (some 1) 0) := by
  have total := phys.total
  rw [Fin.sum_univ_two] at total
  change ∑ j, R 0 j * x j = readout (x 0) (R 0 0) (R 0 1)
  rw [Fin.sum_univ_two, show x 1 = 1 - x 0 by linarith only [total]]
  unfold readout
  ring

theorem generated_checks (phys : Physical R x) (hn : n ≤ N) (hh : h ≤ N)
    (ok : ∀ s o, issued o → Checks (allocation n h s) (hits 0 (o s) (allocation n h s))
      (numerator s) 200 grid (bands o s).left (bands o s).right) :
    Checked (study n h bands issued) (worldLaw R x N) (fun s => rowLaw R x s 0) := by
  have law := design_law (fixedDesign n h hn hh) R x phys
  refine ⟨law.nonneg, ?_, ok⟩
  intro s
  have e := law.marginal false s 0
  rw [prefix_count] at e
  simpa [Menu.size, menu, fixedDesign, study, rowLaw] using e

/-- Both known states and the unknown sample use the same effective columns of R. -/
theorem generated_risk (phys : Physical R x) (hn : n ≤ N) (hh : h ≤ N)
    (ok : ∀ s o, issued o → Checks (allocation n h s) (hits 0 (o s) (allocation n h s))
      (numerator s) 200 grid (bands o s).left (bands o s).right) :
    weight (worldLaw R x N) (fun o => issued o ∧ ¬ Reliable (bands o none)
      (bands o (some 0)) (bands o (some 1)) (x 0) (R 0 0) (R 0 1)) ≤ 1/20 := by
  have hx : x 0 ≤ 1 :=
    (single_le_sum (f := x) (fun j _ => phys.state j) (mem_univ _)).trans_eq phys.total
  exact shared_risk (generated_checks phys hn hh ok) ⟨phys.state 0,hx⟩ (observed_law phys)

theorem equal_cost : 4608+2*256 = 5120 ∧ 4096+2*512 = 5120 ∧ 3072+2*1024 = 5120 := by
  decide

end Axiom.Paired
