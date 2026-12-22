import Axiom.SequentialInteger

open Axiom.Sequential

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let some (n :: data) := (line.trimAscii.toString.splitOn " ").mapM String.toNat?
      | throw (IO.userError "expected length and offset scores")
    unless data.length = n ∧ n ≤ 512 ∧ data.all (· ≤ 16) do
      throw (IO.userError "invalid path")
    let scores := data.reverse.map (fun k => (k : Int) - 8)
    let state := scan (fun _ z => z) scores
    match state.seen with
    | some (i, true) => IO.println s!"{i} above"
    | some (i, false) => IO.println s!"{i} at_or_below"
    | none => IO.println (if n = 512 then "512 inconclusive" else s!"{n} continue")
