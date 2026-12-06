/-
  Sound.KochenSpeckerCert — Pure-Init 3D Kochen-Specker Sheaf Contextuality Proof
  ================================================================================
  Formalizes Conway-Kochen's 31-ray integer vector set in Z^3 (71 orthogonal
  edges, 17 complete orthogonal triads) as an explicit locally consistent,
  globally obstructed contextuality sheaf (H^1 != 0 / no 0-1 coloring).
  Zero external imports; kernel-checked Pure-Init proof (zero holes, zero ofReduceBool).
-/

namespace Sound.KochenSpeckerCert

structure Vec3 where
  x : Int
  y : Int
  z : Int
  deriving DecidableEq, Repr

def dot3 (u v : Vec3) : Int :=
  u.x * v.x + u.y * v.y + u.z * v.z

def cross3 (u v : Vec3) : Vec3 :=
  ⟨u.y * v.z - u.z * v.y, u.z * v.x - u.x * v.z, u.x * v.y - u.y * v.x⟩

def ckRays : List Vec3 :=
  [⟨0, 0, 1⟩, ⟨0, 1, -2⟩, ⟨0, 1, -1⟩, ⟨0, 1, 0⟩, ⟨0, 1, 1⟩, ⟨0, 1, 2⟩, ⟨0, 2, -1⟩, ⟨0, 2, 1⟩, ⟨1, -2, -1⟩, ⟨1, -2, 0⟩, ⟨1, -2, 1⟩, ⟨1, -1, -1⟩, ⟨1, -1, 0⟩, ⟨1, -1, 1⟩, ⟨1, -1, 2⟩, ⟨1, 0, -1⟩, ⟨1, 0, 0⟩, ⟨1, 0, 1⟩, ⟨1, 0, 2⟩, ⟨1, 1, -1⟩, ⟨1, 1, 0⟩, ⟨1, 1, 1⟩, ⟨1, 1, 2⟩, ⟨1, 2, -1⟩, ⟨1, 2, 0⟩, ⟨1, 2, 1⟩, ⟨2, -1, -1⟩, ⟨2, -1, 0⟩, ⟨2, 0, -1⟩, ⟨2, 1, -1⟩, ⟨2, 1, 0⟩]

def ckAt (i : Fin 31) : Vec3 :=
  match i.val with
  | 0 => ⟨0, 0, 1⟩
  | 1 => ⟨0, 1, -2⟩
  | 2 => ⟨0, 1, -1⟩
  | 3 => ⟨0, 1, 0⟩
  | 4 => ⟨0, 1, 1⟩
  | 5 => ⟨0, 1, 2⟩
  | 6 => ⟨0, 2, -1⟩
  | 7 => ⟨0, 2, 1⟩
  | 8 => ⟨1, -2, -1⟩
  | 9 => ⟨1, -2, 0⟩
  | 10 => ⟨1, -2, 1⟩
  | 11 => ⟨1, -1, -1⟩
  | 12 => ⟨1, -1, 0⟩
  | 13 => ⟨1, -1, 1⟩
  | 14 => ⟨1, -1, 2⟩
  | 15 => ⟨1, 0, -1⟩
  | 16 => ⟨1, 0, 0⟩
  | 17 => ⟨1, 0, 1⟩
  | 18 => ⟨1, 0, 2⟩
  | 19 => ⟨1, 1, -1⟩
  | 20 => ⟨1, 1, 0⟩
  | 21 => ⟨1, 1, 1⟩
  | 22 => ⟨1, 1, 2⟩
  | 23 => ⟨1, 2, -1⟩
  | 24 => ⟨1, 2, 0⟩
  | 25 => ⟨1, 2, 1⟩
  | 26 => ⟨2, -1, -1⟩
  | 27 => ⟨2, -1, 0⟩
  | 28 => ⟨2, 0, -1⟩
  | 29 => ⟨2, 1, -1⟩
  | 30 => ⟨2, 1, 0⟩
  | _ => ⟨0, 0, 0⟩

def ckTriads : List (Fin 31 × Fin 31 × Fin 31) :=
  [(⟨0, by omega⟩, ⟨3, by omega⟩, ⟨16, by omega⟩), (⟨0, by omega⟩, ⟨9, by omega⟩, ⟨30, by omega⟩), (⟨0, by omega⟩, ⟨12, by omega⟩, ⟨20, by omega⟩), (⟨0, by omega⟩, ⟨24, by omega⟩, ⟨27, by omega⟩), (⟨1, by omega⟩, ⟨7, by omega⟩, ⟨16, by omega⟩), (⟨2, by omega⟩, ⟨4, by omega⟩, ⟨16, by omega⟩), (⟨2, by omega⟩, ⟨21, by omega⟩, ⟨26, by omega⟩), (⟨3, by omega⟩, ⟨15, by omega⟩, ⟨17, by omega⟩), (⟨3, by omega⟩, ⟨18, by omega⟩, ⟨28, by omega⟩), (⟨4, by omega⟩, ⟨13, by omega⟩, ⟨29, by omega⟩), (⟨5, by omega⟩, ⟨6, by omega⟩, ⟨16, by omega⟩), (⟨8, by omega⟩, ⟨17, by omega⟩, ⟨19, by omega⟩), (⟨10, by omega⟩, ⟨15, by omega⟩, ⟨21, by omega⟩), (⟨11, by omega⟩, ⟨14, by omega⟩, ⟨20, by omega⟩), (⟨11, by omega⟩, ⟨17, by omega⟩, ⟨23, by omega⟩), (⟨12, by omega⟩, ⟨19, by omega⟩, ⟨22, by omega⟩), (⟨13, by omega⟩, ⟨15, by omega⟩, ⟨25, by omega⟩)]

def IsKSColoring (f : Fin 31 → Bool) : Prop :=
  (∀ i j : Fin 31, dot3 (ckAt i) (ckAt j) = 0 → ¬(f i = true ∧ f j = true)) ∧
  (∀ i j k : Fin 31,
    dot3 (ckAt i) (ckAt j) = 0 →
    dot3 (ckAt i) (ckAt k) = 0 →
    dot3 (ckAt j) (ckAt k) = 0 →
    f i = true ∨ f j = true ∨ f k = true)

