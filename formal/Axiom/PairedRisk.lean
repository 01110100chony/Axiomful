module

public import Axiom.Paired

/- Simultaneous confidence bounds for a fixed final look at all three streams. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Paired
open Finset Axiom.Binomial Axiom.Adaptive
open scoped Classical

abbrev Source := Stream 2

def numerator : Source → ℕ
  | none => 3
  | some _ => 1

theorem rate_lt (s : Source) : numerator s < 200 := by
  cases s <;> simp [numerator]

theorem spending : ∑ s : Source, 2 * budget (numerator s) 200 = 1/20 := by
  rw [Fintype.sum_option, Fin.sum_univ_two]
  norm_num [numerator, budget]

theorem control_spending :
    ∑ j : Fin 2, 2 * budget (numerator (some j)) 200 = 1/50 := by
  rw [Fin.sum_univ_two]
  norm_num [numerator, budget]

variable {Ω : Type} [Fintype Ω]

structure Study (Ω : Type) where
  size : Source → ℕ
  count : Source → Ω → ℕ
  bands : Ω → Source → Band
  issued : Ω → Prop

variable {w : Ω → ℝ} {p : Source → ℝ} {S : Study Ω}

structure Checked (S : Study Ω) (w : Ω → ℝ) (p : Source → ℝ) : Prop where
  nonneg : ∀ o, 0 ≤ w o
  law : ∀ s, Marginal w (S.count s) (S.size s) (p s)
  tails : ∀ s o, S.issued o → Checks (S.size s) (S.count s o) (numerator s) 200
    grid (S.bands o s).left (S.bands o s).right

def Miss (S : Study Ω) (p : Source → ℝ) (s : Source) (o : Ω) : Prop :=
  S.issued o ∧ ¬ (S.bands o s).Has (p s)

theorem stream_risk (c : Checked S w p) (s : Source) :
    weight w (Miss S p s) ≤ 2 * budget (numerator s) 200 := by
  have e := both_sides c.nonneg (c.law s) (rate_lt s) (fun _ => grid)
    (fun o => (S.bands o s).left) (fun o => (S.bands o s).right) S.issued (c.tails s)
  unfold Miss
  simpa only [inside_iff] using e

theorem transfer_principle (c : Checked S w p) (property : Ω → Prop)
    (valid : ∀ o, S.issued o → (∀ s, (S.bands o s).Has (p s)) → property o) :
    weight w (fun o => S.issued o ∧ ¬ property o) ≤ 1/20 := by
  apply le_trans (finite_cover w c.nonneg _ (Miss S p) ?_)
  · rw [← spending]
    exact sum_le_sum fun s _ => stream_risk c s
  · intro o fail
    by_contra no
    apply fail.2
    apply valid o fail.1
    intro s
    by_contra bad
    exact no ⟨s,fail.1,bad⟩

theorem loss_risk (c : Checked S w p) :
    weight w (fun o => S.issued o ∧ ¬ Loss (S.bands o (some 0)) (S.bands o (some 1))
      (1-p (some 0)+p (some 1))) ≤ 1/50 := by
  apply le_trans (finite_cover w c.nonneg _ (fun j => Miss S p (some j)) ?_)
  · rw [← control_spending]
    exact sum_le_sum fun j _ => stream_risk c (some j)
  · intro o fail
    by_contra no
    have cover (j : Fin 2) : (S.bands o (some j)).Has (p (some j)) := by
      by_contra bad
      exact no ⟨j,fail.1,bad⟩
    exact fail.2 (loss_cover (cover 0) (cover 1))

def Reliable (q a b : Band) (x u v : ℝ) : Prop :=
  Certificate.Consistent (verdict q a b 0) x (1/2) ∧ Loss a b (1-u+v) ∧
  (Ordered a b → Compatible q a b ∧ lower q a b ≤ x ∧ x ≤ upper q a b)

/-- One event covers the projected interval, decision and control diagnostic jointly. -/
theorem shared_risk (c : Checked S w p) {x : ℝ} (hx : 0 ≤ x ∧ x ≤ 1)
    (same : p none = readout x (p (some 0)) (p (some 1))) :
    weight w (fun o => S.issued o ∧ ¬ Reliable (S.bands o none)
      (S.bands o (some 0)) (S.bands o (some 1)) x (p (some 0)) (p (some 1))) ≤ 1/20 := by
  apply transfer_principle c
  intro o _ cover
  have h := cover none
  rw [same] at h
  have ha := cover (some 0)
  have hb := cover (some 1)
  exact ⟨sound hx h ha hb, loss_cover ha hb, projection hx h ha hb⟩

theorem fixed_risk (c : Checked S w p) {x y δ : ℝ} (hx : 0 ≤ x ∧ x ≤ 1)
    (hy : 0 ≤ y ∧ y ≤ 1) (hd : 0 ≤ δ) (hr : δ ≤ 1/20)
    (link : p none = readout ((1-δ)*x+δ*y) (p (some 0)) (p (some 1))) :
    weight w (fun o => S.issued o ∧ ¬ Certificate.Consistent
      (verdict (S.bands o none) (S.bands o (some 0)) (S.bands o (some 1)) (1/20))
      x (1/2)) ≤ 1/20 := by
  apply transfer_principle c
  intro o _ cover
  have h := cover none
  rw [link] at h
  exact fixed_sound hx hy hd hr (by norm_num) h (cover (some 0)) (cover (some 1))

end Axiom.Paired
