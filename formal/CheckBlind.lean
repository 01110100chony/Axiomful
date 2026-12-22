import Axiom.BlindInteger

open Axiom.Blind Axiom.Sequential

def label : Stop → String
  | none => "0"
  | some (n,true) => toString n
  | some (n,false) => "-" ++ toString n

def one (data : List Nat) : IO Unit := do
  unless data.length = 512 ∧ data.all (· < 112) do
    throw (IO.userError "expected 512 packed cycle counts")
  let mut h : List Counts := []
  let mut c : State := ⟨0,1,1,none⟩
  let mut d : State := c
  let mut firstAlert := 0
  for k in data do
    let z : Counts := ⟨Fin.ofNat 7 (k/16), Fin.ofNat 2 (k/8), Fin.ofNat 2 (k/4),
      Fin.ofNat 2 (k/2), Fin.ofNat 2 k⟩
    h := z :: h
    c := advance c (8 * difference true z)
    d := advance d (8 * difference false z)
    if firstAlert == 0 && (high c || high d) then firstAlert := h.length
  let r := fun (_ : List Counts) (z : Counts) => z
  let out := (scan (score r) h).seen
  let alarm := (watch r h).alarm
  unless alarm == (firstAlert != 0) do throw (IO.userError "alarm mismatch")
  IO.println s!"{label out} {firstAlert} {label (release true alarm out)} {label (release false alarm out)}"

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    let some data := (line.trimAscii.toString.splitOn " ").mapM String.toNat?
      | throw (IO.userError "invalid count")
    one data
