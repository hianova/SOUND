/-
  Sound.VideoFidelity — Universal Spatiotemporal Video-to-Lean Fidelity (Pillar 7)
  ==================================================================================
  Formalizes fail-closed video trajectory verification atop Q16.16 fixed-point
  kinematics, rigid-body non-interpenetration, B4 occlusion bilattice semantics
  (`0#2 = BOT` occluded), and cross-occlusion discrete Čech sheaf cohomology (`H¹ ≠ 0`)
  across 5 orthogonal attack vectors (`VV1`–`VV5`):
  - VV1 Kinematic Continuity: bounded velocity & acceleration residual between
    consecutive visible detections (`visibleB4 = 2#2`), skipping occluded `BOT` frames.
  - VV2 Physics Clip & Invariant Drift: pairwise Q8 squared-distance non-interpenetration
    and RG-MDL invariant conservation across time.
  - VV3 Cross-Occlusion Sheaf Obstruction (`H¹ ≠ 0`): reuses `Sound.Sheaf.IsCoboundaryZ4`
    and `nonzero_holonomy_no_global_section_z4_nogo` to catch disappearance/morphing loops.
  - VV4 Ungrounded Proposer & Escape Hatches: vetoes low-IoU detections, `B4_TOP`
    contradictions (`3#2`), and `escapeHatch = true`.
  - VV5 Temporal Coverage Gap: vetoes incomplete frame coverage (`coveredFrames < totalFrames`).

  Zero external imports beyond `Sound.Bilattice`, `Sound.Sheaf`, `Sound.SpecFidelity`. Zero `sorryAx`.
-/
import Sound.Bilattice
import Sound.Sheaf
import Sound.SpecFidelity

namespace Sound.VideoFidelity

open Sound.Bilattice
open Sound.Sheaf
open Sound.SpecFidelity

/-! ## Section 1: Q16.16 Track Samples, Occlusion Sheaf Edges & Bundles -/

def sheafNodeBound : Nat := 32

structure VideoTrackSample where
  frameIdx     : Nat
  objId        : Nat
  templateId   : Nat := 0
  posX         : Int
  posY         : Int
  posZ         : Int
  velX         : Int := 0
  velY         : Int := 0
  velZ         : Int := 0
  radiusQ16    : Int := 32768
  iouQ16       : Int := 65536
  visibleB4    : B4 := 2#2
  invariantQ16 : Int := 0
  deriving Repr, DecidableEq, Inhabited

structure OcclusionEdge where
  src         : Nat
  dst         : Nat
  shiftZ4     : BitVec 2 := 0#2
  driftWeight : Nat := 0
  deriving Repr, DecidableEq, Inhabited

def OcclusionEdge.toSpecEdge (e : OcclusionEdge) : SpecEdge :=
  { src := e.src, dst := e.dst, shiftZ4 := e.shiftZ4, driftWeight := e.driftWeight }

structure VideoBundle where
  samples       : List VideoTrackSample
  edges         : List OcclusionEdge := []
  totalFrames   : Nat := 1
  coveredFrames : Nat := 1
  vMaxQ16       : Nat := 65536
  aMaxQ16       : Nat := 32768
  epsQ16        : Nat := 4096
  invTolQ16     : Nat := 4096
  minIouQ16     : Int := 32768
  escapeHatch   : Bool := false
  deriving Repr, DecidableEq, Inhabited

/-! ## Section 2: Fixed-Point Kinematics, Non-Interpenetration & VV1–VV5 Audits -/

def l1StepDist (s1 s2 : VideoTrackSample) : Nat :=
  (s2.posX - s1.posX).natAbs +
  (s2.posY - s1.posY).natAbs +
  (s2.posZ - s1.posZ).natAbs

def l1AccResidual (s1 s2 : VideoTrackSample) (dt : Nat) : Nat :=
  let dtI : Int := Int.ofNat dt
  (s2.posX - s1.posX - s1.velX * dtI).natAbs +
  (s2.posY - s1.posY - s1.velY * dtI).natAbs +
  (s2.posZ - s1.posZ - s1.velZ * dtI).natAbs

