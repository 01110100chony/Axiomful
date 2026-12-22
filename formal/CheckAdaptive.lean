import Axiom.RationalPlan

open Axiom.Adaptive

/-- Compute the charged sample size and the unrounded per-side allowance. -/
def runCase (line : String) : IO Unit := do
  let some [code, weighted, priority, m, d, sid, z, i, u, v, main, cal, base, extra] :=
      (line.trimAscii.toString.splitOn " ").mapM String.toNat?
    | throw (IO.userError "expected fourteen natural numbers")
  unless m ≥ 2 ∧ sid ≤ d ∧ z < m ∧ i < m ∧ 0 < u ∧ u < v ∧ weighted ≤ 1 ∧ priority ≤ 1 do
    throw (IO.userError "invalid design row")
  let action : Action ← match code with
    | 0 => pure .stop
    | 1 => pure .refine
    | 2 => pure .measure
    | 3 => pure .calibrate
    | _ => throw (IO.userError "unknown action")
  let s : Stream d ← if sid = 0 then pure none else
    if h : sid - 1 < d then pure (some ⟨sid-1,h⟩) else throw (IO.userError "invalid stream")
  let t := ticks (weighted == 1) main cal
  let n := base + if extend (charge action s) s then extra else 0
  let (r, q) := allocation m d u v t action (priority == 1) (i == z)
  IO.println s!"{t} {n} {r} {q}"

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    runCase line
