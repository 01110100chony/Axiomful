import Axiom.RecognitionRisk

/- Execute a rational copy of the real projection for differential checks. -/
abbrev BandQ := Rat × Rat

def inferred (l h a b r : Rat) : BandQ :=
  let lo := if r = 1 then (if l ≤ b then 0 else l)
            else max 0 (min l ((l-r*b)/(1-r)))
  let hi := if r = 1 then (if a ≤ h then 1 else h)
            else min 1 (max h ((h-r*a)/(1-r)))
  (lo,hi)

def clipped (s t : Rat) : BandQ :=
  if 0 < s then (0,min 1 (t/s))
  else if s < 0 then (max 0 (t/s),1)
  else if 0 ≤ t then (0,1) else (1,0)

def one (line : String) : IO Unit := do
  let some [r,k,g,i,j,a,b,c,d,e,f,h,m] := (line.trimAscii.toString.splitOn " ").mapM String.toNat?
    | throw (IO.userError "expected cap numerator, denominator, grid and ten endpoints")
  unless 0 < k ∧ r ≤ k ∧ 0 < g do throw (IO.userError "invalid cap or scale")
  let y (v : Nat) : Rat := v / (g : Rat)
  let cap : Rat := r / (k : Rat)
  let u := inferred (y e) (y f) (y a) (y b) cap
  let v := inferred (y h) (y m) (y c) (y d) cap
  let left := clipped (u.1-v.1) (y j-v.1)
  let right := clipped (v.2-u.2) (v.2-y i)
  let l := max left.1 right.1
  let t := min left.2 right.2
  if t < l then IO.println "empty"
  else
    let outcome := if 1/2 < l then "above" else if t ≤ 1/2 then "at_or_below" else "inconclusive"
    IO.println s!"{l.num} {l.den} {t.num} {t.den} {outcome}"

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    one line
