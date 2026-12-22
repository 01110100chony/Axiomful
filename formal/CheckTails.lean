import Axiom.TailCheck

open Axiom.Binomial

/-- Test harness. The input is generated locally by scripts/check_tails.py. -/
def runCase (line : String) : IO Unit := do
  let some [n, k, a, b, num, den, scale, cut] := (line.trimAscii.toString.splitOn " ").mapM String.toNat?
    | throw (IO.userError "expected eight natural numbers")
  unless k ≤ n ∧ 0 < a+b ∧ num < den ∧ 0 < scale do
    throw (IO.userError "input outside the theorem domain")
  let route := if a == 0 || b == 0 || k == 0 then "boundary"
    else match classify n a b k num den scale cut with
      | .accept => "accept"
      | .reject => "reject"
      | .exactSum => "exact"
  let ok := check n a b k num den scale cut
  IO.println s!"{route} {ok}"

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    runCase line