def scaleQ8 (n : Nat) : Nat :=
  (min n 2147483647) >>> 8

def nonnegInt (x : Int) : Nat :=
  if x ≤ 0 then 0 else x.natAbs

def sqDistGeSumRadiiQ8 (s1 s2 : VideoTrackSample) : Bool :=
  let dx := scaleQ8 (s1.posX - s2.posX).natAbs
  let dy := scaleQ8 (s1.posY - s2.posY).natAbs
  let dz := scaleQ8 (s1.posZ - s2.posZ).natAbs
  let rsum := scaleQ8 (nonnegInt s1.radiusQ16 + nonnegInt s2.radiusQ16)
  decide (rsum * rsum ≤ dx * dx + dy * dy + dz * dz)

def findNextVisible (objId : Nat) : List VideoTrackSample → Option VideoTrackSample
  | [] => none
  | s :: rest =>
    if s.objId == objId && s.visibleB4 == 2#2 then some s else findNextVisible objId rest

def visibleTransitions : List VideoTrackSample → List (VideoTrackSample × VideoTrackSample)
  | [] => []
  | s :: rest =>
    if s.visibleB4 == 2#2 then
      match findNextVisible s.objId rest with
      | some nxt => (s, nxt) :: visibleTransitions rest
      | none     => visibleTransitions rest
    else
      visibleTransitions rest

def pairwiseSamples : List VideoTrackSample → List (VideoTrackSample × VideoTrackSample)
  | [] => []
  | s :: rest => (rest.map (fun t => (s, t))) ++ pairwiseSamples rest

def kinematicPairViolation (b : VideoBundle) (s1 s2 : VideoTrackSample) : Bool :=
  if s2.frameIdx ≤ s1.frameIdx then
    true
  else
    let dt := s2.frameIdx - s1.frameIdx
    let velViolation := decide (b.vMaxQ16 * dt + b.epsQ16 < l1StepDist s1 s2)
    let accViolation :=
      if dt == 1 then decide (b.aMaxQ16 + b.epsQ16 < l1AccResidual s1 s2 1) else false
    velViolation || accViolation

def hasVV1KinematicBreak (b : VideoBundle) : Bool :=
  (visibleTransitions b.samples).any fun p => kinematicPairViolation b p.1 p.2

def collisionPairViolation (s1 s2 : VideoTrackSample) : Bool :=
  s1.frameIdx == s2.frameIdx &&
  s1.objId != s2.objId &&
  s1.visibleB4 == 2#2 &&
  s2.visibleB4 == 2#2 &&
  !sqDistGeSumRadiiQ8 s1 s2

def invariantPairViolation (b : VideoBundle) (s1 s2 : VideoTrackSample) : Bool :=
  decide (b.invTolQ16 < (s2.invariantQ16 - s1.invariantQ16).natAbs)

def hasVV2PhysicsDrift (b : VideoBundle) : Bool :=
  (pairwiseSamples b.samples).any (fun p => collisionPairViolation p.1 p.2) ||
  (visibleTransitions b.samples).any (fun p => invariantPairViolation b p.1 p.2)

def activeEdgeNodes (edges : List OcclusionEdge) : Nat :=
  let mx := edges.foldl (fun acc e => max acc (max (e.src + 1) (e.dst + 1))) 1
  min sheafNodeBound mx

def hasOobOcclusionEdge (edges : List OcclusionEdge) : Bool :=
  edges.any (fun e => decide (sheafNodeBound ≤ e.src) || decide (sheafNodeBound ≤ e.dst))

def hasVV3SheafObstruction (b : VideoBundle) : Bool :=
  hasOobOcclusionEdge b.edges ||
  specSheafObstructed (activeEdgeNodes b.edges) (b.edges.map OcclusionEdge.toSpecEdge) ||
  b.edges.any (fun e => decide (0 < e.driftWeight))

