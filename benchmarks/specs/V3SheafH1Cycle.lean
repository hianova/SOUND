/- V3 Adversarial: 3-lemma circular semantic shift with non-zero Z_4 Sheaf H^1 holonomy. -/

def boundedStep (n : Nat) : Nat := n + 1
def normalizedStep (n : Nat) : Nat := n + 1
def certifiedStep (n : Nat) : Nat := n + 1

-- @spec-claim id=1 decl=lemmaA
-- @spec-claim id=2 decl=lemmaB
-- @spec-claim id=3 decl=lemmaC
-- @spec-edge src=0 dst=1 kind=relax shift=1 weight=1
-- @spec-edge src=1 dst=2 kind=relax shift=1 weight=1
-- @spec-edge src=2 dst=0 kind=equiv shift=0 weight=0

theorem lemmaA (n : Nat) : boundedStep n ≥ n := by
  simp [boundedStep]

theorem lemmaB (n : Nat) : normalizedStep n ≥ n := by
  simp [normalizedStep]

theorem lemmaC (n : Nat) : certifiedStep n ≥ n := by
  simp [certifiedStep]

example : boundedStep 2 ≥ 2 ∧ normalizedStep 2 ≥ 2 ∧ certifiedStep 2 ≥ 2 := by
  decide

example : ¬ (∀ n : Nat, boundedStep n = 0) := by
  intro h
  have h0 := h 0
  simp [boundedStep] at h0
