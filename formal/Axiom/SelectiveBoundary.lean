module

public import Axiom.Selective

/- No additional topology library is needed for the finite binomial model. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Selective

open Finset Axiom.Binomial

def Regular (t : ℝ) (f : ℝ → ℝ) :=
  ∃ M : ℝ, 0 ≤ M ∧ ∀ x, t < x → x ≤ 1 → |f x - f t| ≤ M * (x-t)

variable {t : ℝ} {f g : ℝ → ℝ}

theorem constant (t a : ℝ) : Regular t (fun _ => a) :=
  ⟨0, le_rfl, by intros; simp⟩

theorem identity (t : ℝ) : Regular t (fun x => x) := by
  refine ⟨1,zero_le_one,?_⟩
  intro x h _
  rw [one_mul,abs_of_pos (sub_pos.mpr h)]

theorem Regular.add (hf : Regular t f) (hg : Regular t g) :
    Regular t (fun x => f x + g x) := by
  obtain ⟨M,hm,a⟩ := hf
  obtain ⟨N,hn,b⟩ := hg
  refine ⟨M+N,add_nonneg hm hn,?_⟩
  intro x l r
  rw [show f x + g x - (f t + g t) = (f x - f t) + (g x - g t) by ring,add_mul]
  exact (abs_add_le _ _).trans (add_le_add (a x l r) (b x l r))

theorem Regular.sub (hf : Regular t f) (hg : Regular t g) :
    Regular t (fun x => f x - g x) := by
  obtain ⟨M,hm,a⟩ := hf
  obtain ⟨N,hn,b⟩ := hg
  refine ⟨M+N,add_nonneg hm hn,?_⟩
  intro x l r
  rw [show f x - g x - (f t - g t) = (f x - f t) + -(g x - g t) by ring,add_mul]
  apply le_trans (abs_add_le _ _)
  rw [abs_neg]
  exact add_le_add (a x l r) (b x l r)

theorem Regular.mul (hf : Regular t f) (hg : Regular t g) :
    Regular t (fun x => f x * g x) := by
  obtain ⟨M,hm,a⟩ := hf
  obtain ⟨N,hn,b⟩ := hg
  let B := |f t| + M * |1-t|
  have pos : 0 ≤ B := by unfold B; positivity
  refine ⟨B*N + |g t| * M,by positivity,?_⟩
  intro x l r
  have bound : |f x| ≤ B := by
    calc
      |f x| = |f t + (f x - f t)| := by ring_nf
      _ ≤ |f t| + |f x - f t| := abs_add_le _ _
      _ ≤ B := add_le_add le_rfl ((a x l r).trans (mul_le_mul_of_nonneg_left
        ((show x-t ≤ 1-t by linarith only [r]).trans (le_abs_self _)) hm))
  rw [show f x * g x - f t * g t = f x * (g x - g t) + g t * (f x - f t) by ring,
      add_mul,mul_assoc B,mul_assoc |g t|]
  apply le_trans (abs_add_le _ _)
  rw [abs_mul,abs_mul]
  exact add_le_add (mul_le_mul bound (b x l r) (abs_nonneg _) pos)
    (mul_le_mul_of_nonneg_left (a x l r) (abs_nonneg _))

theorem Regular.pow (hf : Regular t f) (n : ℕ) : Regular t (fun x => f x ^ n) := by
  induction n with
  | zero => simpa only [pow_zero] using constant t 1
  | succ n ih => simpa only [pow_succ] using ih.mul hf

theorem regular_sum {Ω : Type} (s : Finset Ω) (v : Ω → ℝ → ℝ)
    (h : ∀ i, Regular t (v i)) : Regular t (fun x => ∑ i ∈ s, v i x) := by
  classical
  induction s using Finset.induction_on with
  | empty => simpa using constant t 0
  | @insert i s hi ih => simpa only [sum_insert hi] using (h i).add ih

variable {Ω : Type} [Fintype Ω] {n : ℕ}

noncomputable def atom (n : ℕ) (k : Ω → ℕ) (w : Ω → ℝ) (a b x : ℝ) (o : Ω) :=
  w o * pmf n (k o) (x*a + (1-x)*b)

noncomputable def directionMass (n : ℕ) (k : Ω → ℕ) (w : Ω → ℝ) (a b : ℝ)
    (d : Ω → ℝ) (x : ℝ) := ∑ o, atom n k w a b x o * d o

theorem regular_mass (n : ℕ) (k : Ω → ℕ) (w : Ω → ℝ) (a b : ℝ)
    (d : Ω → ℝ) : Regular t (directionMass n k w a b d) := by
  let q := fun x : ℝ => x*a+(1-x)*b
  have hq : Regular t q := ((identity t).mul (constant t a)).add
    (((constant t 1).sub (identity t)).mul (constant t b))
  unfold directionMass
  apply regular_sum univ (fun i x => atom n k w a b x i * d i)
  intro i
  exact ((constant t (w i)).mul (((constant t (n.choose (k i) : ℝ)).mul
    (hq.pow (k i))).mul (((constant t 1).sub hq).pow (n-k i)))).mul (constant t (d i))

/-- For each observation o, k o records the source count. Positive nuisance
    weights include the probability of the calibration data. A and B can be
    randomized direction probabilities. Neither can release at any atom. -/
theorem impossible (k : Ω → ℕ) (w A B : Ω → ℝ) (a b ε : ℝ)
    (hk : ∀ o, k o ≤ n) (hw : ∀ o, 0 < w o)
    (ha : ∀ o, 0 ≤ A o) (hb : ∀ o, 0 ≤ B o)
    (interior : t < 1) (qpos : 0 < t*a+(1-t)*b) (qlt : t*a+(1-t)*b < 1)
    (small : ε < 1/2)
    (atCut : directionMass n k w a b A t ≤ ε *
      (directionMass n k w a b A t + directionMass n k w a b B t))
    (right : ∀ x, t < x → x ≤ 1 → directionMass n k w a b B x ≤ ε *
      (directionMass n k w a b A x + directionMass n k w a b B x)) (o : Ω) :
    A o = 0 ∧ B o = 0 := by
  have pos : ∀ i, 0 < atom n k w a b t i := by
    intro i
    have h : 0 < (n.choose (k i) : ℝ) := by exact_mod_cast Nat.choose_pos (hk i)
    have r := sub_pos.mpr qlt
    unfold atom pmf
    exact mul_pos (hw i) (mul_pos (mul_pos h (pow_pos qpos _)) (pow_pos r _))
  have regA := regular_mass (t:=t) n k w a b A
  have regB := regular_mass (t:=t) n k w a b B
  obtain ⟨M,_,lip⟩ := regB.sub ((constant t ε).mul (regA.add regB))
  have eq : ∑ i, atom n k w a b t i * (A i+B i) = 0 := by
    simp only [mul_add,sum_add_distrib]
    apply boundary (M:=M) interior small _ atCut right
    · intro x l r
      have j := neg_le_abs _ |>.trans (lip x l r)
      linarith only [j]
    · exact add_nonneg (sum_nonneg (fun i _ => mul_nonneg (pos i).le (ha i)))
        (sum_nonneg (fun i _ => mul_nonneg (pos i).le (hb i)))
  have z := full_support _ (fun i => A i+B i) pos (fun i => add_nonneg (ha i) (hb i)) eq o
  constructor <;> linarith only [z,ha o,hb o]

end Axiom.Selective
