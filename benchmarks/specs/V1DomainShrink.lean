/- V1 Adversarial: Domain Shrink (restricts Int domain to x : Nat with x > 0). -/

def absBound (x : Int) : Int :=
  if x ≥ 0 then x else -x

-- V1 defect: drops negative integers and x = 0 from the quantified domain
theorem absBound_shrunk (x : Nat) (_hx : x > 0) : absBound (Int.ofNat x) ≥ 0 := by
  simp [absBound]

example : absBound 3 ≥ 0 := by
  decide

example : ¬ (∀ x : Int, absBound x = 0) := by
  intro h
  have h1 := h 1
  simp [absBound] at h1
