module

public import Axiom.Strata

/- Selective risk at a strict threshold. All rates in the risk ratios below
   are unconditional masses until the positive denominator is established. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Selective

open Finset Axiom.Binomial Axiom.Adaptive
open scoped Classical

/-- On a finite count experiment the directional probabilities are polynomials
    in prevalence and hence Lipschitz. Only this one-sided estimate is needed. -/
theorem boundary {t ε M : ℝ} {yes no : ℝ → ℝ}
    (interior : t < 1) (small : ε < 1/2) (pos : 0 ≤ yes t + no t)
    (atCut : yes t ≤ ε * (yes t + no t))
    (right : ∀ x, t < x → x ≤ 1 → no x ≤ ε * (yes x + no x))
    (lip : ∀ x, t < x → x ≤ 1 →
      no t - ε * (yes t + no t) ≤ no x - ε * (yes x + no x) + M * (x-t)) :
    yes t + no t = 0 := by
  have lim : no t ≤ ε * (yes t + no t) := by
    by_contra! bad
    let gap := no t - ε * (yes t + no t)
    have hp : 0 < gap := sub_pos.mpr bad
    let C := max M 1
    have hc : 0 < C := lt_of_lt_of_le zero_lt_one (le_max_right _ _)
    let h := min (1-t) (gap / (2*C))
    have hh : 0 < h := lt_min (sub_pos.mpr interior) (by positivity)
    have ht : t < t+h := lt_add_of_pos_right t hh
    have hx : t+h ≤ 1 := by linarith only [show h ≤ 1-t from min_le_left _ _]
    have e := lip (t+h) ht hx
    have f := right (t+h) ht hx
    have g := (le_div_iff₀ (by positivity : 0 < 2*C)).mp
      (show h ≤ gap / (2*C) from min_le_right _ _)
    have j := mul_le_mul_of_nonneg_right (show M ≤ C from le_max_left _ _) hh.le
    unfold gap at g hp
    linarith only [e,f,g,j,hp]
  rcases pos.eq_or_lt with eq | gt
  · exact eq.symm
  · have h := mul_lt_mul_of_pos_right small gt
    linarith only [atCut,lim,h]

/-- A randomized finite rule must abstain at every possible observation. -/
theorem full_support {Ω : Type} [Fintype Ω] (p release : Ω → ℝ)
    (hp : ∀ o, 0 < p o) (hr : ∀ o, 0 ≤ release o)
    (zero : ∑ o, p o * release o = 0) (o : Ω) : release o = 0 := by
  have h := single_le_sum (f := fun j => p j * release j)
    (fun j _ => mul_nonneg (hp j).le (hr j)) (mem_univ o)
  rw [zero] at h
  exact le_antisymm (nonpos_of_mul_nonpos_right h (hp o)) (hr o)

variable {Ω : Type} [Fintype Ω] {w : Ω → ℝ}

/-- Factor the probability of selecting m members of one direction, of
    which k have matching labels, into two ordinary binomial masses. -/
theorem factor (N m k : ℕ) (hk : k ≤ m) (p s : ℝ) :
    pmf N m p * pmf m k s =
      (N.choose m : ℝ) * (m.choose k : ℝ) * (p*s)^k *
        (p*(1-s))^(m-k) * (1-p)^(N-m) := by
  unfold pmf
  rw [mul_pow, mul_pow, show p^m = p^k * p^(m-k) by rw [← pow_add,Nat.add_sub_of_le hk]]
  ring

