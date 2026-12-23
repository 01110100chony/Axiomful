-- Generated from verified binary bands by scripts/formal.py.
module

public import Axiom.Binary

@[expose] public section
set_option autoImplicit false
set_option maxHeartbeats 4000000
namespace Axiom.BinaryExample
open Axiom.Recognition Axiom.Paired

noncomputable def q : Recognition.Box := ⟨6685329733/10000000000, 7653333054/10000000000⟩
noncomputable def a : Recognition.Box := ⟨8610444783/10000000000, 10000000000/10000000000⟩
noncomputable def b : Recognition.Box := ⟨252683844/10000000000, 3276069127/10000000000⟩
noncomputable def answer := Binary.select (project q a b) false

theorem endpoints : answer.lo = (1136420202/2241310291 : ℝ) ∧ answer.hi = (2466883070/2785920313 : ℝ) := by
  norm_num [answer, Binary.select, Binary.flip, project, intersect, cut, q, a, b, max_def, min_def]

theorem nonempty : answer.lo ≤ answer.hi := by
  rw [endpoints.1,endpoints.2]
  norm_num

theorem exact_set (x : ℝ) :
    answer.Has (Binary.target x false) ↔
    UnitRate x ∧ ∃ u v, a.Has u ∧ b.Has v ∧ q.Has (readout x u v) := by
  apply Binary.exact_projection
  all_goals norm_num [Recognition.Box.Valid, q, a, b]

theorem decision : Binary.decide answer (1/2 : ℝ) = .above := by
  norm_num [Binary.decide, endpoints.1, endpoints.2]

theorem correct {x u v : ℝ} (hx : UnitRate x)
    (ha : a.Has u) (hb : b.Has v) (hq : q.Has (readout x u v)) :
    Certificate.Consistent .above (Binary.target x false) (1/2 : ℝ) := by
  rw [← decision]
  exact Binary.decision_sound ((exact_set x).mpr ⟨hx,u,v,ha,hb,hq⟩) _

end Axiom.BinaryExample