private def checkDistinctNonzero : Bool :=
  (List.finRange 31).all fun i =>
    ckAt i != ⟨0, 0, 0⟩ &&
    (List.finRange 31).all fun j =>
      if i.val < j.val then cross3 (ckAt i) (ckAt j) != ⟨0, 0, 0⟩ else true

private def checkTriadsOrtho : Bool :=
  ckTriads.all fun (i, j, k) =>
    dot3 (ckAt i) (ckAt j) == 0 &&
    dot3 (ckAt i) (ckAt k) == 0 &&
    dot3 (ckAt j) (ckAt k) == 0

private theorem checkDistinctNonzero_ok : checkDistinctNonzero = true := by decide
private theorem checkTriadsOrtho_ok : checkTriadsOrtho = true := by decide

theorem ck31_ray_count : ckRays.length = 31 := rfl

theorem ck31_triad_count : ckTriads.length = 17 := rfl

theorem ck31_rays_nonzero_and_distinct :
    ∀ i j : Fin 31, ckAt i ≠ ⟨0, 0, 0⟩ ∧ (i.val < j.val → cross3 (ckAt i) (ckAt j) ≠ ⟨0, 0, 0⟩) := by
  intro i j
  have h1 := List.all_eq_true.mp checkDistinctNonzero_ok i (List.mem_finRange i)
  simp only [Bool.and_eq_true, bne_iff_ne, ne_eq] at h1
  refine ⟨h1.1, fun hij => ?_⟩
  have h2 := List.all_eq_true.mp h1.2 j (List.mem_finRange j)
  simp only [hij, ↓reduceIte, bne_iff_ne, ne_eq] at h2
  exact h2

theorem ck31_local_triad_sections_exist :
    ∀ t ∈ ckTriads,
      dot3 (ckAt t.1) (ckAt t.2.1) = 0 ∧
      dot3 (ckAt t.1) (ckAt t.2.2) = 0 ∧
      dot3 (ckAt t.2.1) (ckAt t.2.2) = 0 ∧
      (∃ a b c : Bool, (a = true ∨ b = true ∨ c = true) ∧ ¬(a = true ∧ b = true) ∧ ¬(a = true ∧ c = true) ∧ ¬(b = true ∧ c = true)) := by
  intro t ht
  have h := List.all_eq_true.mp checkTriadsOrtho_ok t ht
  simp only [Bool.and_eq_true, beq_iff_eq] at h
  exact ⟨h.1.1, h.1.2, h.2, true, false, false, Or.inl rfl, by decide, by decide, by decide⟩

