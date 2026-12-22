module

public import Axiom.Drift

/- Two different target truths can induce one observation law. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Generator
open Axiom.Adaptive
open scoped Classical

/-- For any common observation law and any single decision rule, a decision is
    false in at least one of the two worlds when their true answers disagree. -/
theorem common_law_limit {Ω : Type} [Fintype Ω] {w : Ω → ℝ} (hw : ∀ o, 0 ≤ w o)
    (issued : Ω → Prop) (v : Ω → Certificate.Verdict)
    {a b t α : ℝ} (lo : a ≤ t) (hi : t < b)
    (first : weight w (fun o => issued o ∧ ¬ Certificate.Consistent (v o) a t) ≤ α)
    (second : weight w (fun o => issued o ∧ ¬ Certificate.Consistent (v o) b t) ≤ α) :
    weight w (fun o => issued o ∧ v o ≠ .inconclusive) ≤ 2 * α := by
  let bad (k : Bool) (o : Ω) :=
    issued o ∧ ¬ Certificate.Consistent (v o) (if k then a else b) t
  apply le_trans (finite_cover w hw _ bad ?_)
  · rw [Fintype.sum_bool, two_mul]
    exact add_le_add first second
  · intro o h
    cases e : v o with
    | above => exact ⟨true,h.1,by rw [e]; exact not_lt.mpr lo⟩
    | atOrBelow => exact ⟨false,h.1,by rw [e]; exact not_le.mpr hi⟩
    | inconclusive => exact (h.2 e).elim

variable {N m d : ℕ} {x y : Fin d → ℝ} {δ ρ t : ℝ} {R : Table m d ℝ}

theorem mix_zero (x y : Fin d → ℝ) : mix x y 0 = x := by
  funext j
  simp [mix]

/-- The observed distribution can also be generated with no replacement. -/
theorem identical_law (R : Table m d ℝ) (N : ℕ) (x y : Fin d → ℝ) (δ : ℝ) :
    worldLaw R (mix x y δ) N = worldLaw R (mix (mix x y δ) y 0) N := by
  rw [mix_zero]

/-- The two protocol rows coincide as laws on all possible observations.
    This identity holds even for a nonidentity response matrix. -/
theorem protocol_pair (R : Table m 2 ℝ) (N : ℕ) :
    worldLaw R (mix (fun _ => 1/2) (fun j => if j = 0 then 1 else 0) (4/100)) N =
    worldLaw R (fun j => if j = 0 then 52/100 else 48/100) N := by
  have eq : mix (fun _ : Fin 2 => 1/2) (fun j => if j = 0 then 1 else 0) (4/100) =
      fun j => if j = 0 then 52/100 else 48/100 := by
    funext j
    by_cases h : j = 0 <;> simp [mix, h] <;> ring
  rw [eq]

/-- The guard shares one simultaneous coverage event for all compatible truths.
    If the mixed and original targets disagree, even a correct decision costs a miss. -/
theorem guarded_limit (D : Design N m d) (hm : 2 ≤ m) (hx : Physical R x) (hy : Physical R y)
    (hd : 0 ≤ δ) (hr : δ ≤ ρ) (hu : ρ < 1) (ht : 0 ≤ t ∧ t ≤ 1)
    (α : ℝ) (ha : 0 ≤ α) (weighted : Bool) (main cal : ℕ) (target : Fin d)
    (cross : ¬ (x target ≤ t ↔ mix x y δ target ≤ t))
    (action : World N m d → Action) (report : World N m d → Certificate m d)
    (issued : World N m d → Prop)
    (ok : ∀ o, issued o → (report o).Valid ∧ (report o).box.target = target ∧
      CheckedBox (menu D) (split α (ticks weighted main cal)) (action o) o (report o).box) :
    weight (worldLaw R (mix x y δ) N) (fun o => issued o ∧
      guarded (report o) t ρ ≠ .inconclusive) ≤ α := by
  have h := mixed_physical hx hy hd (hr.trans hu.le)
  have law := design_law D R _ h
  have hβ := split_nonneg ha (ticks_bounds weighted main cal).2.le
  have bound := two_prefix_mass (menu D) R _ hm law _ hβ
  rw [split_sum] at bound
  apply le_trans _ bound
  apply event_mono law.nonneg
  intro o answer
  obtain ⟨valid,target_eq,boxes⟩ := ok o answer.1
  by_contra good
  have cover := on_good_event (menu D) R _ hm law h boxes good
  have orig := guarded_sound valid cover hy hd hr hu ht
  have alt : Covered (report o).box R (mix (mix x y δ) y 0) := by
    rwa [mix_zero]
  have clean := guarded_sound valid alt hy le_rfl (hd.trans hr) hu ht
  rw [target_eq] at orig clean
  apply cross
  cases e : guarded (report o) t ρ with
  | inconclusive => exact (answer.2 e).elim
  | above =>
    rw [e] at orig clean
    exact iff_of_false (not_le.mpr orig) (not_le.mpr clean)
  | atOrBelow =>
    rw [e] at orig clean
    exact iff_of_true orig clean

end Axiom.Generator
