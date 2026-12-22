module

public import Axiom.Binomial

/- Certified integer enclosures. S scales the mode and W is its true integer mass. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial

structure Bounds where
  lo : ℕ
  hi : ℕ
  deriving Repr

def Bounds.add (x y : Bounds) : Bounds := ⟨x.lo + y.lo, x.hi + y.hi⟩

def Bounds.take (hit : ℕ → Bool) (j : ℕ) (x : Bounds) : Bounds :=
  ⟨select hit j x.lo, select hit j x.hi⟩

def Bounds.step (x : Bounds) (t s : ℕ) : Bounds :=
  ⟨x.lo * t / s, (x.hi * t + s - 1) / s⟩

def Encloses (S W : ℕ) (x : Bounds) (v : ℕ) : Prop :=
  x.lo * W ≤ S * v ∧ S * v ≤ x.hi * W

variable {S W u v j n a b t s : ℕ} {x y : Bounds}

theorem encloses_add (hx : Encloses S W x u) (hy : Encloses S W y v) :
    Encloses S W (x.add y) (u + v) := by
  simp only [Encloses, Bounds.add, add_mul, mul_add]
  exact ⟨Nat.add_le_add hx.1 hy.1, Nat.add_le_add hx.2 hy.2⟩

theorem encloses_take (hit : ℕ → Bool) (i : ℕ) (hx : Encloses S W x u) :
    Encloses S W (Bounds.take hit i x) (select hit i u) := by
  unfold Bounds.take select
  split
  · exact hx
  · simp [Encloses]

theorem ceil_bound (r : ℕ) (hs : 0 < s) : r ≤ ((r + s - 1) / s) * s := by
  have h := Nat.div_add_mod (r + s - 1) s
  have l := Nat.mod_lt (r + s - 1) hs
  rw [mul_comm s] at h
  omega

theorem encloses_step (hx : Encloses S W x u) (hs : 0 < s) (eq : v * s = u * t) :
    Encloses S W (x.step t s) v := by
  constructor
  · apply Nat.le_of_mul_le_mul_right _ hs
    calc
      _ = (x.lo * t / s * s) * W := by simp only [Bounds.step, mul_right_comm _ W s]
      _ ≤ x.lo * t * W := Nat.mul_le_mul_right _ (Nat.div_mul_le_self _ _)
      _ = x.lo * W * t := by ring
      _ ≤ S * u * t := Nat.mul_le_mul_right _ hx.1
      _ = S * v * s := by rw [mul_assoc S v, eq, mul_assoc]
  · apply Nat.le_of_mul_le_mul_right _ hs
    calc
      S * v * s = S * u * t := by rw [mul_assoc S v, eq, mul_assoc]
      _ ≤ x.hi * W * t := Nat.mul_le_mul_right _ hx.2
      _ = x.hi * t * W := by ring
      _ ≤ ((x.hi * t + s - 1) / s * s) * W := Nat.mul_le_mul_right _ (ceil_bound _ hs)
      _ = _ := by simp only [Bounds.step, mul_right_comm _ W s]

def downhill (n a b j : ℕ) : Prop := (n + 1) * a ≤ (j + 1) * (a + b)

theorem downhill_next (h : downhill n a b j) : downhill n a b (j + 1) :=
  le_trans h (Nat.mul_le_mul_right _ (Nat.le_succ _))

theorem mass_le_next_bound (h : downhill n a b j) (hj : j < n) (hb : 0 < b) :
    mass n a b (j + 1) ≤ mass n a b j := by
  have r : (n - j) * a ≤ (j + 1) * b := by
    unfold downhill at h
    have aux : (n - j) * a + j * a = n * a := by
      rw [← add_mul, Nat.sub_add_cancel (by omega)]
    rw [mul_add, add_mul n, add_mul j, one_mul] at h
    omega
  apply Nat.le_of_mul_le_mul_right _ (Nat.mul_pos (Nat.succ_pos j) hb)
  rw [step_mass hj]
  exact Nat.mul_le_mul_left _ r

/-- The omitted block has at most len entries, even when all of them hit. -/
theorem omitted (hit : ℕ → Bool) (len : ℕ) (hb : 0 < b) (hj : j + len ≤ n)
    (h : downhill n a b j) (hu : S * mass n a b j ≤ u * W) :
    S * block n a b hit (j + 1) len ≤ len * u * W := by
  induction len generalizing j with
  | zero => simp [block_zero]
  | succ r ih =>
    have hm := (Nat.mul_le_mul_left S (mass_le_next_bound h (by omega) hb)).trans hu
    rw [block_step, mul_add, Nat.succ_mul, add_mul, add_comm (r * u * W)]
    apply Nat.add_le_add _ (ih (by omega : j + 1 + r ≤ n) (downhill_next h) hm)
    unfold select
    split
    · exact hm
    · simp

/-- Sum entries strictly after j. At a cutoff charge the entire remainder to the upper sum. -/
def sweep (n a b cut : ℕ) (hit : ℕ → Bool) (j : ℕ) (x : Bounds) : ℕ → Bounds
  | 0 => ⟨0, 0⟩
  | len + 1 =>
    if x.hi ≤ cut then ⟨0, (len + 1) * x.hi⟩
    else
      let y := x.step ((n - j) * a) ((j + 1) * b)
      (y.take hit (j + 1)).add (sweep n a b cut hit (j + 1) y len)

theorem sweep_correct (cut : ℕ) (hit : ℕ → Bool) (len : ℕ)
    (hb : 0 < b) (hj : j + len ≤ n) (h : downhill n a b j)
    (hx : Encloses S W x (mass n a b j)) :
    Encloses S W (sweep n a b cut hit j x len) (block n a b hit (j + 1) len) := by
  induction len generalizing x j with
  | zero => simp [sweep, block_zero, Encloses]
  | succ r ih =>
    rw [sweep]
    split
    · exact ⟨by simp, omitted hit (r + 1) hb hj h hx.2⟩
    · rw [block_step]
      have hy := encloses_step hx (Nat.mul_pos (Nat.succ_pos j) hb) (step_mass (by omega))
      exact encloses_add (encloses_take hit (j + 1) hy)
        (ih (by omega : j + 1 + r ≤ n) (downhill_next h) hy)

end Axiom.Binomial
