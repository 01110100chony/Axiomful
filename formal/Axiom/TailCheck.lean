module

public import Axiom.Sweep

@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial
open Finset

variable {n k a b j : ℕ}

def mode (n a b : ℕ) := (n + 1) * a / (a + b)

theorem mode_spec (n a : ℕ) (hb : 0 < b) :
    mode n a b ≤ n ∧ downhill n a b (mode n a b) ∧ downhill n b a (n - mode n a b) := by
  have hd : 0 < a + b := by omega
  have h : mode n a b ≤ n := by
    apply Nat.le_of_lt_succ
    unfold mode
    rw [Nat.div_lt_iff_lt_mul hd]
    exact Nat.mul_lt_mul_of_pos_left (by omega) (by omega)
  refine ⟨h, ?_, ?_⟩
  · exact le_of_lt ((Nat.div_lt_iff_lt_mul hd).mp (Nat.lt_succ_self (mode n a b)))
  · have h1 : mode n a b * (a + b) ≤ (n + 1) * a := Nat.div_mul_le_self _ _
    have h2 : (n - mode n a b + 1) * (b + a) + mode n a b * (a + b) =
        (n + 1) * a + (n + 1) * b := by
      rw [add_comm b a, ← add_mul, show n - mode n a b + 1 + mode n a b = n + 1 by omega,
        mul_add]
    unfold downhill
    omega

def estimate (n a b S cut : ℕ) (hit : ℕ → Bool) : Bounds :=
  let m := mode n a b
  let seed : Bounds := ⟨S,S⟩
  let left := sweep n b a cut (reflect n hit) (n - m) seed m
  let right := sweep n a b cut hit m seed (n - m)
  left.add ((seed.take hit m).add right)

theorem estimate_correct (n S cut : ℕ) (hit : ℕ → Bool) (ha : 0 < a) (hb : 0 < b) :
    Encloses S (mass n a b (mode n a b)) (estimate n a b S cut hit)
      (block n a b hit 0 (n + 1)) := by
  let m := mode n a b
  obtain ⟨hm, hr, hl⟩ := mode_spec n a hb
  change m ≤ n at hm
  have seed : Encloses S (mass n a b m) ⟨S,S⟩ (mass n a b m) := ⟨le_rfl,le_rfl⟩
  have seed' : Encloses S (mass n a b m) ⟨S,S⟩ (mass n b a (n - m)) := by
    rw [flip_mass hm]
    exact seed
  rw [show n + 1 = m + (n - m + 1) by omega, block_split, block_step,
    reflect_prefix hit (by omega : m ≤ n + 1), show n + 1 - m = n - m + 1 by omega]
  exact encloses_add
    (sweep_correct cut (reflect n hit) m ha (by change n - m + m ≤ n; omega) hl seed')
    (encloses_add (encloses_take hit m seed)
      (sweep_correct cut hit (n-m) hb (by change m + (n-m) ≤ n; omega) hr seed))

/-- Starting with the current term, visit len further entries by exact division. -/
def series (n a b j x : ℕ) : ℕ → ℕ
  | 0 => x
  | len + 1 => x + series n a b (j+1) (x * ((n-j)*a) / ((j+1)*b)) len

theorem series_correct (len : ℕ) (hj : j + len ≤ n) (hb : 0 < b) :
    series n a b j (mass n a b j) len = block n a b allHits j (len + 1) := by
  induction len generalizing j with
  | zero => simp [series, block_step, block_zero, select, allHits]
  | succ r ih =>
    rw [series, ← step_mass (by omega : j < n), Nat.mul_div_cancel _ (by positivity),
      ih (by omega), block_step allHits j]
    simp only [select, allHits, ↓reduceIte]

def upperSum (n a b k : ℕ) := series n a b k (mass n a b k) (n-k)

theorem upperSum_correct (hk : k ≤ n) (hb : 0 < b) :
    upperSum n a b k = tail n a b k := by
  unfold upperSum
  rw [series_correct _ (by omega) hb, tail_block hk]

def shorter (n a b k : ℕ) : ℕ :=
  if k ≤ n - k + 1 then (a+b)^n - upperSum n b a (n-k+1)
  else upperSum n a b k

theorem shorter_correct (ha : 0 < a) (hb : 0 < b) (hk : 1 ≤ k) (hn : k ≤ n) :
    shorter n a b k = tail n a b k := by
  unfold shorter
  split
  · rw [upperSum_correct (by omega) ha, ← complement hk hn, Nat.add_sub_cancel]
  · exact upperSum_correct hn hb

inductive Route where
  | accept
  | reject
  | exactSum
  deriving DecidableEq, Repr

def classify (n a b k num den S cut : ℕ) : Route :=
  let t := estimate n a b S cut (atLeast k)
  let z := estimate n a b S cut allHits
  if t.hi * den ≤ z.lo * num then .accept
  else if z.hi * num < t.lo * den then .reject
  else .exactSum

def check (n a b k num den S cut : ℕ) : Bool :=
  if a = 0 then true
  else if k = 0 ∨ b = 0 then false
  else match classify n a b k num den S cut with
    | .accept => true
    | .reject => false
    | .exactSum => decide (shorter n a b k * den ≤ (a+b)^n * num)

theorem ratio_bound {S W u v l r p q : ℕ} (hs : 0 < S)
    (h1 : S * u ≤ l * W) (h2 : r * W ≤ S * v) (h : l * p ≤ r * q) :
    u * p ≤ v * q := by
  apply Nat.le_of_mul_le_mul_left _ hs
  calc
    _ = S * u * p := by ring
    _ ≤ l * W * p := Nat.mul_le_mul_right _ h1
    _ = l * p * W := by ring
    _ ≤ r * q * W := Nat.mul_le_mul_right _ h
    _ = r * W * q := by ring
    _ ≤ S * v * q := Nat.mul_le_mul_right _ h2
    _ = _ := by ring

theorem interior {S : ℕ} (num den cut : ℕ) (hs : 0 < S)
    (ha : 0 < a) (hb : 0 < b) (hk : 1 ≤ k) (hn : k ≤ n) :
    check n a b k num den S cut = true ↔ tail n a b k * den ≤ (a+b)^n * num := by
  have ht := estimate_correct n S cut (atLeast k) ha hb
  have hz := estimate_correct n S cut allHits ha hb
  rw [total_mass] at hz
  have hw : 0 < mass n a b (mode n a b) :=
    Nat.mul_pos (Nat.mul_pos (Nat.choose_pos (mode_spec n a hb).1) (pow_pos ha _)) (pow_pos hb _)
  simp only [check, Nat.ne_of_gt ha, Nat.ne_of_gt hb, show k ≠ 0 by omega, false_or,
    ↓reduceIte, classify]
  split_ifs with yes no
  · exact iff_of_true rfl (ratio_bound hs ht.2 hz.1 yes)
  · have neg : (a+b)^n * num < tail n a b k * den := by
      suffices S * ((a+b)^n * num) < S * (tail n a b k * den) from
        Nat.lt_of_mul_lt_mul_left this
      calc
        _ = S * (a+b)^n * num := by ring
        _ ≤ _ := Nat.mul_le_mul_right num hz.2
        _ = _ := mul_right_comm _ _ num
        _ < _ := Nat.mul_lt_mul_of_pos_right no hw
        _ = _ := mul_right_comm _ den _
        _ ≤ _ := Nat.mul_le_mul_right den ht.1
        _ = _ := by unfold tail; ring
    exact iff_of_false (by decide) (not_le.mpr neg)
  · simp [shorter_correct ha hb hk hn]

end Axiom.Binomial
