/-
  Sound.SpecFidelity — Universal AI Specification Fidelity Verification (Pillar 6)
  ================================================================================
  Formalizes fail-closed specification fidelity verification across 5 orthogonal
  attack vectors:
  - V1 Quantifier & Domain Drift: quantifier lattice (`ground < existsQ < forallBounded < forallGlobal`),
    64-bit domain mask subsumption (`(formalDomainMask &&& reqDomainMask) == reqDomainMask`),
    and polarity preservation (`polarityFlipped = false`).
  - V2 Uninhabited Hypotheses & Presupposition Gaps: explicit witness inhabitance
    (`inhabited = true`, `0 < witnessCount`) plus Pillar 4 `evalPresup ⟨assertVal, presupVal⟩ == 2#2`,
    blocking Strawson truth gaps (`0#2`) and conflicts (`3#2`).
  - V3 Cross-Lemma Sheaf Cohomology Obstruction (`H¹ ≠ 0`): `ℤ₄` 1-cochain semantic shift
    edges (`0#2` equiv, `1#2` relax, `2#2` polarity flip, `3#2` tighten) reusing
    `Sound.Sheaf.IsCoboundaryZ4`, `walkHolonomyZ4`, and `nonzero_holonomy_no_global_section_z4_nogo`.
  - V4 Trivial Definition Shadowing, Escape Hatches & Spec Gaming: rejects constant/trivial
    definitions (`trivialDef = false`), unsound escape hatches (`escapeHatch = false`),
    and unrejected adversarial mutants (`mutantRequired → mutantRejected`).
  - V5 Fail-Closed NL Span Coverage Gate: any `0 < coverageGaps` forces `.vetoed`.

  Zero external imports beyond `Sound.Bilattice`, `Sound.Sheaf`, `Sound.Linguistics`. Zero `sorryAx`.
-/
import Sound.Bilattice
import Sound.Sheaf
import Sound.Linguistics

namespace Sound.SpecFidelity

open Sound.Bilattice
open Sound.Sheaf
open Sound.Linguistics

/-! ## Section 1: V1 Quantifier Lattice & V3 Semantic Shift Algebra -/

inductive QuantifierKind where
  | ground
  | existsQ
  | forallBounded
  | forallGlobal
  deriving Repr, DecidableEq, Inhabited

def QuantifierKind.rank : QuantifierKind → Nat
  | .ground        => 0
  | .existsQ       => 1
  | .forallBounded => 2
  | .forallGlobal  => 3

def QuantifierKind.subsumes (formal req : QuantifierKind) : Bool :=
  decide (req.rank ≤ formal.rank)

inductive SemanticShift where
  | exactEquiv
  | relax
  | polarityFlip
  | tighten
  deriving Repr, DecidableEq, Inhabited

def SemanticShift.toZ4 : SemanticShift → BitVec 2
  | .exactEquiv   => 0#2
  | .relax        => 1#2
  | .polarityFlip => 2#2
  | .tighten      => 3#2

/-! ## Section 2: Specification Claims, Sheaf Edges, Bundles & Adversarial Drift -/

structure SpecClaim where
  claimId          : Nat
  reqQuant         : QuantifierKind
  formalQuant      : QuantifierKind
  reqDomainMask    : BitVec 64
  formalDomainMask : BitVec 64
  polarityFlipped  : Bool := false
  inhabited        : Bool := true
  witnessCount     : Nat := 1
  assertVal        : B4 := 2#2
  presupVal        : B4 := 2#2
  trivialDef       : Bool := false
  escapeHatch      : Bool := false
  mutantRequired   : Bool := true
  mutantRejected   : Bool := true
  driftScore       : Nat := 0
  deriving Repr, DecidableEq, Inhabited

structure SpecEdge where
  src         : Nat
  dst         : Nat
  shiftZ4     : BitVec 2 := 0#2
  driftWeight : Nat := 0
  deriving Repr, DecidableEq, Inhabited

structure SpecBundle where
  claims       : List SpecClaim
  edges        : List SpecEdge := []
  coverageGaps : Nat := 0
  deriving Repr, DecidableEq, Inhabited

