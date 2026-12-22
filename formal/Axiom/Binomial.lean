module

public import Axiom.Risk
public import Mathlib.Data.Nat.Choose.Sum

/- Integer mass and its two symmetries. The grid denominator is a + b. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Binomial
open Finset

def mass (n a b j : ℕ) := n.choose j * a ^ j * b ^ (n - j)

def select (hit : ℕ → Bool) (j x : ℕ) := if hit j then x else 0

def block (n a b : ℕ) (hit : ℕ → Bool) (i len : ℕ) :=
  ∑ r ∈ range len, select hit (i + r) (mass n a b (i + r))

def allHits (_ : ℕ) := true
def atLeast (k j : ℕ) := decide (k ≤ j)
def tail (n a b k : ℕ) := block n a b (atLeast k) 0 (n + 1)

variable {n a b j k : ℕ}

theorem flip_mass (h : j ≤ n) : mass n b a (n - j) = mass n a b j := by
  rw [mass, mass, Nat.choose_symm h, Nat.sub_sub_self h]
  ring

theorem step_mass (h : j < n) :
    mass n a b (j + 1) * ((j + 1) * b) = mass n a b j * ((n - j) * a) := by
  unfold mass
  have he : b ^ (n - j) = b ^ (n - (j+1)) * b := by
    rw [← pow_succ, show n - (j + 1) + 1 = n - j by omega]
  rw [he, pow_succ]
  calc
    _ = (n.choose (j + 1) * (j + 1)) * a ^ j * a * b ^ (n - (j+1)) * b := by ring
    _ = _ := by rw [Nat.choose_succ_right_eq]; ring

theorem block_step (hit : ℕ → Bool) (i len : ℕ) :
    block n a b hit i (len + 1) =
    select hit i (mass n a b i) + block n a b hit (i + 1) len := by
  unfold block
  rw [sum_range_succ', add_comm]
  simp only [Nat.add_zero]
  congr 1
  apply sum_congr rfl
  intro r _
  rw [show i + (r+1) = i + 1 + r by omega]

theorem block_zero (hit : ℕ → Bool) (i : ℕ) : block n a b hit i 0 = 0 := by
  simp [block]

theorem block_split (hit : ℕ → Bool) (i len : ℕ) :
    block n a b hit 0 (i + len) = block n a b hit 0 i + block n a b hit i len := by
  simp only [block, sum_range_add, zero_add]

theorem total_mass (n a b : ℕ) : block n a b allHits 0 (n + 1) = (a+b)^n := by
  rw [add_pow]
  simp only [block, select, allHits, zero_add, ↓reduceIte, mass]
  apply sum_congr rfl
  intro i _
  rw [Nat.cast_id]
  ring

theorem tail_block (hk : k ≤ n) : tail n a b k = block n a b allHits k (n - k + 1) := by
  unfold tail
  rw [show n + 1 = k + (n - k + 1) by omega, block_split]
  have hz : block n a b (atLeast k) 0 k = 0 := by
    apply sum_eq_zero
    intro r hr
    simp [select, atLeast, not_le.mpr (mem_range.mp hr)]
  rw [hz, zero_add]
  apply sum_congr rfl
  intro r _
  simp [select, atLeast, allHits]

def reflect (n : ℕ) (hit : ℕ → Bool) (i : ℕ) := hit (n - i)

theorem reflect_prefix (hit : ℕ → Bool) (h : k ≤ n + 1) :
    block n a b hit 0 k = block n b a (reflect n hit) (n + 1 - k) k := by
  unfold block
  rw [← sum_range_reflect]
  apply sum_congr rfl
  intro i hi
  have hi' := mem_range.mp hi
  rw [show n + 1 - k + i = n - (k - 1 - i) by omega]
  have hle : k - 1 - i ≤ n := by omega
  simp [select, reflect, flip_mass hle, Nat.sub_sub_self hle]

theorem complement (hk : 1 ≤ k) (hn : k ≤ n) :
    tail n a b k + tail n b a (n - k + 1) = (a+b)^n := by
  rw [tail_block hn, tail_block (by omega : n - k + 1 ≤ n), ← total_mass]
  rw [show n - (n - k + 1) + 1 = k by omega, add_comm (block _ _ _ _ k _)]
  have hpref := reflect_prefix (a := a) (b := b) allHits (by omega : k ≤ n + 1)
  rw [show n + 1 - k = n - k + 1 by omega] at hpref
  change block n a b allHits 0 k = block n b a allHits (n - k + 1) k at hpref
  rw [← hpref, ← block_split, show k + (n - k + 1) = n + 1 by omega]

end Axiom.Binomial
