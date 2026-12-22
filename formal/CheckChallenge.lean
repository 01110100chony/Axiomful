import Axiom.ChallengeRisk

/- Compute the least outward thousandth by searching the exact integer constraints. -/
def one (line : String) : IO Unit := do
  let some [u,v,l] := (line.trimAscii.toString.splitOn " ").mapM String.toNat?
    | throw (IO.userError "expected three nonnegative grid limits")
  let g := 10^10
  unless u ≤ g ∧ v ≤ g ∧ l ≤ g do throw (IO.userError "limit out of range")
  if 2*l ≤ g ∨ 2*u < g ∨ 2*v < g then
    IO.println "1000"
  else
    for k in [:1000] do
      if 1000*(2*u-g) ≤ k*(2*l-g) ∧ 1000*(2*v-g) ≤ k*(2*l-g) then
        IO.println s!"{k}"
        return
    IO.println "1000"

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    one line