theorem ck31_no_global_ks_coloring (f : Fin 31 → Bool) : ¬ IsKSColoring f := by
  rintro ⟨hE, hT⟩
  cases h_0 : f ⟨0, by omega⟩
  ·
    cases h_16 : f ⟨16, by omega⟩
    ·
      have h_3 : f ⟨3, by omega⟩ = true := by
        rcases hT ⟨0, by omega⟩ ⟨3, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · rw [h_0] at ht; cases ht
        · exact ht
        · rw [h_16] at ht; cases ht
      have h_15 : f ⟨15, by omega⟩ = false := by
        cases hv : f ⟨15, by omega⟩
        · rfl
        · exact False.elim (hE ⟨3, by omega⟩ ⟨15, by omega⟩ (by decide) ⟨h_3, hv⟩)
      have h_17 : f ⟨17, by omega⟩ = false := by
        cases hv : f ⟨17, by omega⟩
        · rfl
        · exact False.elim (hE ⟨3, by omega⟩ ⟨17, by omega⟩ (by decide) ⟨h_3, hv⟩)
      have h_18 : f ⟨18, by omega⟩ = false := by
        cases hv : f ⟨18, by omega⟩
        · rfl
        · exact False.elim (hE ⟨3, by omega⟩ ⟨18, by omega⟩ (by decide) ⟨h_3, hv⟩)
      have h_28 : f ⟨28, by omega⟩ = false := by
        cases hv : f ⟨28, by omega⟩
        · rfl
        · exact False.elim (hE ⟨3, by omega⟩ ⟨28, by omega⟩ (by decide) ⟨h_3, hv⟩)
      cases h_2 : f ⟨2, by omega⟩
      ·
        have h_4 : f ⟨4, by omega⟩ = true := by
          rcases hT ⟨2, by omega⟩ ⟨4, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_2] at ht; cases ht
          · exact ht
          · rw [h_16] at ht; cases ht
        have h_13 : f ⟨13, by omega⟩ = false := by
          cases hv : f ⟨13, by omega⟩
          · rfl
          · exact False.elim (hE ⟨4, by omega⟩ ⟨13, by omega⟩ (by decide) ⟨h_4, hv⟩)
        have h_25 : f ⟨25, by omega⟩ = true := by
          rcases hT ⟨13, by omega⟩ ⟨15, by omega⟩ ⟨25, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_13] at ht; cases ht
          · rw [h_15] at ht; cases ht
          · exact ht
        have h_1 : f ⟨1, by omega⟩ = false := by
          cases hv : f ⟨1, by omega⟩
          · rfl
          · exact False.elim (hE ⟨25, by omega⟩ ⟨1, by omega⟩ (by decide) ⟨h_25, hv⟩)
        have h_7 : f ⟨7, by omega⟩ = true := by
          rcases hT ⟨1, by omega⟩ ⟨7, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_1] at ht; cases ht
          · exact ht
          · rw [h_16] at ht; cases ht
        have h_19 : f ⟨19, by omega⟩ = false := by
          cases hv : f ⟨19, by omega⟩
          · rfl
          · exact False.elim (hE ⟨4, by omega⟩ ⟨19, by omega⟩ (by decide) ⟨h_4, hv⟩)
        have h_8 : f ⟨8, by omega⟩ = true := by
          rcases hT ⟨8, by omega⟩ ⟨17, by omega⟩ ⟨19, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_17] at ht; cases ht
          · rw [h_19] at ht; cases ht
        have h_29 : f ⟨29, by omega⟩ = false := by
          cases hv : f ⟨29, by omega⟩
          · rfl
          · exact False.elim (hE ⟨4, by omega⟩ ⟨29, by omega⟩ (by decide) ⟨h_4, hv⟩)
        have h_14 : f ⟨14, by omega⟩ = false := by
          cases hv : f ⟨14, by omega⟩
          · rfl
          · exact False.elim (hE ⟨7, by omega⟩ ⟨14, by omega⟩ (by decide) ⟨h_7, hv⟩)
        have h_30 : f ⟨30, by omega⟩ = false := by
          cases hv : f ⟨30, by omega⟩
          · rfl
          · exact False.elim (hE ⟨8, by omega⟩ ⟨30, by omega⟩ (by decide) ⟨h_8, hv⟩)
        have h_9 : f ⟨9, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨9, by omega⟩ ⟨30, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · exact ht
          · rw [h_30] at ht; cases ht
        have h_27 : f ⟨27, by omega⟩ = false := by
          cases hv : f ⟨27, by omega⟩
          · rfl
          · exact False.elim (hE ⟨25, by omega⟩ ⟨27, by omega⟩ (by decide) ⟨h_25, hv⟩)
        have h_24 : f ⟨24, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨24, by omega⟩ ⟨27, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · exact ht
          · rw [h_27] at ht; cases ht
        have h_26 : f ⟨26, by omega⟩ = false := by
          cases hv : f ⟨26, by omega⟩
          · rfl
          · exact False.elim (hE ⟨24, by omega⟩ ⟨26, by omega⟩ (by decide) ⟨h_24, hv⟩)
        have h_21 : f ⟨21, by omega⟩ = true := by
          rcases hT ⟨2, by omega⟩ ⟨21, by omega⟩ ⟨26, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_2] at ht; cases ht
          · exact ht
          · rw [h_26] at ht; cases ht
        have h_10 : f ⟨10, by omega⟩ = false := by
          cases hv : f ⟨10, by omega⟩
          · rfl
          · exact False.elim (hE ⟨21, by omega⟩ ⟨10, by omega⟩ (by decide) ⟨h_21, hv⟩)
        have h_12 : f ⟨12, by omega⟩ = false := by
          cases hv : f ⟨12, by omega⟩
          · rfl
          · exact False.elim (hE ⟨21, by omega⟩ ⟨12, by omega⟩ (by decide) ⟨h_21, hv⟩)
        have h_20 : f ⟨20, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨12, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · rw [h_12] at ht; cases ht
          · exact ht
        have h_22 : f ⟨22, by omega⟩ = true := by
          rcases hT ⟨12, by omega⟩ ⟨19, by omega⟩ ⟨22, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_12] at ht; cases ht
          · rw [h_19] at ht; cases ht
          · exact ht
        have h_6 : f ⟨6, by omega⟩ = false := by
          cases hv : f ⟨6, by omega⟩
          · rfl
          · exact False.elim (hE ⟨22, by omega⟩ ⟨6, by omega⟩ (by decide) ⟨h_22, hv⟩)
        have h_5 : f ⟨5, by omega⟩ = true := by
          rcases hT ⟨5, by omega⟩ ⟨6, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_6] at ht; cases ht
          · rw [h_16] at ht; cases ht
        have h_23 : f ⟨23, by omega⟩ = false := by
          cases hv : f ⟨23, by omega⟩
          · rfl
          · exact False.elim (hE ⟨5, by omega⟩ ⟨23, by omega⟩ (by decide) ⟨h_5, hv⟩)
        have h_11 : f ⟨11, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨17, by omega⟩ ⟨23, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_17] at ht; cases ht
          · rw [h_23] at ht; cases ht
        exact absurd ⟨h_11, h_20⟩ (hE ⟨11, by omega⟩ ⟨20, by omega⟩ (by decide))
      ·
        have h_4 : f ⟨4, by omega⟩ = false := by
          cases hv : f ⟨4, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨4, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_11 : f ⟨11, by omega⟩ = false := by
          cases hv : f ⟨11, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨11, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_23 : f ⟨23, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨17, by omega⟩ ⟨23, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_11] at ht; cases ht
          · rw [h_17] at ht; cases ht
          · exact ht
        have h_21 : f ⟨21, by omega⟩ = false := by
          cases hv : f ⟨21, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨21, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_10 : f ⟨10, by omega⟩ = true := by
          rcases hT ⟨10, by omega⟩ ⟨15, by omega⟩ ⟨21, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_15] at ht; cases ht
          · rw [h_21] at ht; cases ht
        have h_26 : f ⟨26, by omega⟩ = false := by
          cases hv : f ⟨26, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨26, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_5 : f ⟨5, by omega⟩ = false := by
          cases hv : f ⟨5, by omega⟩
          · rfl
          · exact False.elim (hE ⟨10, by omega⟩ ⟨5, by omega⟩ (by decide) ⟨h_10, hv⟩)
        have h_6 : f ⟨6, by omega⟩ = true := by
          rcases hT ⟨5, by omega⟩ ⟨6, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_5] at ht; cases ht
          · exact ht
          · rw [h_16] at ht; cases ht
        have h_22 : f ⟨22, by omega⟩ = false := by
          cases hv : f ⟨22, by omega⟩
          · rfl
          · exact False.elim (hE ⟨6, by omega⟩ ⟨22, by omega⟩ (by decide) ⟨h_6, hv⟩)
        have h_30 : f ⟨30, by omega⟩ = false := by
          cases hv : f ⟨30, by omega⟩
          · rfl
          · exact False.elim (hE ⟨10, by omega⟩ ⟨30, by omega⟩ (by decide) ⟨h_10, hv⟩)
        have h_9 : f ⟨9, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨9, by omega⟩ ⟨30, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · exact ht
          · rw [h_30] at ht; cases ht
        have h_29 : f ⟨29, by omega⟩ = false := by
          cases hv : f ⟨29, by omega⟩
          · rfl
          · exact False.elim (hE ⟨9, by omega⟩ ⟨29, by omega⟩ (by decide) ⟨h_9, hv⟩)
        have h_13 : f ⟨13, by omega⟩ = true := by
          rcases hT ⟨4, by omega⟩ ⟨13, by omega⟩ ⟨29, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_4] at ht; cases ht
          · exact ht
          · rw [h_29] at ht; cases ht
        have h_20 : f ⟨20, by omega⟩ = false := by
          cases hv : f ⟨20, by omega⟩
          · rfl
          · exact False.elim (hE ⟨13, by omega⟩ ⟨20, by omega⟩ (by decide) ⟨h_13, hv⟩)
        have h_12 : f ⟨12, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨12, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · exact ht
          · rw [h_20] at ht; cases ht
        have h_14 : f ⟨14, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨14, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_11] at ht; cases ht
          · exact ht
          · rw [h_20] at ht; cases ht
        have h_7 : f ⟨7, by omega⟩ = false := by
          cases hv : f ⟨7, by omega⟩
          · rfl
          · exact False.elim (hE ⟨14, by omega⟩ ⟨7, by omega⟩ (by decide) ⟨h_14, hv⟩)
        have h_1 : f ⟨1, by omega⟩ = true := by
          rcases hT ⟨1, by omega⟩ ⟨7, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_7] at ht; cases ht
          · rw [h_16] at ht; cases ht
        have h_8 : f ⟨8, by omega⟩ = false := by
          cases hv : f ⟨8, by omega⟩
          · rfl
          · exact False.elim (hE ⟨1, by omega⟩ ⟨8, by omega⟩ (by decide) ⟨h_1, hv⟩)
        have h_19 : f ⟨19, by omega⟩ = true := by
          rcases hT ⟨8, by omega⟩ ⟨17, by omega⟩ ⟨19, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_8] at ht; cases ht
          · rw [h_17] at ht; cases ht
          · exact ht
        exact absurd ⟨h_12, h_19⟩ (hE ⟨12, by omega⟩ ⟨19, by omega⟩ (by decide))
    ·
      have h_1 : f ⟨1, by omega⟩ = false := by
        cases hv : f ⟨1, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨1, by omega⟩ (by decide) ⟨h_16, hv⟩)
      have h_2 : f ⟨2, by omega⟩ = false := by
        cases hv : f ⟨2, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨2, by omega⟩ (by decide) ⟨h_16, hv⟩)
      have h_3 : f ⟨3, by omega⟩ = false := by
        cases hv : f ⟨3, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨3, by omega⟩ (by decide) ⟨h_16, hv⟩)
      have h_4 : f ⟨4, by omega⟩ = false := by
        cases hv : f ⟨4, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨4, by omega⟩ (by decide) ⟨h_16, hv⟩)
      have h_5 : f ⟨5, by omega⟩ = false := by
        cases hv : f ⟨5, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨5, by omega⟩ (by decide) ⟨h_16, hv⟩)
      have h_6 : f ⟨6, by omega⟩ = false := by
        cases hv : f ⟨6, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨6, by omega⟩ (by decide) ⟨h_16, hv⟩)
      have h_7 : f ⟨7, by omega⟩ = false := by
        cases hv : f ⟨7, by omega⟩
        · rfl
        · exact False.elim (hE ⟨16, by omega⟩ ⟨7, by omega⟩ (by decide) ⟨h_16, hv⟩)
      cases h_15 : f ⟨15, by omega⟩
      ·
        have h_17 : f ⟨17, by omega⟩ = true := by
          rcases hT ⟨3, by omega⟩ ⟨15, by omega⟩ ⟨17, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_3] at ht; cases ht
          · rw [h_15] at ht; cases ht
          · exact ht
        have h_8 : f ⟨8, by omega⟩ = false := by
          cases hv : f ⟨8, by omega⟩
          · rfl
          · exact False.elim (hE ⟨17, by omega⟩ ⟨8, by omega⟩ (by decide) ⟨h_17, hv⟩)
        have h_11 : f ⟨11, by omega⟩ = false := by
          cases hv : f ⟨11, by omega⟩
          · rfl
          · exact False.elim (hE ⟨17, by omega⟩ ⟨11, by omega⟩ (by decide) ⟨h_17, hv⟩)
        have h_19 : f ⟨19, by omega⟩ = false := by
          cases hv : f ⟨19, by omega⟩
          · rfl
          · exact False.elim (hE ⟨17, by omega⟩ ⟨19, by omega⟩ (by decide) ⟨h_17, hv⟩)
        have h_23 : f ⟨23, by omega⟩ = false := by
          cases hv : f ⟨23, by omega⟩
          · rfl
          · exact False.elim (hE ⟨17, by omega⟩ ⟨23, by omega⟩ (by decide) ⟨h_17, hv⟩)
        cases h_12 : f ⟨12, by omega⟩
        ·
          have h_20 : f ⟨20, by omega⟩ = true := by
            rcases hT ⟨0, by omega⟩ ⟨12, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_0] at ht; cases ht
            · rw [h_12] at ht; cases ht
            · exact ht
          have h_22 : f ⟨22, by omega⟩ = true := by
            rcases hT ⟨12, by omega⟩ ⟨19, by omega⟩ ⟨22, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_12] at ht; cases ht
            · rw [h_19] at ht; cases ht
            · exact ht
          have h_13 : f ⟨13, by omega⟩ = false := by
            cases hv : f ⟨13, by omega⟩
            · rfl
            · exact False.elim (hE ⟨20, by omega⟩ ⟨13, by omega⟩ (by decide) ⟨h_20, hv⟩)
          have h_29 : f ⟨29, by omega⟩ = true := by
            rcases hT ⟨4, by omega⟩ ⟨13, by omega⟩ ⟨29, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_4] at ht; cases ht
            · rw [h_13] at ht; cases ht
            · exact ht
          have h_25 : f ⟨25, by omega⟩ = true := by
            rcases hT ⟨13, by omega⟩ ⟨15, by omega⟩ ⟨25, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_13] at ht; cases ht
            · rw [h_15] at ht; cases ht
            · exact ht
          have h_9 : f ⟨9, by omega⟩ = false := by
            cases hv : f ⟨9, by omega⟩
            · rfl
            · exact False.elim (hE ⟨29, by omega⟩ ⟨9, by omega⟩ (by decide) ⟨h_29, hv⟩)
          have h_30 : f ⟨30, by omega⟩ = true := by
            rcases hT ⟨0, by omega⟩ ⟨9, by omega⟩ ⟨30, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_0] at ht; cases ht
            · rw [h_9] at ht; cases ht
            · exact ht
          have h_10 : f ⟨10, by omega⟩ = false := by
            cases hv : f ⟨10, by omega⟩
            · rfl
            · exact False.elim (hE ⟨30, by omega⟩ ⟨10, by omega⟩ (by decide) ⟨h_30, hv⟩)
          have h_21 : f ⟨21, by omega⟩ = true := by
            rcases hT ⟨10, by omega⟩ ⟨15, by omega⟩ ⟨21, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_10] at ht; cases ht
            · rw [h_15] at ht; cases ht
            · exact ht
          have h_14 : f ⟨14, by omega⟩ = false := by
            cases hv : f ⟨14, by omega⟩
            · rfl
            · exact False.elim (hE ⟨20, by omega⟩ ⟨14, by omega⟩ (by decide) ⟨h_20, hv⟩)
          have h_18 : f ⟨18, by omega⟩ = false := by
            cases hv : f ⟨18, by omega⟩
            · rfl
            · exact False.elim (hE ⟨29, by omega⟩ ⟨18, by omega⟩ (by decide) ⟨h_29, hv⟩)
          have h_28 : f ⟨28, by omega⟩ = true := by
            rcases hT ⟨3, by omega⟩ ⟨18, by omega⟩ ⟨28, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_3] at ht; cases ht
            · rw [h_18] at ht; cases ht
            · exact ht
          exact absurd ⟨h_22, h_28⟩ (hE ⟨22, by omega⟩ ⟨28, by omega⟩ (by decide))
        ·
          have h_20 : f ⟨20, by omega⟩ = false := by
            cases hv : f ⟨20, by omega⟩
            · rfl
            · exact False.elim (hE ⟨12, by omega⟩ ⟨20, by omega⟩ (by decide) ⟨h_12, hv⟩)
          have h_14 : f ⟨14, by omega⟩ = true := by
            rcases hT ⟨11, by omega⟩ ⟨14, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_11] at ht; cases ht
            · exact ht
            · rw [h_20] at ht; cases ht
          have h_21 : f ⟨21, by omega⟩ = false := by
            cases hv : f ⟨21, by omega⟩
            · rfl
            · exact False.elim (hE ⟨12, by omega⟩ ⟨21, by omega⟩ (by decide) ⟨h_12, hv⟩)
          have h_26 : f ⟨26, by omega⟩ = true := by
            rcases hT ⟨2, by omega⟩ ⟨21, by omega⟩ ⟨26, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_2] at ht; cases ht
            · rw [h_21] at ht; cases ht
            · exact ht
          have h_10 : f ⟨10, by omega⟩ = true := by
            rcases hT ⟨10, by omega⟩ ⟨15, by omega⟩ ⟨21, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · exact ht
            · rw [h_15] at ht; cases ht
            · rw [h_21] at ht; cases ht
          have h_30 : f ⟨30, by omega⟩ = false := by
            cases hv : f ⟨30, by omega⟩
            · rfl
            · exact False.elim (hE ⟨10, by omega⟩ ⟨30, by omega⟩ (by decide) ⟨h_10, hv⟩)
          have h_9 : f ⟨9, by omega⟩ = true := by
            rcases hT ⟨0, by omega⟩ ⟨9, by omega⟩ ⟨30, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_0] at ht; cases ht
            · exact ht
            · rw [h_30] at ht; cases ht
          have h_29 : f ⟨29, by omega⟩ = false := by
            cases hv : f ⟨29, by omega⟩
            · rfl
            · exact False.elim (hE ⟨9, by omega⟩ ⟨29, by omega⟩ (by decide) ⟨h_9, hv⟩)
          have h_13 : f ⟨13, by omega⟩ = true := by
            rcases hT ⟨4, by omega⟩ ⟨13, by omega⟩ ⟨29, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_4] at ht; cases ht
            · exact ht
            · rw [h_29] at ht; cases ht
          have h_22 : f ⟨22, by omega⟩ = false := by
            cases hv : f ⟨22, by omega⟩
            · rfl
            · exact False.elim (hE ⟨12, by omega⟩ ⟨22, by omega⟩ (by decide) ⟨h_12, hv⟩)
          have h_25 : f ⟨25, by omega⟩ = false := by
            cases hv : f ⟨25, by omega⟩
            · rfl
            · exact False.elim (hE ⟨13, by omega⟩ ⟨25, by omega⟩ (by decide) ⟨h_13, hv⟩)
          have h_28 : f ⟨28, by omega⟩ = false := by
            cases hv : f ⟨28, by omega⟩
            · rfl
            · exact False.elim (hE ⟨14, by omega⟩ ⟨28, by omega⟩ (by decide) ⟨h_14, hv⟩)
          have h_18 : f ⟨18, by omega⟩ = true := by
            rcases hT ⟨3, by omega⟩ ⟨18, by omega⟩ ⟨28, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
            · rw [h_3] at ht; cases ht
            · exact ht
            · rw [h_28] at ht; cases ht
          exact absurd ⟨h_18, h_26⟩ (hE ⟨18, by omega⟩ ⟨26, by omega⟩ (by decide))
      ·
        have h_10 : f ⟨10, by omega⟩ = false := by
          cases hv : f ⟨10, by omega⟩
          · rfl
          · exact False.elim (hE ⟨15, by omega⟩ ⟨10, by omega⟩ (by decide) ⟨h_15, hv⟩)
        have h_13 : f ⟨13, by omega⟩ = false := by
          cases hv : f ⟨13, by omega⟩
          · rfl
          · exact False.elim (hE ⟨15, by omega⟩ ⟨13, by omega⟩ (by decide) ⟨h_15, hv⟩)
        have h_29 : f ⟨29, by omega⟩ = true := by
          rcases hT ⟨4, by omega⟩ ⟨13, by omega⟩ ⟨29, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_4] at ht; cases ht
          · rw [h_13] at ht; cases ht
          · exact ht
        have h_9 : f ⟨9, by omega⟩ = false := by
          cases hv : f ⟨9, by omega⟩
          · rfl
          · exact False.elim (hE ⟨29, by omega⟩ ⟨9, by omega⟩ (by decide) ⟨h_29, hv⟩)
        have h_30 : f ⟨30, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨9, by omega⟩ ⟨30, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · rw [h_9] at ht; cases ht
          · exact ht
        have h_8 : f ⟨8, by omega⟩ = false := by
          cases hv : f ⟨8, by omega⟩
          · rfl
          · exact False.elim (hE ⟨30, by omega⟩ ⟨8, by omega⟩ (by decide) ⟨h_30, hv⟩)
        have h_17 : f ⟨17, by omega⟩ = false := by
          cases hv : f ⟨17, by omega⟩
          · rfl
          · exact False.elim (hE ⟨15, by omega⟩ ⟨17, by omega⟩ (by decide) ⟨h_15, hv⟩)
        have h_19 : f ⟨19, by omega⟩ = true := by
          rcases hT ⟨8, by omega⟩ ⟨17, by omega⟩ ⟨19, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_8] at ht; cases ht
          · rw [h_17] at ht; cases ht
          · exact ht
        have h_12 : f ⟨12, by omega⟩ = false := by
          cases hv : f ⟨12, by omega⟩
          · rfl
          · exact False.elim (hE ⟨19, by omega⟩ ⟨12, by omega⟩ (by decide) ⟨h_19, hv⟩)
        have h_20 : f ⟨20, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨12, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · rw [h_12] at ht; cases ht
          · exact ht
        have h_11 : f ⟨11, by omega⟩ = false := by
          cases hv : f ⟨11, by omega⟩
          · rfl
          · exact False.elim (hE ⟨20, by omega⟩ ⟨11, by omega⟩ (by decide) ⟨h_20, hv⟩)
        have h_23 : f ⟨23, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨17, by omega⟩ ⟨23, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_11] at ht; cases ht
          · rw [h_17] at ht; cases ht
          · exact ht
        have h_14 : f ⟨14, by omega⟩ = false := by
          cases hv : f ⟨14, by omega⟩
          · rfl
          · exact False.elim (hE ⟨20, by omega⟩ ⟨14, by omega⟩ (by decide) ⟨h_20, hv⟩)
        have h_21 : f ⟨21, by omega⟩ = false := by
          cases hv : f ⟨21, by omega⟩
          · rfl
          · exact False.elim (hE ⟨15, by omega⟩ ⟨21, by omega⟩ (by decide) ⟨h_15, hv⟩)
        have h_26 : f ⟨26, by omega⟩ = true := by
          rcases hT ⟨2, by omega⟩ ⟨21, by omega⟩ ⟨26, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_2] at ht; cases ht
          · rw [h_21] at ht; cases ht
          · exact ht
        have h_25 : f ⟨25, by omega⟩ = false := by
          cases hv : f ⟨25, by omega⟩
          · rfl
          · exact False.elim (hE ⟨15, by omega⟩ ⟨25, by omega⟩ (by decide) ⟨h_15, hv⟩)
        have h_18 : f ⟨18, by omega⟩ = false := by
          cases hv : f ⟨18, by omega⟩
          · rfl
          · exact False.elim (hE ⟨26, by omega⟩ ⟨18, by omega⟩ (by decide) ⟨h_26, hv⟩)
        have h_28 : f ⟨28, by omega⟩ = true := by
          rcases hT ⟨3, by omega⟩ ⟨18, by omega⟩ ⟨28, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_3] at ht; cases ht
          · rw [h_18] at ht; cases ht
          · exact ht
        have h_22 : f ⟨22, by omega⟩ = false := by
          cases hv : f ⟨22, by omega⟩
          · rfl
          · exact False.elim (hE ⟨19, by omega⟩ ⟨22, by omega⟩ (by decide) ⟨h_19, hv⟩)
        have h_27 : f ⟨27, by omega⟩ = false := by
          cases hv : f ⟨27, by omega⟩
          · rfl
          · exact False.elim (hE ⟨23, by omega⟩ ⟨27, by omega⟩ (by decide) ⟨h_23, hv⟩)
        have h_24 : f ⟨24, by omega⟩ = true := by
          rcases hT ⟨0, by omega⟩ ⟨24, by omega⟩ ⟨27, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_0] at ht; cases ht
          · exact ht
          · rw [h_27] at ht; cases ht
        exact absurd ⟨h_24, h_26⟩ (hE ⟨24, by omega⟩ ⟨26, by omega⟩ (by decide))
  ·
    have h_3 : f ⟨3, by omega⟩ = false := by
      cases hv : f ⟨3, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨3, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_9 : f ⟨9, by omega⟩ = false := by
      cases hv : f ⟨9, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨9, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_12 : f ⟨12, by omega⟩ = false := by
      cases hv : f ⟨12, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨12, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_16 : f ⟨16, by omega⟩ = false := by
      cases hv : f ⟨16, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨16, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_20 : f ⟨20, by omega⟩ = false := by
      cases hv : f ⟨20, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨20, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_24 : f ⟨24, by omega⟩ = false := by
      cases hv : f ⟨24, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨24, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_27 : f ⟨27, by omega⟩ = false := by
      cases hv : f ⟨27, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨27, by omega⟩ (by decide) ⟨h_0, hv⟩)
    have h_30 : f ⟨30, by omega⟩ = false := by
      cases hv : f ⟨30, by omega⟩
      · rfl
      · exact False.elim (hE ⟨0, by omega⟩ ⟨30, by omega⟩ (by decide) ⟨h_0, hv⟩)
    cases h_15 : f ⟨15, by omega⟩
    ·
      have h_17 : f ⟨17, by omega⟩ = true := by
        rcases hT ⟨3, by omega⟩ ⟨15, by omega⟩ ⟨17, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · rw [h_3] at ht; cases ht
        · rw [h_15] at ht; cases ht
        · exact ht
      have h_8 : f ⟨8, by omega⟩ = false := by
        cases hv : f ⟨8, by omega⟩
        · rfl
        · exact False.elim (hE ⟨17, by omega⟩ ⟨8, by omega⟩ (by decide) ⟨h_17, hv⟩)
      have h_11 : f ⟨11, by omega⟩ = false := by
        cases hv : f ⟨11, by omega⟩
        · rfl
        · exact False.elim (hE ⟨17, by omega⟩ ⟨11, by omega⟩ (by decide) ⟨h_17, hv⟩)
      have h_14 : f ⟨14, by omega⟩ = true := by
        rcases hT ⟨11, by omega⟩ ⟨14, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · rw [h_11] at ht; cases ht
        · exact ht
        · rw [h_20] at ht; cases ht
      have h_7 : f ⟨7, by omega⟩ = false := by
        cases hv : f ⟨7, by omega⟩
        · rfl
        · exact False.elim (hE ⟨14, by omega⟩ ⟨7, by omega⟩ (by decide) ⟨h_14, hv⟩)
      have h_1 : f ⟨1, by omega⟩ = true := by
        rcases hT ⟨1, by omega⟩ ⟨7, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · exact ht
        · rw [h_7] at ht; cases ht
        · rw [h_16] at ht; cases ht
      have h_25 : f ⟨25, by omega⟩ = false := by
        cases hv : f ⟨25, by omega⟩
        · rfl
        · exact False.elim (hE ⟨1, by omega⟩ ⟨25, by omega⟩ (by decide) ⟨h_1, hv⟩)
      have h_13 : f ⟨13, by omega⟩ = true := by
        rcases hT ⟨13, by omega⟩ ⟨15, by omega⟩ ⟨25, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · exact ht
        · rw [h_15] at ht; cases ht
        · rw [h_25] at ht; cases ht
      have h_4 : f ⟨4, by omega⟩ = false := by
        cases hv : f ⟨4, by omega⟩
        · rfl
        · exact False.elim (hE ⟨13, by omega⟩ ⟨4, by omega⟩ (by decide) ⟨h_13, hv⟩)
      have h_2 : f ⟨2, by omega⟩ = true := by
        rcases hT ⟨2, by omega⟩ ⟨4, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · exact ht
        · rw [h_4] at ht; cases ht
        · rw [h_16] at ht; cases ht
      have h_21 : f ⟨21, by omega⟩ = false := by
        cases hv : f ⟨21, by omega⟩
        · rfl
        · exact False.elim (hE ⟨2, by omega⟩ ⟨21, by omega⟩ (by decide) ⟨h_2, hv⟩)
      have h_10 : f ⟨10, by omega⟩ = true := by
        rcases hT ⟨10, by omega⟩ ⟨15, by omega⟩ ⟨21, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · exact ht
        · rw [h_15] at ht; cases ht
        · rw [h_21] at ht; cases ht
      have h_26 : f ⟨26, by omega⟩ = false := by
        cases hv : f ⟨26, by omega⟩
        · rfl
        · exact False.elim (hE ⟨2, by omega⟩ ⟨26, by omega⟩ (by decide) ⟨h_2, hv⟩)
      have h_5 : f ⟨5, by omega⟩ = false := by
        cases hv : f ⟨5, by omega⟩
        · rfl
        · exact False.elim (hE ⟨10, by omega⟩ ⟨5, by omega⟩ (by decide) ⟨h_10, hv⟩)
      have h_6 : f ⟨6, by omega⟩ = true := by
        rcases hT ⟨5, by omega⟩ ⟨6, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · rw [h_5] at ht; cases ht
        · exact ht
        · rw [h_16] at ht; cases ht
      have h_22 : f ⟨22, by omega⟩ = false := by
        cases hv : f ⟨22, by omega⟩
        · rfl
        · exact False.elim (hE ⟨6, by omega⟩ ⟨22, by omega⟩ (by decide) ⟨h_6, hv⟩)
      have h_19 : f ⟨19, by omega⟩ = true := by
        rcases hT ⟨12, by omega⟩ ⟨19, by omega⟩ ⟨22, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
        · rw [h_12] at ht; cases ht
        · exact ht
        · rw [h_22] at ht; cases ht
      exact absurd ⟨h_17, h_19⟩ (hE ⟨17, by omega⟩ ⟨19, by omega⟩ (by decide))
    ·
      have h_10 : f ⟨10, by omega⟩ = false := by
        cases hv : f ⟨10, by omega⟩
        · rfl
        · exact False.elim (hE ⟨15, by omega⟩ ⟨10, by omega⟩ (by decide) ⟨h_15, hv⟩)
      have h_13 : f ⟨13, by omega⟩ = false := by
        cases hv : f ⟨13, by omega⟩
        · rfl
        · exact False.elim (hE ⟨15, by omega⟩ ⟨13, by omega⟩ (by decide) ⟨h_15, hv⟩)
      have h_17 : f ⟨17, by omega⟩ = false := by
        cases hv : f ⟨17, by omega⟩
        · rfl
        · exact False.elim (hE ⟨15, by omega⟩ ⟨17, by omega⟩ (by decide) ⟨h_15, hv⟩)
      have h_21 : f ⟨21, by omega⟩ = false := by
        cases hv : f ⟨21, by omega⟩
        · rfl
        · exact False.elim (hE ⟨15, by omega⟩ ⟨21, by omega⟩ (by decide) ⟨h_15, hv⟩)
      have h_25 : f ⟨25, by omega⟩ = false := by
        cases hv : f ⟨25, by omega⟩
        · rfl
        · exact False.elim (hE ⟨15, by omega⟩ ⟨25, by omega⟩ (by decide) ⟨h_15, hv⟩)
      cases h_2 : f ⟨2, by omega⟩
      ·
        have h_4 : f ⟨4, by omega⟩ = true := by
          rcases hT ⟨2, by omega⟩ ⟨4, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_2] at ht; cases ht
          · exact ht
          · rw [h_16] at ht; cases ht
        have h_26 : f ⟨26, by omega⟩ = true := by
          rcases hT ⟨2, by omega⟩ ⟨21, by omega⟩ ⟨26, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_2] at ht; cases ht
          · rw [h_21] at ht; cases ht
          · exact ht
        have h_19 : f ⟨19, by omega⟩ = false := by
          cases hv : f ⟨19, by omega⟩
          · rfl
          · exact False.elim (hE ⟨4, by omega⟩ ⟨19, by omega⟩ (by decide) ⟨h_4, hv⟩)
        have h_8 : f ⟨8, by omega⟩ = true := by
          rcases hT ⟨8, by omega⟩ ⟨17, by omega⟩ ⟨19, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_17] at ht; cases ht
          · rw [h_19] at ht; cases ht
        have h_22 : f ⟨22, by omega⟩ = true := by
          rcases hT ⟨12, by omega⟩ ⟨19, by omega⟩ ⟨22, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_12] at ht; cases ht
          · rw [h_19] at ht; cases ht
          · exact ht
        have h_1 : f ⟨1, by omega⟩ = false := by
          cases hv : f ⟨1, by omega⟩
          · rfl
          · exact False.elim (hE ⟨8, by omega⟩ ⟨1, by omega⟩ (by decide) ⟨h_8, hv⟩)
        have h_7 : f ⟨7, by omega⟩ = true := by
          rcases hT ⟨1, by omega⟩ ⟨7, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_1] at ht; cases ht
          · exact ht
          · rw [h_16] at ht; cases ht
        have h_29 : f ⟨29, by omega⟩ = false := by
          cases hv : f ⟨29, by omega⟩
          · rfl
          · exact False.elim (hE ⟨4, by omega⟩ ⟨29, by omega⟩ (by decide) ⟨h_4, hv⟩)
        have h_6 : f ⟨6, by omega⟩ = false := by
          cases hv : f ⟨6, by omega⟩
          · rfl
          · exact False.elim (hE ⟨22, by omega⟩ ⟨6, by omega⟩ (by decide) ⟨h_22, hv⟩)
        have h_5 : f ⟨5, by omega⟩ = true := by
          rcases hT ⟨5, by omega⟩ ⟨6, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_6] at ht; cases ht
          · rw [h_16] at ht; cases ht
        have h_23 : f ⟨23, by omega⟩ = false := by
          cases hv : f ⟨23, by omega⟩
          · rfl
          · exact False.elim (hE ⟨5, by omega⟩ ⟨23, by omega⟩ (by decide) ⟨h_5, hv⟩)
        have h_11 : f ⟨11, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨17, by omega⟩ ⟨23, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_17] at ht; cases ht
          · rw [h_23] at ht; cases ht
        have h_14 : f ⟨14, by omega⟩ = false := by
          cases hv : f ⟨14, by omega⟩
          · rfl
          · exact False.elim (hE ⟨7, by omega⟩ ⟨14, by omega⟩ (by decide) ⟨h_7, hv⟩)
        have h_18 : f ⟨18, by omega⟩ = false := by
          cases hv : f ⟨18, by omega⟩
          · rfl
          · exact False.elim (hE ⟨26, by omega⟩ ⟨18, by omega⟩ (by decide) ⟨h_26, hv⟩)
        have h_28 : f ⟨28, by omega⟩ = true := by
          rcases hT ⟨3, by omega⟩ ⟨18, by omega⟩ ⟨28, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_3] at ht; cases ht
          · rw [h_18] at ht; cases ht
          · exact ht
        exact absurd ⟨h_22, h_28⟩ (hE ⟨22, by omega⟩ ⟨28, by omega⟩ (by decide))
      ·
        have h_4 : f ⟨4, by omega⟩ = false := by
          cases hv : f ⟨4, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨4, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_29 : f ⟨29, by omega⟩ = true := by
          rcases hT ⟨4, by omega⟩ ⟨13, by omega⟩ ⟨29, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_4] at ht; cases ht
          · rw [h_13] at ht; cases ht
          · exact ht
        have h_11 : f ⟨11, by omega⟩ = false := by
          cases hv : f ⟨11, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨11, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_14 : f ⟨14, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨14, by omega⟩ ⟨20, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_11] at ht; cases ht
          · exact ht
          · rw [h_20] at ht; cases ht
        have h_23 : f ⟨23, by omega⟩ = true := by
          rcases hT ⟨11, by omega⟩ ⟨17, by omega⟩ ⟨23, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_11] at ht; cases ht
          · rw [h_17] at ht; cases ht
          · exact ht
        have h_26 : f ⟨26, by omega⟩ = false := by
          cases hv : f ⟨26, by omega⟩
          · rfl
          · exact False.elim (hE ⟨2, by omega⟩ ⟨26, by omega⟩ (by decide) ⟨h_2, hv⟩)
        have h_5 : f ⟨5, by omega⟩ = false := by
          cases hv : f ⟨5, by omega⟩
          · rfl
          · exact False.elim (hE ⟨23, by omega⟩ ⟨5, by omega⟩ (by decide) ⟨h_23, hv⟩)
        have h_6 : f ⟨6, by omega⟩ = true := by
          rcases hT ⟨5, by omega⟩ ⟨6, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_5] at ht; cases ht
          · exact ht
          · rw [h_16] at ht; cases ht
        have h_22 : f ⟨22, by omega⟩ = false := by
          cases hv : f ⟨22, by omega⟩
          · rfl
          · exact False.elim (hE ⟨6, by omega⟩ ⟨22, by omega⟩ (by decide) ⟨h_6, hv⟩)
        have h_19 : f ⟨19, by omega⟩ = true := by
          rcases hT ⟨12, by omega⟩ ⟨19, by omega⟩ ⟨22, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_12] at ht; cases ht
          · exact ht
          · rw [h_22] at ht; cases ht
        have h_7 : f ⟨7, by omega⟩ = false := by
          cases hv : f ⟨7, by omega⟩
          · rfl
          · exact False.elim (hE ⟨14, by omega⟩ ⟨7, by omega⟩ (by decide) ⟨h_14, hv⟩)
        have h_1 : f ⟨1, by omega⟩ = true := by
          rcases hT ⟨1, by omega⟩ ⟨7, by omega⟩ ⟨16, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · exact ht
          · rw [h_7] at ht; cases ht
          · rw [h_16] at ht; cases ht
        have h_8 : f ⟨8, by omega⟩ = false := by
          cases hv : f ⟨8, by omega⟩
          · rfl
          · exact False.elim (hE ⟨1, by omega⟩ ⟨8, by omega⟩ (by decide) ⟨h_1, hv⟩)
        have h_28 : f ⟨28, by omega⟩ = false := by
          cases hv : f ⟨28, by omega⟩
          · rfl
          · exact False.elim (hE ⟨14, by omega⟩ ⟨28, by omega⟩ (by decide) ⟨h_14, hv⟩)
        have h_18 : f ⟨18, by omega⟩ = true := by
          rcases hT ⟨3, by omega⟩ ⟨18, by omega⟩ ⟨28, by omega⟩ (by decide) (by decide) (by decide) with ht | ht | ht
          · rw [h_3] at ht; cases ht
          · exact ht
          · rw [h_28] at ht; cases ht
        exact absurd ⟨h_18, h_29⟩ (hE ⟨18, by omega⟩ ⟨29, by omega⟩ (by decide))

end Sound.KochenSpeckerCert
