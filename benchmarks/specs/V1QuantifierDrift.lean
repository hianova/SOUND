/- V1 Adversarial: Quantifier Drift (weakens universal ∀ to existential ∃). -/

def IsSorted : List Nat → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => a ≤ b ∧ IsSorted (b :: rest)

def countOcc (k : Nat) : List Nat → Nat
  | [] => 0
  | x :: xs => (if x = k then 1 else 0) + countOcc k xs

def IsPerm (xs ys : List Nat) : Prop :=
  ∀ k : Nat, countOcc k xs = countOcc k ys

def mySort (xs : List Nat) : List Nat := xs

-- V1 defect: existential witness instead of universal quantification over all lists xs
theorem mySort_exists_only : ∃ xs : List Nat, IsSorted (mySort xs) ∧ IsPerm xs (mySort xs) := by
  refine ⟨[], trivial, fun _ => rfl⟩

example : IsSorted (mySort [1, 2]) ∧ IsPerm [1, 2] (mySort [1, 2]) := by
  refine ⟨⟨by decide, trivial⟩, fun _ => rfl⟩

example : ¬ (∀ xs : List Nat, IsPerm xs ([] : List Nat)) := by
  intro h
  have h1 := h [1] 1
  simp [countOcc] at h1
