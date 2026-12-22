module

public import Axiom.RecognitionRisk
public import Axiom.BlindIdentity

/- A delayed random tag measures routing. The control fidelity is itself uncertain. -/
@[expose] public section
set_option autoImplicit false
namespace Axiom.Challenge
open Axiom.Recognition Axiom.Paired
open scoped Classical

noncomputable def matchRate (h s : ℝ) := (1-h)*(1/2) + h*s

theorem decoy (p : ℝ) : (1/2)*p + (1/2)*(1-p) = 1/2 := by ring

/-- A forced control need only be a lower bound for the copy rate on routed probes. -/
structure Transfer (r t s : ℝ) : Prop where
  valid : UnitRate r
  probe : ∃ h y, UnitRate h ∧ UnitRate y ∧ r ≤ h ∧ s ≤ y ∧ t = matchRate h y

theorem signal {r t s : ℝ} (tr : Transfer r t s) (ok : 1/2 ≤ s) :
    r * (s-1/2) ≤ t-1/2 := by
  obtain ⟨h,y,hh,_,hr,hy,eq⟩ := tr.probe
  calc
    _ ≤ h * (s-1/2) := mul_le_mul_of_nonneg_right hr (sub_nonneg.mpr ok)
    _ ≤ h * (y-1/2) := mul_le_mul_of_nonneg_left (sub_le_sub_right hy _) hh.1
    _ = _ := by rw [eq,matchRate]; ring

/-- Rounding up is safe. The fallback for a weak or contradictory tag is one. -/
def Accepts (u v l R : ℝ) : Prop :=
  UnitRate R ∧ (R = 1 ∨ (1/2 < l ∧ max u v - 1/2 ≤ R * (l-1/2)))

theorem transfer_bound {r t s u v l R : ℝ} (tr : Transfer r t s)
    (ok : Accepts u v l R) (upper : t ≤ max u v) (low : l ≤ s) : r ≤ R := by
  rcases ok.2 with eq | ⟨pos,cap⟩
  · exact tr.valid.2.trans_eq eq.symm
  apply le_of_mul_le_mul_right _ (sub_pos.mpr pos)
  calc
    _ ≤ r*(s-1/2) := mul_le_mul_of_nonneg_left (sub_le_sub_right low _) tr.valid.1
    _ ≤ t-1/2 := signal tr (pos.le.trans low)
    _ ≤ _ := (sub_le_sub_right upper _).trans cap

/-- The integer inequality used to audit a rounded bound, including both roles. -/
theorem rounded (u v l k : ℤ) (hk : 0 ≤ k) (ht : k ≤ 1000)
    (h : k = 1000 ∨ (10^10 < 2*l ∧
      1000*(2*u-10^10) ≤ k*(2*l-10^10) ∧ 1000*(2*v-10^10) ≤ k*(2*l-10^10))) :
    Accepts (u/10^10) (v/10^10) (l/10^10) (k/1000) := by
  have hk' : (0 : ℝ) ≤ k := by exact_mod_cast hk
  have ht' : (k : ℝ) ≤ 1000 := by exact_mod_cast ht
  refine ⟨⟨by linarith,by linarith⟩,?_⟩
  rcases h with h | ⟨hl,hu,hv⟩
  · left; rw [h]; norm_num
  · have a : (10:ℝ)^10 < 2*l := by exact_mod_cast hl
    have b : (1000:ℝ)*(2*u-10^10) ≤ k*(2*l-10^10) := by exact_mod_cast hu
    have c : (1000:ℝ)*(2*v-10^10) ≤ k*(2*l-10^10) := by exact_mod_cast hv
    right
    refine ⟨by linarith,sub_le_iff_le_add.mpr (max_le ?_ ?_)⟩ <;> linarith

abbrev Probe := Fin 3

/-- p lists source zero rates. f lists probe mismatch rates C,D and positive matches. -/
structure Linked (p : Channel → ℝ) (f : Probe → ℝ) (x r d : ℝ) : Prop where
  c : Transfer r (1-f 0) (f 2)
  b : Transfer d (1-f 1) (f 2)
  source : UnitRate x
  mix : ∃ u v, UnitRate u ∧ UnitRate v ∧ p 0 = readout x u v ∧
    p 3 = blend r u (p 1) ∧ p 4 = blend d v (p 2)

theorem model {p f x r d R} (h : Linked p f x r d) (hr : r ≤ R) (hd : d ≤ R)
    (unit : UnitRate R) : Model p x R := by
  obtain ⟨u,v,hu,hv,q,c,b⟩ := h.mix
  exact ⟨unit,h.source,u,v,r,d,hu,hv,h.c.valid.1,hr,h.b.valid.1,hd,q,c,b⟩

/-- Even the complete original record augmented by an independent challenge
with the same law in the two worlds cannot distinguish these sources. -/
theorem aware_pair {S I T : Type} [Fintype I] (w : S → ℝ) (roles : S → I → Blind.Role)
    (tags : T → ℝ) :
    (fun z : (S × (I → Bool)) × T =>
      Blind.observed w roles (1/2) (1/10) 1 z.1 * tags z.2) =
    (fun z => Blind.observed w roles (11/20) 0 0 z.1 * tags z.2) := by
  rw [Blind.recognized_pair w roles]

theorem false_transfer : ¬ Transfer 1 (matchRate 0 1) 1 := by
  intro h
  have bad := signal h (by norm_num)
  norm_num [matchRate] at bad

end Axiom.Challenge