inductive SpecVerdict where
  | certified
  | vetoed
  deriving Repr, DecidableEq, Inhabited

structure SpecAdversary where
  exploitQuantDomain : Bool
  exploitPresupHyp   : Bool
  exploitSheafCycle  : Bool
  exploitSpecGaming  : Bool
  exploitCoverageGap : Bool
  deriving Repr, DecidableEq, Inhabited

/-! ## Section 3: Sheaf Potential Solver & Fail-Closed Spec Fidelity Audit -/

def setSpecPot {α : Type} : List α → Nat → α → List α
  | [], _, _ => []
  | _ :: xs, 0, v => v :: xs
  | x :: xs, k + 1, v => x :: setSpecPot xs k v

def propagateSpecPotStep (n : Nat) (edges : List SpecEdge)
    (pots : List (Option (BitVec 2))) : List (Option (BitVec 2)) :=
  edges.foldl (fun acc e =>
    if e.src < n && e.dst < n then
      match acc[e.src]?, acc[e.dst]? with
      | some (some ps), some none => setSpecPot acc e.dst (some (ps + e.shiftZ4))
      | some none, some (some pd) => setSpecPot acc e.src (some (pd - e.shiftZ4))
      | _, _ => acc
    else acc) pots

def solveSpecPots (n : Nat) (edges : List SpecEdge) : List (Option (BitVec 2)) :=
  let init := List.replicate n (none : Option (BitVec 2))
  (List.range n).foldl (fun pots root =>
    match pots[root]? with
    | some none =>
      let seeded := setSpecPot pots root (some 0#2)
      (List.range n).foldl (fun p _ => propagateSpecPotStep n edges p) seeded
    | _ => pots) init

def specSheafObstructed (n : Nat) (edges : List SpecEdge) : Bool :=
  let pots := solveSpecPots n edges
  edges.any fun e =>
    if e.src < n && e.dst < n then
      match pots[e.src]?, pots[e.dst]? with
      | some (some ps), some (some pd) => (pd - ps) != e.shiftZ4
      | _, _ => true
    else false

def edgeShiftMatrix (m : Nat) (edges : List SpecEdge) (i j : Fin m) : BitVec 2 :=
  match edges.find? (fun e => e.src == i.val && e.dst == j.val) with
  | some e => e.shiftZ4
  | none   => 0#2

def edgeAdjMatrix (m : Nat) (edges : List SpecEdge) (i j : Fin m) : Bool :=
  edges.any (fun e => e.src == i.val && e.dst == j.val)

def claimHasQuantifierDrift (c : SpecClaim) : Bool :=
  !c.formalQuant.subsumes c.reqQuant

def claimHasDomainShrink (c : SpecClaim) : Bool :=
  (c.formalDomainMask &&& c.reqDomainMask) != c.reqDomainMask

def claimUninhabited (c : SpecClaim) : Bool :=
  !c.inhabited || (c.witnessCount == 0)

def claimPresupGap (c : SpecClaim) : Bool :=
  evalPresup ⟨c.assertVal, c.presupVal⟩ != 2#2

def claimSpecGaming (c : SpecClaim) : Bool :=
  c.trivialDef || c.escapeHatch || (c.mutantRequired && !c.mutantRejected)

def claimHasDefect (c : SpecClaim) : Bool :=
  claimHasQuantifierDrift c ||
  claimHasDomainShrink c ||
  c.polarityFlipped ||
  claimUninhabited c ||
  claimPresupGap c ||
  claimSpecGaming c ||
  decide (0 < c.driftScore)

def edgeHasDrift (e : SpecEdge) : Bool :=
  decide (0 < e.driftWeight)

def auditSpec (b : SpecBundle) : SpecVerdict :=
  if b.claims.any claimHasDefect ||
     b.edges.any edgeHasDrift ||
     specSheafObstructed b.claims.length b.edges ||
     decide (0 < b.coverageGaps) then
    .vetoed
  else
    .certified

def claimV1Drift (c : SpecClaim) : Nat :=
  (if claimHasQuantifierDrift c then 1 else 0) +
  (if claimHasDomainShrink c then 1 else 0) +
  (if c.polarityFlipped then 1 else 0)

def claimV2Drift (c : SpecClaim) : Nat :=
  (if claimUninhabited c then 1 else 0) +
  (if claimPresupGap c then 1 else 0)

def claimV4Drift (c : SpecClaim) : Nat :=
  (if c.trivialDef then 1 else 0) +
  (if c.escapeHatch then 1 else 0) +
  (if c.mutantRequired && !c.mutantRejected then 1 else 0)

def claimWorstDrift (c : SpecClaim) : Nat :=
  c.driftScore + claimV1Drift c + claimV2Drift c + claimV4Drift c

def claimAdversarialDrift (adv : SpecAdversary) (c : SpecClaim) : Nat :=
  c.driftScore +
  (if adv.exploitQuantDomain then claimV1Drift c else 0) +
  (if adv.exploitPresupHyp then claimV2Drift c else 0) +
  (if adv.exploitSpecGaming then claimV4Drift c else 0)

def edgesDrift (edges : List SpecEdge) : Nat :=
  (edges.map SpecEdge.driftWeight).sum

def specDrift (claims : List SpecClaim) (edges : List SpecEdge) (gaps : Nat) : Nat :=
  (claims.map claimWorstDrift).sum + edgesDrift edges + gaps

def totalSpecDrift (b : SpecBundle) : Nat :=
  specDrift b.claims b.edges b.coverageGaps +
  (if specSheafObstructed b.claims.length b.edges then 1 else 0)

def realizedAdversarialDrift (adv : SpecAdversary) (b : SpecBundle) : Nat :=
  (b.claims.map (claimAdversarialDrift adv)).sum +
  edgesDrift b.edges +
  (if adv.exploitCoverageGap then b.coverageGaps else 0) +
  (if adv.exploitSheafCycle && specSheafObstructed b.claims.length b.edges then 1 else 0)

/-! ## Section 4: Internal Soundness Lemmas -/

private theorem certified_extract (b : SpecBundle) (hCert : auditSpec b = .certified) :
    b.claims.any claimHasDefect = false ∧
    b.edges.any edgeHasDrift = false ∧
    specSheafObstructed b.claims.length b.edges = false ∧
    b.coverageGaps = 0 := by
  unfold auditSpec at hCert
  cases hC : b.claims.any claimHasDefect
  · cases hE : b.edges.any edgeHasDrift
    · cases hS : specSheafObstructed b.claims.length b.edges
      · cases hG : decide (0 < b.coverageGaps)
        · have hZero : b.coverageGaps = 0 := by
            have hNot : ¬ (0 < b.coverageGaps) := of_decide_eq_false hG
            omega
          exact ⟨rfl, rfl, rfl, hZero⟩
        · simp [hC, hE, hS, hG] at hCert
      · simp [hC, hE, hS] at hCert
    · simp [hC, hE] at hCert
  · simp [hC] at hCert

private theorem no_defect_claim_of_certified (b : SpecBundle) (hCert : auditSpec b = .certified) :
    ∀ c ∈ b.claims, claimHasDefect c = false := by
  have hEx := certified_extract b hCert
  intro c hc
  cases hb : claimHasDefect c
  · rfl
  · have hAny : b.claims.any claimHasDefect = true := List.any_eq_true.mpr ⟨c, hc, hb⟩
    rw [hAny] at hEx
    cases hEx.1

private theorem no_drift_edge_of_certified (b : SpecBundle) (hCert : auditSpec b = .certified) :
    ∀ e ∈ b.edges, edgeHasDrift e = false := by
  have hEx := certified_extract b hCert
  intro e he
  cases hb : edgeHasDrift e
  · rfl
  · have hAny : b.edges.any edgeHasDrift = true := List.any_eq_true.mpr ⟨e, he, hb⟩
    rw [hAny] at hEx
    cases hEx.2.1

private theorem claimAdversarialDrift_le_worst (adv : SpecAdversary) (c : SpecClaim) :
    claimAdversarialDrift adv c ≤ claimWorstDrift c := by
  unfold claimAdversarialDrift claimWorstDrift
  cases adv.exploitQuantDomain <;> cases adv.exploitPresupHyp <;> cases adv.exploitSpecGaming <;>
    simp <;> omega

private theorem sum_claimAdversarialDrift_le_worst (adv : SpecAdversary) (claims : List SpecClaim) :
    (claims.map (claimAdversarialDrift adv)).sum ≤ (claims.map claimWorstDrift).sum := by
  induction claims with
  | nil => simp
  | cons c cs ih =>
    simp only [List.map_cons, List.sum_cons]
    have hc := claimAdversarialDrift_le_worst adv c
    omega

private theorem claimWorstDrift_eq_zero_of_clean (c : SpecClaim)
    (hClean : claimHasDefect c = false) :
    claimWorstDrift c = 0 := by
  simp only [claimHasDefect, Bool.or_eq_false_iff, decide_eq_false_iff_not, Nat.not_lt] at hClean
  rcases hClean with ⟨⟨⟨⟨⟨⟨hQ, hD⟩, hPol⟩, hUn⟩, hPr⟩, hGam⟩, hDr⟩
  simp only [claimSpecGaming, Bool.or_eq_false_iff] at hGam
  have hScore : c.driftScore = 0 := by omega
  unfold claimWorstDrift claimV1Drift claimV2Drift claimV4Drift
  simp [hQ, hD, hPol, hUn, hPr, hGam.1.1, hGam.1.2, hGam.2, hScore]

private theorem veto_of_defect_claim (b : SpecBundle) (c : SpecClaim)
    (hc : c ∈ b.claims) (hd : claimHasDefect c = true) :
    auditSpec b = .vetoed := by
  have hAny : b.claims.any claimHasDefect = true := List.any_eq_true.mpr ⟨c, hc, hd⟩
  simp [auditSpec, hAny]

private theorem coboundary_of_specSheafObstructed_false (n : Nat) (edges : List SpecEdge)
    (hNot : specSheafObstructed n edges = false) :
    IsCoboundaryZ4 (edgeShiftMatrix n edges) (edgeAdjMatrix n edges) := by
  let pots := solveSpecPots n edges
  let f : Fin n → BitVec 2 := fun i =>
    match pots[i.val]? with
    | some (some v) => v
    | _             => 0#2
  refine ⟨f, fun i j hij => ?_⟩
  have hFindSome : ∃ e, edges.find? (fun e => e.src == i.val && e.dst == j.val) = some e := by
    cases hF : edges.find? (fun e => e.src == i.val && e.dst == j.val) with
    | some e => exact ⟨e, rfl⟩
    | none =>
      exfalso
      have hNone := List.find?_eq_none.mp hF
      simp only [edgeAdjMatrix, List.any_eq_true] at hij
      obtain ⟨e, heMem, heMatch⟩ := hij
      exact absurd heMatch (hNone e heMem)
  rcases hFindSome with ⟨e, heFind⟩
  have heMem : e ∈ edges := List.mem_of_find?_eq_some heFind
  have hePred : (e.src == i.val && e.dst == j.val) = true :=
    List.find?_some (p := fun (x : SpecEdge) => x.src == i.val && x.dst == j.val) heFind
  simp only [Bool.and_eq_true, beq_iff_eq] at hePred
  rcases hePred with ⟨hSrcEq, hDstEq⟩
  have hSrcLt : e.src < n := hSrcEq ▸ i.isLt
  have hDstLt : e.dst < n := hDstEq ▸ j.isLt
  have hEdgeFalse :
      (if e.src < n && e.dst < n then
        match pots[e.src]?, pots[e.dst]? with
        | some (some ps), some (some pd) => (pd - ps) != e.shiftZ4
        | _, _ => true
      else false) = false := by
    cases hE : (if e.src < n && e.dst < n then
        match pots[e.src]?, pots[e.dst]? with
        | some (some ps), some (some pd) => (pd - ps) != e.shiftZ4
        | _, _ => true
      else false)
    · rfl
    · exfalso
      have hAnyTrue : specSheafObstructed n edges = true := by
        unfold specSheafObstructed
        exact List.any_eq_true.mpr ⟨e, heMem, hE⟩
      rw [hAnyTrue] at hNot
      cases hNot
  have hBounds : (e.src < n && e.dst < n) = true := by
    simp [hSrcLt, hDstLt]
  simp only [hBounds, ↓reduceIte] at hEdgeFalse
  cases hPs : pots[e.src]? with
  | none => simp [hPs] at hEdgeFalse
  | some ops =>
    cases ops with
    | none => simp [hPs] at hEdgeFalse
    | some ps =>
      cases hPd : pots[e.dst]? with
      | none => simp [hPs, hPd] at hEdgeFalse
      | some opd =>
        cases opd with
        | none => simp [hPs, hPd] at hEdgeFalse
        | some pd =>
          simp only [hPs, hPd, bne_eq_false_iff_eq] at hEdgeFalse
          have hFi : f i = ps := by
            dsimp only [f]
            rw [← hSrcEq, hPs]
          have hFj : f j = pd := by
            dsimp only [f]
            rw [← hDstEq, hPd]
          have hMat : edgeShiftMatrix n edges i j = e.shiftZ4 := by
            simp [edgeShiftMatrix, heFind]
          rw [hMat, hFi, hFj, hEdgeFalse]

private theorem claims_map_append {f : SpecClaim → Nat} (c1 c2 : List SpecClaim) :
    ((c1 ++ c2).map f).sum = (c1.map f).sum + (c2.map f).sum := by
  induction c1 with
  | nil => simp
  | cons c cs ih =>
    simp only [List.cons_append, List.map_cons, List.sum_cons, ih]
    omega

private theorem edgesDrift_append (e1 e2 : List SpecEdge) :
    edgesDrift (e1 ++ e2) = edgesDrift e1 + edgesDrift e2 := by
  induction e1 with
  | nil => simp [edgesDrift]
  | cons e es ih =>
    simp only [edgesDrift, List.cons_append, List.map_cons, List.sum_cons] at ih ⊢
    omega

/-! ## Section 5: Core Specification Fidelity Theorems (8 Theorems) -/

/-- 1. Universal Certified Zero-Drift Soundness:
    Every `.certified` bundle has zero specification drift under all adversarial strategies,
    zero sheaf cohomology obstruction, zero coverage gaps, and every claim satisfies V1–V4. -/
theorem certified_implies_zero_adversarial_drift (b : SpecBundle)
    (hCert : auditSpec b = .certified) :
    specDrift b.claims b.edges b.coverageGaps = 0 ∧
    (∀ adv : SpecAdversary, realizedAdversarialDrift adv b = 0) ∧
    specSheafObstructed b.claims.length b.edges = false ∧
    b.coverageGaps = 0 ∧
    (∀ c ∈ b.claims,
      c.reqQuant.rank ≤ c.formalQuant.rank ∧
      (c.formalDomainMask &&& c.reqDomainMask) = c.reqDomainMask ∧
      c.polarityFlipped = false ∧
      c.inhabited = true ∧ 0 < c.witnessCount ∧
      evalPresup ⟨c.assertVal, c.presupVal⟩ = 2#2 ∧
      c.trivialDef = false ∧ c.escapeHatch = false ∧
      (c.mutantRequired = true → c.mutantRejected = true)) := by
  have hEx := certified_extract b hCert
  have hClaimsClean : ∀ c ∈ b.claims, claimHasDefect c = false :=
    no_defect_claim_of_certified b hCert
  have hEdgesClean : ∀ e ∈ b.edges, edgeHasDrift e = false :=
    no_drift_edge_of_certified b hCert
  have hClaimsSumZero : (b.claims.map claimWorstDrift).sum = 0 := by
    suffices h : ∀ cs : List SpecClaim, (∀ c ∈ cs, claimHasDefect c = false) →
        (cs.map claimWorstDrift).sum = 0 from h b.claims hClaimsClean
    intro cs hC
    induction cs with
    | nil => simp
    | cons x xs ih =>
      simp only [List.map_cons, List.sum_cons]
      have hx : claimWorstDrift x = 0 := claimWorstDrift_eq_zero_of_clean x (hC x (by simp))
      have hxs : (xs.map claimWorstDrift).sum = 0 := ih (fun y hy => hC y (by simp [hy]))
      omega
  have hEdgesSumZero : edgesDrift b.edges = 0 := by
    suffices h : ∀ es : List SpecEdge, (∀ e ∈ es, edgeHasDrift e = false) →
        edgesDrift es = 0 from h b.edges hEdgesClean
    intro es hE
    induction es with
    | nil => simp [edgesDrift]
    | cons x xs ih =>
      simp only [edgesDrift, List.map_cons, List.sum_cons] at ih ⊢
      have hx : x.driftWeight = 0 := by
        have hxF := hE x (by simp)
        simp only [edgeHasDrift, decide_eq_false_iff_not, Nat.not_lt] at hxF
        omega
      have hxs : edgesDrift xs = 0 := ih (fun y hy => hE y (by simp [hy]))
      simp only [edgesDrift] at hxs
      omega
  have hDriftZero : specDrift b.claims b.edges b.coverageGaps = 0 := by
    unfold specDrift
    omega
  refine ⟨hDriftZero, ?_, hEx.2.2.1, hEx.2.2.2, ?_⟩
  · intro adv
    have hSub := sum_claimAdversarialDrift_le_worst adv b.claims
    unfold realizedAdversarialDrift
    rw [hEx.2.2.1, hEx.2.2.2]
    cases adv.exploitCoverageGap <;> cases adv.exploitSheafCycle <;> simp <;> omega
  · intro c hc
    have hClean := hClaimsClean c hc
    simp only [claimHasDefect, Bool.or_eq_false_iff] at hClean
    rcases hClean with ⟨⟨⟨⟨⟨⟨hQ, hD⟩, hPol⟩, hUn⟩, hPr⟩, hGam⟩, _⟩
    simp only [claimHasQuantifierDrift, Bool.not_eq_false', QuantifierKind.subsumes,
      decide_eq_true_eq] at hQ
    simp only [claimHasDomainShrink, bne_eq_false_iff_eq] at hD
    simp only [claimUninhabited, Bool.or_eq_false_iff, Bool.not_eq_false'] at hUn
    simp only [claimPresupGap, bne_eq_false_iff_eq] at hPr
    simp only [claimSpecGaming, Bool.or_eq_false_iff, Bool.and_eq_false_iff, Bool.not_eq_false'] at hGam
    refine ⟨hQ, hD, hPol, hUn.1, Nat.pos_of_ne_zero (beq_eq_false_iff_ne.mp hUn.2), hPr, hGam.1.1, hGam.1.2, ?_⟩
    intro hReq
    rcases hGam.2 with hNotReq | hRej
    · rw [hReq] at hNotReq
      cases hNotReq
    · exact hRej

/-- 2. V1 Quantifier, Domain & Polarity Drift Veto:
    Quantifier weakening (`formalQuant.rank < reqQuant.rank`), domain mask shrinkage,
    or polarity inversion unconditionally forces `.vetoed`. -/
theorem quantifier_or_domain_drift_forces_veto (b : SpecBundle) (c : SpecClaim)
    (hc : c ∈ b.claims)
    (hV1 : c.formalQuant.rank < c.reqQuant.rank ∨
           (c.formalDomainMask &&& c.reqDomainMask) ≠ c.reqDomainMask ∨
           c.polarityFlipped = true) :
    auditSpec b = .vetoed := by
  apply veto_of_defect_claim b c hc
  rcases hV1 with hQuant | hDom | hPol
  · have hSubF : c.formalQuant.subsumes c.reqQuant = false := by
      unfold QuantifierKind.subsumes
      exact decide_eq_false (Nat.not_le_of_gt hQuant)
    simp [claimHasDefect, claimHasQuantifierDrift, hSubF]
  · have hDomT : claimHasDomainShrink c = true := by
      unfold claimHasDomainShrink
      exact bne_iff_ne.mpr hDom
    simp [claimHasDefect, hDomT]
  · simp [claimHasDefect, hPol]

/-- 3. V2 Uninhabited Hypothesis & Strawson Presupposition Gap Veto:
    Any claim lacking an inhabitance witness (`inhabited = false` or `witnessCount = 0`)
    or failing Pillar 4 presupposition evaluation (`evalPresup ≠ 2#2`, blocking `⊥`/`⊤`)
    unconditionally forces `.vetoed`. -/
theorem missing_inhabitance_or_presup_gap_forces_veto (b : SpecBundle) (c : SpecClaim)
    (hc : c ∈ b.claims)
    (hV2 : c.inhabited = false ∨ c.witnessCount = 0 ∨
           evalPresup ⟨c.assertVal, c.presupVal⟩ ≠ 2#2) :
    auditSpec b = .vetoed := by
  apply veto_of_defect_claim b c hc
  rcases hV2 with hUninh | hZero | hPres
  · simp [claimHasDefect, claimUninhabited, hUninh]
  · simp [claimHasDefect, claimUninhabited, hZero]
  · have hGapT : claimPresupGap c = true := by
      unfold claimPresupGap
      exact bne_iff_ne.mpr hPres
    simp [claimHasDefect, hGapT]

/-- 4. V3 Cross-Lemma Sheaf Cohomology Obstruction (`H¹ ≠ 0`):
    Any closed walk across claims carrying non-zero `ℤ₄` holonomy directly forbids any
    globally consistent semantic interpretation (`¬ IsCoboundaryZ4`, via
    `Sound.Sheaf.nonzero_holonomy_no_global_section_z4_nogo`) and forces `.vetoed`. -/
theorem sheaf_cycle_forbids_global_meaning (b : SpecBundle)
    (a : Fin b.claims.length) (ws : List (Fin b.claims.length))
    (hAdj : AllAdj (edgeAdjMatrix b.claims.length b.edges) (a :: ws))
    (hClosed : (a :: ws).getLast (by simp) = a)
    (hHol : walkHolonomyZ4 (edgeShiftMatrix b.claims.length b.edges) (a :: ws) ≠ 0#2) :
    ¬ IsCoboundaryZ4 (edgeShiftMatrix b.claims.length b.edges)
        (edgeAdjMatrix b.claims.length b.edges) ∧
    auditSpec b = .vetoed := by
  have hNoCob :
      ¬ IsCoboundaryZ4 (edgeShiftMatrix b.claims.length b.edges)
          (edgeAdjMatrix b.claims.length b.edges) :=
    nonzero_holonomy_no_global_section_z4_nogo
      (edgeShiftMatrix b.claims.length b.edges)
      (edgeAdjMatrix b.claims.length b.edges) a ws hAdj hClosed hHol
  have hObs : specSheafObstructed b.claims.length b.edges = true := by
    cases hb : specSheafObstructed b.claims.length b.edges
    · exact False.elim (hNoCob (coboundary_of_specSheafObstructed_false b.claims.length b.edges hb))
    · rfl
  exact ⟨hNoCob, by simp [auditSpec, hObs]⟩

/-- 5. V4 Trivial Definition Shadowing, Escape Hatches & Spec Gaming Veto:
    Trivial constant definitions, unsound escape hatches, or unrejected required mutants
    unconditionally force `.vetoed`. -/
theorem unrejected_mutant_forces_spec_gaming_veto (b : SpecBundle) (c : SpecClaim)
    (hc : c ∈ b.claims)
    (hV4 : c.trivialDef = true ∨ c.escapeHatch = true ∨
           (c.mutantRequired = true ∧ c.mutantRejected = false)) :
    auditSpec b = .vetoed := by
  apply veto_of_defect_claim b c hc
  rcases hV4 with hTriv | hEsc | ⟨hReq, hRej⟩
  · simp [claimHasDefect, claimSpecGaming, hTriv]
  · simp [claimHasDefect, claimSpecGaming, hEsc]
  · simp [claimHasDefect, claimSpecGaming, hReq, hRej]

/-- 6. V5 Fail-Closed NL Span Coverage Gate Veto:
    Any uncovered natural-language requirement span (`0 < coverageGaps`) forces `.vetoed`. -/
theorem coverage_gap_forces_veto (b : SpecBundle) (hGap : 0 < b.coverageGaps) :
    auditSpec b = .vetoed := by
  have hDec : decide (0 < b.coverageGaps) = true := decide_eq_true hGap
  simp [auditSpec, hDec]

/-- 7. Compositional Specification Drift Additivity & Monotonicity:
    Specification drift is strictly additive and monotone under appending claims,
    edges, and coverage gaps. -/
theorem spec_drift_additive_monotone (c1 c2 : List SpecClaim) (e1 e2 : List SpecEdge)
    (g1 g2 : Nat) :
    specDrift (c1 ++ c2) (e1 ++ e2) (g1 + g2) =
      specDrift c1 e1 g1 + specDrift c2 e2 g2 ∧
    specDrift c1 e1 g1 ≤ specDrift (c1 ++ c2) (e1 ++ e2) (g1 + g2) := by
  have hAdd :
      specDrift (c1 ++ c2) (e1 ++ e2) (g1 + g2) =
        specDrift c1 e1 g1 + specDrift c2 e2 g2 := by
    unfold specDrift
    rw [claims_map_append, edgesDrift_append]
    omega
  exact ⟨hAdd, by omega⟩

/-! ## Section 6: Constructive Separation Witnesses (1 Certified + 5 Orthogonal Vetoes) -/

def faithfulBaseClaim : SpecClaim :=
  { claimId := 0
  , reqQuant := .forallGlobal
  , formalQuant := .forallGlobal
  , reqDomainMask := 0x000F#64
  , formalDomainMask := 0x00FF#64
  , polarityFlipped := false
  , inhabited := true
  , witnessCount := 2
  , assertVal := 2#2
  , presupVal := 2#2
  , trivialDef := false
  , escapeHatch := false
  , mutantRequired := true
  , mutantRejected := true
  , driftScore := 0 }

def faithfulSpecBundle : SpecBundle :=
  { claims := [faithfulBaseClaim], edges := [], coverageGaps := 0 }

def v1QuantifierDriftBundle : SpecBundle :=
  { claims := [{ faithfulBaseClaim with formalQuant := .existsQ }]
  , edges := []
  , coverageGaps := 0 }

def v2PresupGapBundle : SpecBundle :=
  { claims := [{ faithfulBaseClaim with presupVal := 0#2 }]
  , edges := []
  , coverageGaps := 0 }

def v3SheafCycleBundle : SpecBundle :=
  { claims :=
      [ { faithfulBaseClaim with claimId := 0 }
      , { faithfulBaseClaim with claimId := 1 }
      , { faithfulBaseClaim with claimId := 2 } ]
  , edges :=
      [ { src := 0, dst := 1, shiftZ4 := SemanticShift.relax.toZ4, driftWeight := 0 }
      , { src := 1, dst := 2, shiftZ4 := SemanticShift.relax.toZ4, driftWeight := 0 }
      , { src := 2, dst := 0, shiftZ4 := SemanticShift.relax.toZ4, driftWeight := 0 } ]
  , coverageGaps := 0 }

def v4SpecGamingBundle : SpecBundle :=
  { claims := [{ faithfulBaseClaim with mutantRequired := true, mutantRejected := false }]
  , edges := []
  , coverageGaps := 0 }

def v5CoverageGapBundle : SpecBundle :=
  { claims := [faithfulBaseClaim]
  , edges := []
  , coverageGaps := 1 }

/-- 8. Constructive Orthogonal Separation across V1–V5:
    Exhibits 1 genuinely `.certified` bundle and 5 single-defect `.vetoed` bundles
    covering V1 (quantifier/domain drift), V2 (uninhabited/presupposition gap),
    V3 (locally clean 3-lemma `H¹ ≠ 0` sheaf cycle that certifies when edges are empty),
    V4 (unrejected mutant spec gaming), and V5 (NL coverage gap). -/
theorem spec_fidelity_constructive_separation :
    auditSpec faithfulSpecBundle = .certified ∧
    auditSpec v1QuantifierDriftBundle = .vetoed ∧
    auditSpec v2PresupGapBundle = .vetoed ∧
    auditSpec v3SheafCycleBundle = .vetoed ∧
    auditSpec { v3SheafCycleBundle with edges := [] } = .certified ∧
    auditSpec v4SpecGamingBundle = .vetoed ∧
    auditSpec v5CoverageGapBundle = .vetoed := by
  decide

end Sound.SpecFidelity
