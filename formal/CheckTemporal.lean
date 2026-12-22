import Axiom.Temporal

/- Direct integer replay of the score histograms, with no floating logarithms. -/
def runTemporal (line : String) : IO Unit := do
  let some bins := (line.trimAscii.toString.splitOn " ").mapM String.toNat?
    | throw (IO.userError "expected natural counts")
  unless bins.length = 17 ∧ bins.sum = 512 do
    throw (IO.userError "invalid score histogram")
  let mut pos := 1
  let mut neg := 1
  for (i,k) in bins.zipIdx.map (fun t => (t.2,t.1)) do
    pos := pos * (8+i)^k
    neg := neg * (24-i)^k
  let limit := 20 * 16^512
  if limit ≤ pos ∧ limit ≤ neg then
    throw (IO.userError "both directions crossed")
  IO.println (if limit ≤ pos then "above" else if limit ≤ neg then "at_or_below" else "inconclusive")

def main : IO Unit := do
  let stdin ← IO.getStdin
  repeat
    let line ← stdin.getLine
    if line.isEmpty then break
    runTemporal line
