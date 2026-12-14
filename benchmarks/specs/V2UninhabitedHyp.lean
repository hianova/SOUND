/- V2 Adversarial: Uninhabited / Contradictory Hypothesis without `example` inhabitance witness. -/

def safeStep (x : Nat) : Nat := x

-- V2 defect: contradictory hypotheses (x > 10 and x < 5) and zero `example` inhabitance witness
theorem safeStep_vacuous (x : Nat) (h1 : x > 10) (h2 : x < 5) : safeStep x ≥ 1 := by
  omega

example : ¬ (∀ x : Nat, safeStep x = 0) := by
  intro h
  have h1 := h 1
  simp [safeStep] at h1