def sampleUngrounded (b : VideoBundle) (s : VideoTrackSample) : Bool :=
  s.visibleB4 == 3#2 ||
  (s.visibleB4 == 2#2 && decide (s.iouQ16 < b.minIouQ16))

def hasVV4UngroundedProposer (b : VideoBundle) : Bool :=
  b.escapeHatch ||
  b.samples.any (sampleUngrounded b) ||
  !b.samples.any (fun s => s.visibleB4 == 2#2)

def hasVV5CoverageGap (b : VideoBundle) : Bool :=
  b.samples.isEmpty || decide (b.totalFrames == 0) || decide (b.coveredFrames < b.totalFrames)

def auditVideo (b : VideoBundle) : SpecVerdict :=
  if hasVV1KinematicBreak b ||
     hasVV2PhysicsDrift b ||
     hasVV3SheafObstruction b ||
     hasVV4UngroundedProposer b ||
     hasVV5CoverageGap b then
    .vetoed
  else
    .certified

/-! ## Section 3: Homomorphic Projection into Pillar 6 `SpecBundle` -/

def videoSummaryClaim (b : VideoBundle) : SpecClaim :=
  { claimId := 1
    reqQuant := .forallGlobal
    formalQuant := if hasVV1KinematicBreak b || hasVV2PhysicsDrift b then .ground else .forallGlobal
    reqDomainMask := 1#64
    formalDomainMask := 1#64
    polarityFlipped := false
    inhabited := !b.samples.isEmpty
    witnessCount := b.samples.length
    assertVal := 2#2
    presupVal := if b.samples.any (fun s => decide (s.visibleB4 == 3#2)) then 3#2 else 2#2
    trivialDef := false
    escapeHatch := b.escapeHatch || b.samples.any (sampleUngrounded b) ||
                   !b.samples.any (fun s => s.visibleB4 == 2#2)
    mutantRequired := false
    mutantRejected := true
    driftScore := if hasVV1KinematicBreak b || hasVV2PhysicsDrift b then 1 else 0 }

def videoToSpecBundle (b : VideoBundle) : SpecBundle :=
  let nNodes := activeEdgeNodes b.edges
  let claims := List.replicate nNodes (videoSummaryClaim b)
  let edges := b.edges.map OcclusionEdge.toSpecEdge
  let gaps := if hasVV5CoverageGap b || hasOobOcclusionEdge b.edges then 1 else 0
  { claims := claims, edges := edges, coverageGaps := gaps }

/-! ## Section 4: Formal Soundness & Occlusion Theorems -/

theorem auditVideo_certified_iff_clean (b : VideoBundle) :
    auditVideo b = .certified ↔
      hasVV1KinematicBreak b = false ∧
      hasVV2PhysicsDrift b = false ∧
      hasVV3SheafObstruction b = false ∧
      hasVV4UngroundedProposer b = false ∧
      hasVV5CoverageGap b = false := by
  unfold auditVideo
  constructor
  · intro h
    cases h1 : hasVV1KinematicBreak b <;>
    cases h2 : hasVV2PhysicsDrift b <;>
    cases h3 : hasVV3SheafObstruction b <;>
    cases h4 : hasVV4UngroundedProposer b <;>
    cases h5 : hasVV5CoverageGap b <;>
    simp [h1, h2, h3, h4, h5] at h ⊢
  · rintro ⟨h1, h2, h3, h4, h5⟩
    simp [h1, h2, h3, h4, h5]

/-- Leading or interleaved `B4_BOT` (`0#2`) occluded frames never introduce kinematic transitions. -/
theorem b4_bot_occlusion_ignored_in_transitions
    (s : VideoTrackSample) (rest : List VideoTrackSample)
    (hBot : s.visibleB4 = 0#2) :
    visibleTransitions (s :: rest) = visibleTransitions rest := by
  simp [visibleTransitions, hBot]

theorem kinematic_teleport_forces_veto (b : VideoBundle) (s1 s2 : VideoTrackSample)
    (hPair : (s1, s2) ∈ visibleTransitions b.samples)
    (hKin : kinematicPairViolation b s1 s2 = true) :
    auditVideo b = .vetoed := by
  have hVV1 : hasVV1KinematicBreak b = true := by
    unfold hasVV1KinematicBreak
    exact List.any_eq_true.mpr ⟨(s1, s2), hPair, hKin⟩
  simp [auditVideo, hVV1]

theorem interpenetration_forces_veto (b : VideoBundle) (s1 s2 : VideoTrackSample)
    (hPair : (s1, s2) ∈ pairwiseSamples b.samples)
    (hCol : collisionPairViolation s1 s2 = true) :
    auditVideo b = .vetoed := by
  have hColAny : (pairwiseSamples b.samples).any (fun p => collisionPairViolation p.1 p.2) = true :=
    List.any_eq_true.mpr ⟨(s1, s2), hPair, hCol⟩
  have hVV2 : hasVV2PhysicsDrift b = true := by
    simp [hasVV2PhysicsDrift, hColAny]
  simp [auditVideo, hVV2]

/-- Any closed occlusion loop with non-zero `ℤ₄` holonomy forbids any globally
    consistent object identity interpretation (`¬ IsCoboundaryZ4`) and forces `.vetoed`. -/
theorem occlusion_holonomy_forces_veto (b : VideoBundle)
    (a : Fin (activeEdgeNodes b.edges)) (ws : List (Fin (activeEdgeNodes b.edges)))
    (hAdj : AllAdj (edgeAdjMatrix (activeEdgeNodes b.edges) (b.edges.map OcclusionEdge.toSpecEdge)) (a :: ws))
    (hClosed : (a :: ws).getLast (by simp) = a)
    (hHol : walkHolonomyZ4 (edgeShiftMatrix (activeEdgeNodes b.edges) (b.edges.map OcclusionEdge.toSpecEdge)) (a :: ws) ≠ 0#2) :
    ¬ IsCoboundaryZ4 (edgeShiftMatrix (activeEdgeNodes b.edges) (b.edges.map OcclusionEdge.toSpecEdge))
        (edgeAdjMatrix (activeEdgeNodes b.edges) (b.edges.map OcclusionEdge.toSpecEdge)) ∧
    auditVideo b = .vetoed := by
  let m := activeEdgeNodes b.edges
  let edgesSpec := b.edges.map OcclusionEdge.toSpecEdge
  have hNoCob :
      ¬ IsCoboundaryZ4 (edgeShiftMatrix m edgesSpec) (edgeAdjMatrix m edgesSpec) :=
    nonzero_holonomy_no_global_section_z4_nogo
      (edgeShiftMatrix m edgesSpec) (edgeAdjMatrix m edgesSpec) a ws hAdj hClosed hHol
  have hObs : specSheafObstructed m edgesSpec = true := by
    cases hs : specSheafObstructed m edgesSpec
    · exact False.elim (hNoCob (coboundary_of_specSheafObstructed_false m edgesSpec hs))
    · rfl
  have hVV3 : hasVV3SheafObstruction b = true := by
    simp [hasVV3SheafObstruction, m, edgesSpec, hObs]
  exact ⟨hNoCob, by simp [auditVideo, hVV3]⟩

theorem ungrounded_sample_forces_veto (b : VideoBundle) (s : VideoTrackSample)
    (hs : s ∈ b.samples) (hBad : sampleUngrounded b s = true) :
    auditVideo b = .vetoed := by
  have hVV4 : hasVV4UngroundedProposer b = true := by
    unfold hasVV4UngroundedProposer
    simp [List.any_eq_true.mpr ⟨s, hs, hBad⟩]
  simp [auditVideo, hVV4]

theorem temporal_coverage_gap_forces_veto (b : VideoBundle)
    (hGap : b.coveredFrames < b.totalFrames) :
    auditVideo b = .vetoed := by
  have hVV5 : hasVV5CoverageGap b = true := by
    simp [hasVV5CoverageGap, decide_eq_true hGap]
  simp [auditVideo, hVV5]

/-- Homomorphic security reduction: every `VV1`–`VV5` video veto lowers to a
    Pillar-6 `SpecFidelity` `.vetoed` verdict under `videoToSpecBundle`. -/
theorem video_to_spec_bundle_preserves_veto (b : VideoBundle)
    (hVeto : auditVideo b = .vetoed) :
    auditSpec (videoToSpecBundle b) = .vetoed := by
  unfold auditVideo at hVeto
  by_cases h12 : hasVV1KinematicBreak b = true ∨ hasVV2PhysicsDrift b = true
  · have hDrift : claimHasQuantifierDrift (videoSummaryClaim b) = true := by
      rcases h12 with h1 | h2
      · simp [claimHasQuantifierDrift, QuantifierKind.subsumes, QuantifierKind.rank, videoSummaryClaim, h1]
      · simp [claimHasQuantifierDrift, QuantifierKind.subsumes, QuantifierKind.rank, videoSummaryClaim, h2]
    have hDef : claimHasDefect (videoSummaryClaim b) = true := by
      simp [claimHasDefect, hDrift]
    have hMem : videoSummaryClaim b ∈ (videoToSpecBundle b).claims := by
      unfold videoToSpecBundle
      have hPos : 0 < activeEdgeNodes b.edges := by
        unfold activeEdgeNodes sheafNodeBound
        have hfold : ∀ (es : List OcclusionEdge) (acc : Nat), 1 ≤ acc →
            1 ≤ es.foldl (fun a e => max a (max (e.src + 1) (e.dst + 1))) acc := by
          intro es
          induction es with
          | nil => intro acc h; exact h
          | cons hd tl ih => intro acc h; exact ih _ (Nat.le_trans h (Nat.le_max_left _ _))
        exact Nat.lt_min.mpr ⟨by decide, hfold b.edges 1 (Nat.le_refl 1)⟩
      exact List.mem_replicate.mpr ⟨Nat.ne_of_gt hPos, rfl⟩
    have hAny : (videoToSpecBundle b).claims.any claimHasDefect = true :=
      List.any_eq_true.mpr ⟨videoSummaryClaim b, hMem, hDef⟩
    simp [auditSpec, hAny]
  · simp [not_or] at h12
    rcases h12 with ⟨h1, h2⟩
    have hRest : hasVV3SheafObstruction b = true ∨
                 hasVV4UngroundedProposer b = true ∨
                 hasVV5CoverageGap b = true := by
      cases h3 : hasVV3SheafObstruction b <;>
      cases h4 : hasVV4UngroundedProposer b <;>
      cases h5 : hasVV5CoverageGap b <;>
      simp [h1, h2, h3, h4, h5] at hVeto ⊢
    have hPos : 0 < activeEdgeNodes b.edges := by
      unfold activeEdgeNodes sheafNodeBound
      have hfold : ∀ (es : List OcclusionEdge) (acc : Nat), 1 ≤ acc →
          1 ≤ es.foldl (fun a e => max a (max (e.src + 1) (e.dst + 1))) acc := by
        intro es
        induction es with
        | nil => intro acc h; exact h
        | cons hd tl ih => intro acc h; exact ih _ (Nat.le_trans h (Nat.le_max_left _ _))
      exact Nat.lt_min.mpr ⟨by decide, hfold b.edges 1 (Nat.le_refl 1)⟩
    rcases hRest with h3 | h4 | h5
    · unfold hasVV3SheafObstruction at h3
      cases hOob : hasOobOcclusionEdge b.edges
      · cases hObs : specSheafObstructed (activeEdgeNodes b.edges) (b.edges.map OcclusionEdge.toSpecEdge)
        · simp [hOob, hObs] at h3
          rcases h3 with ⟨e, he, hw⟩
          have heMem : OcclusionEdge.toSpecEdge e ∈ (videoToSpecBundle b).edges := by
            simp [videoToSpecBundle]
            exact ⟨e, he, rfl⟩
          have heAny : (videoToSpecBundle b).edges.any edgeHasDrift = true :=
            List.any_eq_true.mpr ⟨OcclusionEdge.toSpecEdge e, heMem, by simp [edgeHasDrift, OcclusionEdge.toSpecEdge, hw]⟩
          simp [auditSpec, heAny]
        · have hLen : (videoToSpecBundle b).claims.length = activeEdgeNodes b.edges := by
            simp [videoToSpecBundle]
          have hObsSpec : specSheafObstructed (videoToSpecBundle b).claims.length (videoToSpecBundle b).edges = true := by
            simpa [videoToSpecBundle, hLen] using hObs
          simp [auditSpec, hObsSpec]
      · have hGap : 0 < (videoToSpecBundle b).coverageGaps := by
          simp [videoToSpecBundle, hOob]
        exact coverage_gap_forces_veto (videoToSpecBundle b) hGap
    · have hEsc : (videoSummaryClaim b).escapeHatch = true := by
        simpa [videoSummaryClaim, hasVV4UngroundedProposer] using h4
      have hDef : claimHasDefect (videoSummaryClaim b) = true := by
        simp [claimHasDefect, claimSpecGaming, hEsc]
      have hMem : videoSummaryClaim b ∈ (videoToSpecBundle b).claims := by
        unfold videoToSpecBundle
        exact List.mem_replicate.mpr ⟨Nat.ne_of_gt hPos, rfl⟩
      have hAny : (videoToSpecBundle b).claims.any claimHasDefect = true :=
        List.any_eq_true.mpr ⟨videoSummaryClaim b, hMem, hDef⟩
      simp [auditSpec, hAny]
    · have hGap : 0 < (videoToSpecBundle b).coverageGaps := by
        simp [videoToSpecBundle, h5]
      exact coverage_gap_forces_veto (videoToSpecBundle b) hGap

/-! ## Section 5: Constructive Separation Witness (`CERTIFIED` vs `VETOED`) -/

def cleanSampleBundle : VideoBundle :=
  { samples :=
      [ { frameIdx := 0, objId := 0, posX := 0, posY := 0, posZ := 0,
          velX := 32768, radiusQ16 := 16384, iouQ16 := 60000, visibleB4 := 2#2, invariantQ16 := 65536 },
        { frameIdx := 1, objId := 0, posX := 0, posY := 0, posZ := 0,
          velX := 0, radiusQ16 := 16384, iouQ16 := 0, visibleB4 := 0#2, invariantQ16 := 65536 },
        { frameIdx := 2, objId := 0, posX := 65536, posY := 0, posZ := 0,
          velX := 32768, radiusQ16 := 16384, iouQ16 := 61000, visibleB4 := 2#2, invariantQ16 := 65536 } ]
    edges := [ { src := 0, dst := 2, shiftZ4 := 0#2, driftWeight := 0 } ]
    totalFrames := 3
    coveredFrames := 3
    vMaxQ16 := 65536
    aMaxQ16 := 32768
    epsQ16 := 4096
    invTolQ16 := 4096
    minIouQ16 := 32768
    escapeHatch := false }

def corruptedOcclusionBundle : VideoBundle :=
  { cleanSampleBundle with
      edges :=
        [ { src := 0, dst := 1, shiftZ4 := 1#2 },
          { src := 1, dst := 2, shiftZ4 := 1#2 },
          { src := 2, dst := 0, shiftZ4 := 0#2 } ] }

theorem video_fidelity_constructive_separation :
    auditVideo cleanSampleBundle = .certified ∧
    auditVideo corruptedOcclusionBundle = .vetoed := by
  decide

/-! ## Section 6: Open-Scene Environment, Behavior & Reactive Policy Semantics -/

inductive EnvKind where
  | skyOpen
  | urbanFacade
  | groundSurface
  | roadCorridor
  | indoorStatic
  deriving Repr, DecidableEq, Inhabited

inductive BehaviorKind where
  | staticPerched
  | freeFall
  | cruisingMotion
  | approachingHazard
  | impactCollision
  | restOnGround
  deriving Repr, DecidableEq, Inhabited

inductive PolicyAction where
  | proceed
  | monitorElevated
  | clearDropZone
  | detourAvoidHazard
  deriving Repr, DecidableEq, Inhabited

structure SceneFrameObs where
  frameIdx   : Nat
  env        : EnvKind
  behavior   : BehaviorKind
  bgVyQ16    : Int := 0
  worldVyQ16 : Int := 0
  areaQ16    : Int := 0
  audioRmsQ16 : Int := 0
  deriving Repr, DecidableEq, Inhabited

def derivePolicyAction (obs : SceneFrameObs) : PolicyAction :=
  match obs.behavior with
  | .freeFall          => .clearDropZone
  | .approachingHazard => .detourAvoidHazard
  | .impactCollision   => .detourAvoidHazard
  | .staticPerched     => if obs.env == .skyOpen then .monitorElevated else .proceed
  | _                  => .proceed

def isProtectiveAction (a : PolicyAction) : Bool :=
  a == .clearDropZone || a == .detourAvoidHazard

def isCriticalHazard (b : BehaviorKind) : Bool :=
  b == .freeFall || b == .approachingHazard || b == .impactCollision

def sceneHasBehavior (frames : List SceneFrameObs) (b : BehaviorKind) : Bool :=
  frames.any (fun f => f.behavior == b)

def sceneHasEnv (frames : List SceneFrameObs) (e : EnvKind) : Bool :=
  frames.any (fun f => f.env == e)

def scenePolicySound (frames : List SceneFrameObs) : Bool :=
  frames.all (fun f => !isCriticalHazard f.behavior || isProtectiveAction (derivePolicyAction f))

theorem freefall_forces_clear_drop_zone (obs : SceneFrameObs)
    (hFall : obs.behavior = .freeFall) :
    derivePolicyAction obs = .clearDropZone := by
  simp [derivePolicyAction, hFall]

theorem impact_forces_detour_avoid_hazard (obs : SceneFrameObs)
    (hImp : obs.behavior = .impactCollision) :
    derivePolicyAction obs = .detourAvoidHazard := by
  simp [derivePolicyAction, hImp]

theorem approaching_hazard_forces_detour (obs : SceneFrameObs)
    (hApp : obs.behavior = .approachingHazard) :
    derivePolicyAction obs = .detourAvoidHazard := by
  simp [derivePolicyAction, hApp]

theorem derivePolicyAction_always_mitigates_critical_hazards (frames : List SceneFrameObs) :
    scenePolicySound frames = true := by
  unfold scenePolicySound
  rw [List.all_eq_true]
  intro f _
  cases hb : f.behavior <;>
  simp [isCriticalHazard, isProtectiveAction, derivePolicyAction, hb]

structure DistilledSceneEvent where
  startIdx      : Nat
  endIdx        : Nat
  env           : EnvKind
  behavior      : BehaviorKind
  peakSignalQ16 : Int := 0
  peakAuxQ16    : Int := 0
  deriving Repr, DecidableEq, Inhabited

def distilledEventToObs (e : DistilledSceneEvent) : SceneFrameObs :=
  { frameIdx := e.startIdx
    env := e.env
    behavior := e.behavior
    worldVyQ16 := e.peakSignalQ16
    audioRmsQ16 := e.peakAuxQ16 }

def distilledSpecSound (events : List DistilledSceneEvent) : Bool :=
  scenePolicySound (events.map distilledEventToObs)

theorem distilled_spec_always_policy_sound (events : List DistilledSceneEvent) :
    distilledSpecSound events = true := by
  unfold distilledSpecSound
  exact derivePolicyAction_always_mitigates_critical_hazards (events.map distilledEventToObs)

theorem distilled_hazard_preserved (events : List DistilledSceneEvent) (e : DistilledSceneEvent)
    (_hMem : e ∈ events) (hCrit : isCriticalHazard e.behavior = true) :
    isProtectiveAction (derivePolicyAction (distilledEventToObs e)) = true := by
  unfold isCriticalHazard at hCrit
  cases hb : e.behavior <;> simp_all [distilledEventToObs, derivePolicyAction, isProtectiveAction]

theorem distilled_empty_sound :
    distilledSpecSound [] = true := by
  decide

end Sound.VideoFidelity