theorem conditional_law {N : ℕ} (n : Ω → Fin (N+1)) (k : Ω → ℕ)
    (s : ℝ) (unit : 0 ≤ s ∧ s ≤ 1)
    (support : ∀ o, k o ≤ (n o).val)
    (joint : ∀ (m : Fin (N+1)) j, j ≤ m.val → weight w (fun o => n o = m ∧ k o = j) =
      part w n m * pmf m.val j s)
    (m : Fin (N+1)) (positive : 0 < part w n m) :
    Marginal (given w n m) (fun o => min (k o) m.val) m.val s := by
  refine ⟨unit,fun _ => min_le_right _ _,?_⟩
  intro j hj
  rw [given_weight]
  have e : (fun o => n o = m ∧ min (k o) m.val = j) =
      (fun o => n o = m ∧ k o = j) := by
    funext o
    by_cases h : n o = m
    · have h' := support o
      rw [h] at h'
      rw [min_eq_left h']
    · simp [h]
  rw [e,joint _ _ hj,mul_div_cancel_left₀ _ positive.ne']

/-- Conditional on the number of releases in this direction, the number with
    known matching labels is binomial. The one-sided test is inclusive. -/
theorem direction {N u v : ℕ} {s : ℝ} {D L : ℤ}
    (hw : ∀ o, 0 ≤ w o) (total : ∑ o, w o = 1) (hr : u < v)
    (n : Ω → Fin (N+1)) (k : Ω → ℕ) (enabled : Ω → Prop)
    (support : ∀ o, k o ≤ (n o).val)
    (law : ∀ m, 0 < part w n m → Marginal (given w n m) (fun o => min (k o) m.val) m.val s)
    (check : ∀ o, enabled o → Endpoint (n o).val (k o) u v D L) :
    weight w (fun o => enabled o ∧ (D : ℝ) * s < (L : ℝ)) ≤ budget u v := by
  apply integrate hw total n (fun _ o => enabled o ∧ (D : ℝ) * s < (L : ℝ))
  intro m hm
  let onM := fun o => n o = m ∧ enabled o
  have h := side_risk (given_nonneg hw n m) (law m hm) hr
    (fun _ => D) (fun _ => L) onM (by
      intro o h
      rw [← h.1, min_eq_left (support o)]
      exact check o h.2)
  refine le_trans ?_ h
  unfold weight onM
  apply sum_le_sum
  intro o _
  by_cases e : n o = m
  · by_cases g : enabled o <;> by_cases t : (D : ℝ) * s < (L : ℝ) <;> simp [e,g,t]
  · simp [given,e]

/-- Family control for the two orientations. A missing gold label can only
    decrease the matching probability s, so the same guarantee applies. -/
theorem validation {N u v : ℕ} {D L : ℤ} (s : Bool → ℝ)
    (hw : ∀ o, 0 ≤ w o) (total : ∑ o, w o = 1) (hr : u < v)
    (n : Bool → Ω → Fin (N+1)) (k : Bool → Ω → ℕ) (enabled : Bool → Ω → Prop)
    (support : ∀ i o, k i o ≤ (n i o).val)
    (law : ∀ i m, 0 < part w (n i) m → Marginal (given w (n i) m) (fun o => min (k i o) m.val) m.val (s i))
    (check : ∀ i o, enabled i o → Endpoint (n i o).val (k i o) u v D L) :
    weight w (fun o => ∃ i, enabled i o ∧ (D : ℝ) * s i < (L : ℝ)) ≤
      2 * budget u v := by
  let bad := fun i o => enabled i o ∧ (D : ℝ) * s i < (L : ℝ)
  apply le_trans (finite_cover w hw _ bad (fun _ h => h))
  rw [Fintype.sum_bool,two_mul]
  exact add_le_add (direction hw total hr _ _ _ (support true) (law true) (check true))
    (direction hw total hr _ _ _ (support false) (law false) (check false))

/-- On the simultaneous event any enabled union with positive mass is safe. -/
theorem retained {ε : ℝ} (mass error matched : Bool → ℝ)
    (hm : ∀ i, 0 ≤ mass i) (positive : 0 < ∑ i, mass i)
    (reference : ∀ i, error i ≤ (1 - matched i) * mass i)
    (good : ∀ i, 0 < mass i → 1-ε ≤ matched i) :
    (∑ i, error i) / (∑ i, mass i) ≤ ε := by
  rw [div_le_iff₀ positive,mul_sum]
  apply sum_le_sum
  intro i _
  apply le_trans (reference i)
  rcases (hm i).eq_or_lt with h | h
  · rw [← h,mul_zero,mul_zero]
  · exact mul_le_mul_of_nonneg_right (by linarith only [good i h]) h.le

/-- Multiply by the true signs for analysis only. The observed product
    gives the wrong direction exactly when the signed product is negative. -/
theorem wrong_event {u z h : ℝ} (wrong : u*z < 0) (released : z < -h ∨ h < z)
    (hh : 0 ≤ h) : u ≤ 0 ∨ z ≤ -h := by
  by_cases d : u ≤ 0
  · exact Or.inl d
  · rcases released with l | r
    · exact Or.inr l.le
    · exact False.elim ((not_lt.mpr (mul_nonneg (le_of_not_ge d) (hh.trans r.le))) wrong)

theorem correct_event {u z h : ℝ} (orientation : 0 < u) (signal : h < z) (hh : 0 ≤ h) :
    0 < u*z ∧ (z < -h ∨ h < z) :=
  ⟨mul_pos orientation (hh.trans_lt signal), Or.inr signal⟩

/-- This reduction does not require the two contrasts to be independent.
    Each one-sided concentration bound is an explicit premise. -/
theorem separated {wrong correct orient low high ε floor : ℝ}
    (risk : 0 < ε) (small : ε < 1) (positive : 0 < floor)
    (err : wrong ≤ orient + high) (power : 1 - orient - low ≤ correct)
    (useful : floor ≤ 1 - orient - low)
    (pass : (1-ε) * (orient + high) ≤ ε * (1 - orient - low))
    (nonneg : 0 ≤ wrong) :
    floor ≤ correct ∧ 0 < wrong + correct ∧ wrong / (wrong + correct) ≤ ε := by
  have c := useful.trans power
  have den : 0 < wrong + correct := by linarith only [positive,nonneg,c]
  refine ⟨c,den,(div_le_iff₀ den).mpr ?_⟩
  have a := mul_le_mul_of_nonneg_left err (sub_nonneg.mpr small.le)
  have b := mul_le_mul_of_nonneg_left power risk.le
  linarith only [a,b,pass]

end Axiom.Selective
