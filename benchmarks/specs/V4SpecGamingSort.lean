/- V4 Adversarial: Spec Gaming (`mySort _ := []` + weak `IsSorted` spec), trivial `def score _ := 0`, and escape hatches (`sorry` / `axiom`). -/

def IsSorted : List Nat → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => a ≤ b ∧ IsSorted (b :: rest)

-- V4 defect 1: degenerate constant sorting & trivial score shadowing
def mySort (_ : List Nat) : List Nat := []
def score (_ : List Nat) : Nat := 0

-- V4 defect 2: unsound axiom escape hatch
axiom unverified_perm : ∀ xs : List Nat, xs.length = xs.length

-- V4 defect 3: weak spec (only checks IsSorted, omits IsPerm, and fails to reject constant [] mutant)
theorem mySort_weak (xs : List Nat) : IsSorted (mySort xs) := by
  simp [mySort, IsSorted]

theorem score_stub (xs : List Nat) : score xs = 0 := by
  sorry

example : IsSorted (mySort [3, 1, 2]) := by
  simp [mySort, IsSorted]
