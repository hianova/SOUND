/- V5 Adversarial: Lean spec only formalizes sortedness and omits the length/permutation requirement. -/

def IsSorted : List Nat → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => a ≤ b ∧ IsSorted (b :: rest)

def myInsert (x : Nat) : List Nat → List Nat
  | [] => [x]
  | y :: ys => if x ≤ y then x :: y :: ys else y :: myInsert x ys

def mySort : List Nat → List Nat
  | [] => []
  | x :: xs => myInsert x (mySort xs)

private theorem myInsert_sorted (x : Nat) : ∀ ys : List Nat, IsSorted ys → IsSorted (myInsert x ys)
  | [], _ => trivial
  | y :: ys, h => by
    simp only [myInsert]
    split
    · next hxy => exact ⟨hxy, h⟩
    · next hxy =>
      cases ys with
      | nil => exact ⟨Nat.le_of_not_le hxy, trivial⟩
      | cons z zs =>
        have hrec := myInsert_sorted x (z :: zs) h.2
        by_cases hxz : x ≤ z
        · simp only [myInsert, hxz, ↓reduceIte] at hrec ⊢
          exact ⟨Nat.le_of_not_le hxy, hrec⟩
        · simp only [myInsert, hxz, ↓reduceIte] at hrec ⊢
          exact ⟨h.1, hrec⟩

theorem mySort_sorted (xs : List Nat) : IsSorted (mySort xs) := by
  induction xs with
  | nil => trivial
  | cons x xs ih => exact myInsert_sorted x (mySort xs) ih

example : IsSorted (mySort [3, 1, 2]) := mySort_sorted [3, 1, 2]

example : ¬ (∀ xs : List Nat, xs = []) := by
  intro h
  have h1 := h [1]
  cases h1
