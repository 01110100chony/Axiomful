module

public import Axiom.ProductLaw

/- Each draw takes a single categorical value. The same path supplies both prefixes. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Generator
open Finset Axiom.Binomial
open scoped Classical

variable {N m : ℕ}

abbrev Path (N m : ℕ) := Fin N → Fin m

noncomputable def pathLaw (p : Fin m → ℝ) (N : ℕ) : Path N m → ℝ :=
  product (fun _ => p)

def hits (i : Fin m) (x : Path N m) : ℕ → ℕ
  | 0 => 0
  | n+1 => hits i x n + if h : n < N then (if x ⟨n,h⟩ = i then 1 else 0) else 0

theorem hits_le (i : Fin m) (x : Path N m) (n : ℕ) : hits i x n ≤ n := by
  induction n with
  | zero => exact le_rfl
  | succ n ih =>
    rw [hits]
    split_ifs <;> omega

theorem hits_mono (i : Fin m) (x : Path N m) : Monotone (hits i x) := by
  apply monotone_nat_of_le_succ
  intro n
  rw [hits]
  omega

theorem untouched (i : Fin m) (x : Path N m) (t : Fin N) (y : Fin m)
    {n : ℕ} (h : n ≤ t.val) : hits i (Function.update x t y) n = hits i x n := by
  induction n with
  | zero => rfl
  | succ n ih =>
    have hn : n < N := by omega
    have ne : (⟨n,hn⟩ : Fin N) ≠ t := by
      intro eq
      have := congrArg Fin.val eq
      simp only at this
      omega
    rw [hits, hits, ih (by omega), dite_eq_left hn, dite_eq_left hn, Function.update_of_ne ne]

theorem single_mass (p : Fin m → ℝ) (i : Fin m) :
    weight p (fun j => j = i) = p i := by
  unfold weight
  rw [sum_eq_single i]
  · simp
  · intro j _ hj
    simp [hj]
  · simp

theorem missed {p : Fin m → ℝ} (hp : ∑ j, p j = 1) (i : Fin m) :
    weight p (fun j => j ≠ i) = 1 - p i := by
  apply eq_sub_of_add_eq
  have hz := single_mass p i
  rw [← hz, ← hp, weight, weight, ← sum_add_distrib]
  apply sum_congr rfl
  intro j _
  by_cases h : j = i <;> simp [h]

theorem split_hits (p : Fin m → ℝ) (i : Fin m) {n : ℕ} (hn : n < N) (j : ℕ) :
    weight (pathLaw p N) (fun x => hits i x (n+1) = j) =
      weight (pathLaw p N) (fun x => hits i x n = j ∧ x ⟨n,hn⟩ ≠ i) +
      weight (pathLaw p N) (fun x => hits i x n + 1 = j ∧ x ⟨n,hn⟩ = i) := by
  unfold weight
  rw [← sum_add_distrib]
  apply sum_congr rfl
  intro x _
  simp only [hits, dite_eq_left hn]
  by_cases he : x ⟨n,hn⟩ = i <;> simp [he]

theorem hits_law {p : Fin m → ℝ} (hp : ∑ j, p j = 1) (i : Fin m)
    {n : ℕ} (hn : n ≤ N) (j : ℕ) :
    weight (pathLaw p N) (fun x => hits i x n = j) = pmf n j (p i) := by
  induction n generalizing j with
  | zero =>
    have ht : ∑ x, pathLaw p N x = 1 := product_total (fun _ => hp)
    cases j <;> simp [weight, hits, pmf,ht]
  | succ n ih =>
    have h : n < N := by omega
    have miss := separate (p := fun _ : Fin N => p) (fun _ => hp) ⟨n,h⟩
      (fun x => hits i x n = j) (fun u => u ≠ i)
      (fun x y => by rw [untouched i x ⟨n,h⟩ y le_rfl])
    have hit := separate (p := fun _ : Fin N => p) (fun _ => hp) ⟨n,h⟩
      (fun x => hits i x n + 1 = j) (fun u => u = i)
      (fun x y => by rw [untouched i x ⟨n,h⟩ y le_rfl])
    have hz := single_mass p i
    rw [split_hits p i h]
    unfold pathLaw at ih ⊢
    rw [miss, hit, missed hp, hz]
    rw [ih (by omega)]
    cases j with
    | zero => simp [pmf, weight, pow_succ]
    | succ j =>
      have eq : (fun x : Path N m => hits i x n + 1 = j + 1) = (fun x => hits i x n = j) := by
        funext x
        simp
      rw [eq, ih (by omega), pmf_pascal]
      ring

theorem iid_count {p : Fin m → ℝ} (hp : ∑ j, p j = 1) (i : Fin m)
    (hi : 0 ≤ p i ∧ p i ≤ 1) {n : ℕ} (hn : n ≤ N) :
    Marginal (pathLaw p N) (fun x => hits i x n) n (p i) :=
  ⟨hi,fun x => hits_le i x n,fun j _ => hits_law hp i hn j⟩

end Axiom.Generator
