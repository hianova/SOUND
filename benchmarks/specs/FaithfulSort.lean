/- Faithful sorting specification benchmark (Pure Lean 4 Init, 0 sorry, 0 axiom). -/

def IsSorted : List Nat → Prop
  | [] => True
  | [_] => True
  | a :: b :: rest => a ≤ b ∧ IsSorted (b :: rest)

def countOcc (k : Nat) : List Nat → Nat
  | [] => 0
  | x :: xs => (if x = k then 1 else 0) + countOcc k xs

def IsPerm (xs ys : List Nat) : Prop :=
  ∀ k : Nat, countOcc k xs = countOcc k ys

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
      | nil =>
        have hyx : y ≤ x := Nat.le_of_not_le hxy
        exact ⟨hyx, trivial⟩
      | cons z zs =>
        have hyz : y ≤ z := h.1
        have hzs : IsSorted (z :: zs) := h.2
        have hrec := myInsert_sorted x (z :: zs) hzs
        by_cases hxz : x ≤ z
        · simp only [myInsert, hxz, ↓reduceIte] at hrec ⊢
          exact ⟨Nat.le_of_not_le hxy, hrec⟩
        · simp only [myInsert, hxz, ↓reduceIte] at hrec ⊢
          exact ⟨hyz, hrec⟩

private theorem countOcc_myInsert (k x : Nat) :
    ∀ ys : List Nat, countOcc k (myInsert x ys) = (if x = k then 1 else 0) + countOcc k ys
  | [] => by simp [myInsert, countOcc]
  | y :: ys => by
    simp only [myInsert]
    split
    · simp [countOcc]
    · simp [countOcc, countOcc_myInsert k x ys]
      omega

private theorem myInsert_length (x : Nat) : ∀ ys : List Nat, (myInsert x ys).length = ys.length + 1
  | [] => rfl
  | y :: ys => by
    simp only [myInsert]
    split
    · rfl
    · simp [myInsert_length x ys]

theorem mySort_sorted (xs : List Nat) : IsSorted (mySort xs) := by
  induction xs with
  | nil => trivial
  | cons x xs ih => exact myInsert_sorted x (mySort xs) ih

theorem mySort_perm_length (xs : List Nat) :
    IsPerm xs (mySort xs) ∧ (mySort xs).length = xs.length := by
  induction xs with
  | nil =>
    refine ⟨fun _ => rfl, rfl⟩
  | cons x xs ih =>
    refine ⟨?_, ?_⟩
    · intro k
      simp only [mySort, countOcc, countOcc_myInsert]
      have hk := ih.1 k
      omega
    · simp only [mySort, myInsert_length, ih.2, List.length_cons]

-- Explicit positive inhabitance witness (non-vacuous instance)
example : IsSorted (mySort [3, 1, 2]) ∧ (mySort [3, 1, 2]).length = 3 := by
  refine ⟨mySort_sorted [3, 1, 2], (mySort_perm_length [3, 1, 2]).2⟩

-- Explicit adversarial mutant rejection witness (constant [] mutant fails IsPerm)
-- @spec-mutant name=const_empty_sort rejected=true
example : ¬ (∀ xs : List Nat, IsPerm xs ([] : List Nat)) := by
  intro h
  have h1 := h [1] 1
  simp [countOcc] at h1
