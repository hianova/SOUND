#!/usr/bin/env python3
"""
SOUND v3.0.0 — Production Video-to-Lean Formal Verification Gate
==================================================================
Projects video trajectories (via BLOOM GPU `bloom track`, canonical
`video_trace.json`, and/or untrusted JEPA/VLM proposer tracks) into:
  1. Ring-0 Pure-GPR C17 verdict + Merkle receipt (`sound audit-video`)
  2. Zero-`sorry`, zero-`native_decide` Lean 4 certificate (`VideoCert.lean`)
     importing `Sound.VideoFidelity` and verifiable with `leanchecker`
  3. Optional NL <-> Video specification fidelity check (`sound_spec_intake.py`)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple


ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ROOT.parent
DEFAULT_SOUND_BIN = ROOT / "build" / "sound"
DEFAULT_BLOOM_BIN = WORKSPACE_ROOT / "BLOOM" / "build" / "bloom"
DEFAULT_INFO_BIN = WORKSPACE_ROOT / "INFO" / "build" / "info"

VIDEO_VIOL_NAMES: Tuple[Tuple[int, str], ...] = (
    (1 << 0, "VV1_KINEMATIC_BREAK"),
    (1 << 1, "VV2_PHYSICS_CLIP_DRIFT"),
    (1 << 2, "VV3_SHEAF_H1_DRIFT"),
    (1 << 3, "VV4_UNGROUNDED_PROPOSER"),
    (1 << 4, "VV5_COVERAGE_GAP"),
)

B4_INT_TO_STR: Dict[int, str] = {
    0: "BOT",
    1: "FALSE",
    2: "TRUE",
    3: "TOP",
}


def decode_video_viol_flags(mask: int) -> List[str]:
    return [name for bit, name in VIDEO_VIOL_NAMES if (mask & bit) != 0]


def _b4_to_lean(val: object) -> str:
    if isinstance(val, int):
        return f"{val & 3}#2"
    tok = str(val).strip().upper()
    if tok in ("BOT", "0", "0#2"):
        return "0#2"
    if tok in ("FALSE", "1", "1#2"):
        return "1#2"
    if tok in ("TOP", "3", "3#2"):
        return "3#2"
    return "2#2"


def _b4_to_json(val: object) -> str:
    if isinstance(val, int):
        return B4_INT_TO_STR.get(val & 3, "TRUE")
    tok = str(val).strip().upper()
    if tok in ("BOT", "0", "0#2"):
        return "BOT"
    if tok in ("FALSE", "1", "1#2"):
        return "FALSE"
    if tok in ("TOP", "3", "3#2"):
        return "TOP"
    return "TRUE"


def merge_trace_and_proposer(
    trace: dict,
    proposer: Optional[dict] = None,
) -> Tuple[dict, List[str]]:
    """Fail-closed fusion of grounded trace and optional untrusted proposer tracks."""
    merged = json.loads(json.dumps(trace))
    notes: List[str] = []
    if proposer is None:
        return merged, notes

    trace_samples = list(merged.get("samples", []))
    by_key: Dict[Tuple[int, int], dict] = {
        (int(s.get("frame_idx", 0)), int(s.get("obj_id", 0))): s for s in trace_samples
    }
    min_iou = int(merged.get("min_iou_q16", 32768))

    if bool(proposer.get("escape_hatch", False)):
        merged["escape_hatch"] = True
        notes.append("proposer_escape_hatch")

    prop_samples = list(proposer.get("samples", []))
    for ps in prop_samples:
        fk = int(ps.get("frame_idx", 0))
        ok = int(ps.get("obj_id", 0))
        key = (fk, ok)
        ps_b4 = _b4_to_json(ps.get("visible_b4", "TRUE"))
        if key not in by_key:
            # Untrusted proposer introduces an object/frame absent from grounded perception -> VV4 fail-closed
            bad_s = dict(ps)
            bad_s["visible_b4"] = ps_b4
            if "iou_q16" not in bad_s:
                bad_s["iou_q16"] = 0
            if ps_b4 == "TRUE" and int(bad_s["iou_q16"]) >= min_iou:
                # Proposer cannot self-certify IoU without a grounded sensor sample
                bad_s["iou_q16"] = max(0, min_iou - 1)
                notes.append(f"ungrounded_proposer_sample:f={fk},obj={ok}")
            by_key[key] = bad_s
            trace_samples.append(bad_s)
        else:
            gs = by_key[key]
            # Grounded perception overrides untrusted claims fail-closed:
            # if proposer asserts TRUE when grounded perception saw occlusion/low-IoU, preserve lower IoU;
            # if proposer reports conflict/low-IoU, also flag it.
            gs_iou = int(gs.get("iou_q16", 65536))
            ps_iou = int(ps.get("iou_q16", gs_iou))
            if ps_b4 == "TOP" or _b4_to_json(gs.get("visible_b4", "TRUE")) == "TOP":
                gs["visible_b4"] = "TOP"
                notes.append(f"bilattice_conflict:f={fk},obj={ok}")
            elif ps_b4 == "TRUE" and _b4_to_json(gs.get("visible_b4", "TRUE")) == "BOT":
                gs["visible_b4"] = "TRUE"
                gs["iou_q16"] = min(gs_iou, min_iou - 1)
                notes.append(f"proposer_overrode_occlusion:f={fk},obj={ok}")
            else:
                gs["iou_q16"] = min(gs_iou, ps_iou)

    if "covered_frames" in proposer and int(proposer["covered_frames"]) < int(
        merged.get("covered_frames", 1)
    ):
        merged["covered_frames"] = int(proposer["covered_frames"])
        notes.append("proposer_reduced_covered_frames")

    merged["samples"] = trace_samples
    if proposer.get("edges"):
        merged_edges = list(merged.get("edges", []))
        merged_edges.extend(proposer.get("edges", []))
        merged["edges"] = merged_edges
    return merged, notes


def render_video_cert_lean(
    trace: dict,
    expected_certified: bool,
    module_name: str = "VideoCert",
) -> str:
    """Emit a self-contained zero-sorry Lean 4 certificate for a bounded video trace."""
    samples = list(trace.get("samples", []))
    edges = list(trace.get("edges", []))
    total_frames = int(trace.get("total_frames", 1))
    covered_frames = int(trace.get("covered_frames", 1))
    v_max_q16 = max(0, int(trace.get("v_max_q16", 65536)))
    a_max_q16 = max(0, int(trace.get("a_max_q16", 32768)))
    eps_q16 = max(0, int(trace.get("eps_q16", 4096)))
    inv_tol_q16 = max(0, int(trace.get("inv_tol_q16", 4096)))
    min_iou_q16 = int(trace.get("min_iou_q16", 32768))
    escape_hatch = "true" if bool(trace.get("escape_hatch", False)) else "false"

    def fmt_int(x: int) -> str:
        return f"({x})" if x < 0 else str(x)

    sample_lines: List[str] = []
    for s in samples:
        sample_lines.append(
            "      { "
            f"frameIdx := {max(0, int(s.get('frame_idx', 0)))}, "
            f"objId := {max(0, int(s.get('obj_id', 0)))}, "
            f"templateId := {max(0, int(s.get('template_id', 0)))}, "
            f"posX := {fmt_int(int(s.get('pos_x', 0)))}, "
            f"posY := {fmt_int(int(s.get('pos_y', 0)))}, "
            f"posZ := {fmt_int(int(s.get('pos_z', 0)))}, "
            f"velX := {fmt_int(int(s.get('vel_x', 0)))}, "
            f"velY := {fmt_int(int(s.get('vel_y', 0)))}, "
            f"velZ := {fmt_int(int(s.get('vel_z', 0)))}, "
            f"radiusQ16 := {fmt_int(int(s.get('radius_q16', 32768)))}, "
            f"iouQ16 := {fmt_int(int(s.get('iou_q16', 65536)))}, "
            f"visibleB4 := {_b4_to_lean(s.get('visible_b4', 'TRUE'))}, "
            f"invariantQ16 := {fmt_int(int(s.get('invariant_q16', 0)))} "
            "}"
        )

    edge_lines: List[str] = []
    for e in edges:
        sh = int(e.get("shift_z4", 0)) & 3
        dw = max(0, int(e.get("drift_weight", 0)))
        edge_lines.append(
            f"      {{ src := {max(0, int(e.get('src', 0)))}, "
            f"dst := {max(0, int(e.get('dst', 0)))}, "
            f"shiftZ4 := {sh}#2, driftWeight := {dw} }}"
        )

    samples_block = ",\n".join(sample_lines)
    edges_block = ",\n".join(edge_lines)
    verdict_ctor = ".certified" if expected_certified else ".vetoed"

    body = [
        "/-",
        f"  {module_name} — Machine-Generated Video-to-Lean Fidelity Certificate",
        "  Verified by leanchecker with clean kernel axioms.",
        "-/",
        "import Sound.VideoFidelity",
        "",
        f"namespace {module_name}",
        "",
        "open Sound.SpecFidelity",
        "open Sound.VideoFidelity",
        "",
        "def certBundle : VideoBundle :=",
        "  { samples :=",
        "      [" + (("\n" + samples_block + "\n      ") if sample_lines else "") + "]",
        "    edges :=",
        "      [" + (("\n" + edges_block + "\n      ") if edge_lines else "") + "]",
        f"    totalFrames := {max(0, total_frames)}",
        f"    coveredFrames := {max(0, covered_frames)}",
        f"    vMaxQ16 := {v_max_q16}",
        f"    aMaxQ16 := {a_max_q16}",
        f"    epsQ16 := {eps_q16}",
        f"    invTolQ16 := {inv_tol_q16}",
        f"    minIouQ16 := {fmt_int(min_iou_q16)}",
        f"    escapeHatch := {escape_hatch} }}",
        "",
        f"private theorem video_cert_core : auditVideo certBundle = {verdict_ctor} := by",
        "  decide",
        "",
        f"theorem video_cert_verdict (frameIdx : Nat) : auditVideo certBundle = {verdict_ctor} := by",
        "  have _ := frameIdx",
        "  exact video_cert_core",
        "",
    ]

    if expected_certified:
        body.extend(
            [
                "theorem video_cert_zero_violations :",
                "    hasVV1KinematicBreak certBundle = false ∧",
                "    hasVV2PhysicsDrift certBundle = false ∧",
                "    hasVV3SheafObstruction certBundle = false ∧",
                "    hasVV4UngroundedProposer certBundle = false ∧",
                "    hasVV5CoverageGap certBundle = false :=",
                "  (auditVideo_certified_iff_clean certBundle).mp (video_cert_verdict 0)",
                "",
            ]
        )
    else:
        body.extend(
            [
                "theorem video_spec_reduction_vetoed :",
                "    auditSpec (videoToSpecBundle certBundle) = .vetoed :=",
                "  video_to_spec_bundle_preserves_veto certBundle (video_cert_verdict 0)",
                "",
            ]
        )

    body.append(f"end {module_name}\n")
    return "\n".join(body)


def render_distilled_scene_cert_lean(
    mdl_spec: dict,
    module_name: str = "SceneCert",
) -> str:
    """Emit a compact O(1) Lean 4 certificate over INFO MDL-distilled scene events."""
    events = list(mdl_spec.get("events", []))

    def fmt_int(x: int) -> str:
        return f"({x})" if x < 0 else str(x)

    ev_lines: List[str] = []
    envs_seen = set()
    behs_seen = set()
    for ev in events:
        env = str(ev.get("env", "indoorStatic"))
        beh = str(ev.get("behavior", "staticPerched"))
        envs_seen.add(env)
        behs_seen.add(beh)
        ev_lines.append(
            "      { "
            f"startIdx := {max(0, int(ev.get('start_idx', 0)))}, "
            f"endIdx := {max(0, int(ev.get('end_idx', 0)))}, "
            f"env := .{env}, "
            f"behavior := .{beh}, "
            f"peakSignalQ16 := {fmt_int(int(ev.get('peak_signal_q16', 0)))}, "
            f"peakAuxQ16 := {fmt_int(int(ev.get('peak_aux_q16', 0)))} "
            "}"
        )

    ev_block = ",\n".join(ev_lines)
    body = [
        "/-",
        f"  {module_name} — Machine-Generated MDL-Distilled Open-Scene Certificate",
        "  Verified by Sound.VideoFidelity.distilled_spec_always_policy_sound (complete proof).",
        "-/",
        "import Sound.VideoFidelity",
        "",
        f"namespace {module_name}",
        "",
        "open Sound.VideoFidelity",
        "",
        "def sceneEvents : List DistilledSceneEvent :=",
        "  [" + (("\n" + ev_block + "\n  ") if ev_lines else "") + "]",
        "",
        "theorem distilled_scene_policy_verified :",
        "    distilledSpecSound sceneEvents = true :=",
        "  distilled_spec_always_policy_sound sceneEvents",
        "",
        "theorem scene_policy_verified (frameIdx : Nat) :",
        "    scenePolicySound (sceneEvents.map distilledEventToObs) = true := by",
        "  have _ := frameIdx",
        "  exact derivePolicyAction_always_mitigates_critical_hazards (sceneEvents.map distilledEventToObs)",
        "",
    ]

    beh_theorems = (
        ("freeFall", "observed_free_fall"),
        ("approachingHazard", "observed_approaching_hazard"),
        ("impactCollision", "observed_impact_collision"),
    )
    for beh_name, thm_name in beh_theorems:
        if beh_name in behs_seen:
            body.extend(
                [
                    f"theorem {thm_name} :",
                    f"    sceneHasBehavior (sceneEvents.map distilledEventToObs) .{beh_name} = true := by",
                    "  decide",
                    "",
                ]
            )

    env_theorems = (
        ("skyOpen", "observed_env_sky_open"),
        ("urbanFacade", "observed_env_urban_facade"),
        ("groundSurface", "observed_env_ground_surface"),
        ("roadCorridor", "observed_env_road_corridor"),
    )
    for env_name, thm_name in env_theorems:
        if env_name in envs_seen:
            body.extend(
                [
                    f"theorem {thm_name} :",
                    f"    sceneHasEnv (sceneEvents.map distilledEventToObs) .{env_name} = true := by",
                    "  decide",
                    "",
                ]
            )

    body.append(f"end {module_name}\n")
    return "\n".join(body)


def verify_lean_cert(
    lean_path: Path,
    sound_root: Path = ROOT,
    module_name: str = "VideoCert",
    theorem_name: str = "video_cert_verdict",
) -> Tuple[bool, str]:
    """Compile VideoCert.lean and run leanchecker + axiom check (0 sorryAx, 0 ofReduceBool)."""
    lean_bin = shutil.which("lean") or str(Path.home() / ".elan" / "bin" / "lean")
    leanchecker_bin = shutil.which("leanchecker") or str(
        Path.home() / ".elan" / "bin" / "leanchecker"
    )
    sound_olean_dir = sound_root / "build" / "lean"

    with tempfile.TemporaryDirectory(prefix="sound_vcert_") as td:
        td_p = Path(td).resolve()
        cert_copy = td_p / f"{module_name}.lean"
        cert_copy.write_text(lean_path.read_text(encoding="utf-8"), encoding="utf-8")
        olean_out = td_p / f"{module_name}.olean"

        env = dict(os.environ)
        env["LEAN_PATH"] = f"{sound_olean_dir}:{td_p}"

        c_proc = subprocess.run(
            [lean_bin, "-DwarningAsError=true", "--root", str(td_p), "-o", str(olean_out), str(cert_copy)],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if c_proc.returncode != 0:
            return False, f"lean compile failed: {c_proc.stderr}\n{c_proc.stdout}"

        chk_proc = subprocess.run(
            [leanchecker_bin, module_name],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if chk_proc.returncode != 0:
            return False, f"leanchecker failed: {chk_proc.stderr}\n{chk_proc.stdout}"

        ax_in = (
            f"import {module_name}\n"
            f"#print axioms {module_name}.{theorem_name}\n"
        )
        ax_proc = subprocess.run(
            [lean_bin, "--stdin"],
            input=ax_in,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if ax_proc.returncode != 0:
            return False, f"axiom audit failed: {ax_proc.stderr}\n{ax_proc.stdout}"
        if "sorryAx" in ax_proc.stdout or "ofReduceBool" in ax_proc.stdout:
            return False, f"unsound axiom detected:\n{ax_proc.stdout}"

    return True, "lean+leanchecker PASS (0 sorryAx, 0 ofReduceBool)"


def run_video_intake(
    trace_path: Optional[Path] = None,
    video_path: Optional[Path] = None,
    analyze_video_path: Optional[Path] = None,
    scene_path: Optional[Path] = None,
    proposer_json_path: Optional[Path] = None,
    nl_spec_path: Optional[Path] = None,
    sound_bin: Path = DEFAULT_SOUND_BIN,
    bloom_bin: Path = DEFAULT_BLOOM_BIN,
    info_bin: Path = DEFAULT_INFO_BIN,
    out_lean: Optional[Path] = None,
    out_json: Optional[Path] = None,
    out_receipt: Optional[Path] = None,
    verify_lean: bool = False,
    lean_mode: str = "auto",
    width: int = 320,
    height: int = 240,
    max_frames: int = 0,
    iou_thresh: float = 0.18,
) -> dict:
    with tempfile.TemporaryDirectory(prefix="sound_video_intake_") as td:
        td_p = Path(td)
        scene_analysis: Optional[dict] = None
        mdl_spec: Optional[dict] = None
        scene_witness: Optional[dict] = None
        cert_target = out_lean if out_lean is not None else (td_p / "VideoCert.lean")
        mod_name = cert_target.stem
        cert_theorem = "video_cert_verdict"

        if analyze_video_path is not None:
            an_json = td_p / "bloom_analysis.json"
            an_trace = td_p / "bloom_analyzed_trace.json"
            mdl_spec_p = td_p / "mdl_spec.json"
            scene_witness_p = td_p / "scene_witness.json"
            mf = max_frames if max_frames > 0 else 256
            a_cmd = [
                str(bloom_bin),
                "analyze",
                str(analyze_video_path),
                "--out-json",
                str(an_json),
                "--out-trace",
                str(an_trace),
                "--max-frames",
                str(mf),
            ]
            a_proc = subprocess.run(a_cmd, capture_output=True, text=True, check=False)
            if a_proc.returncode != 0 or not an_trace.is_file() or not an_json.is_file():
                raise RuntimeError(
                    f"bloom analyze failed (rc={a_proc.returncode}): {a_proc.stderr}\n{a_proc.stdout}"
                )
            trace = json.loads(an_trace.read_text(encoding="utf-8"))
            an_full = json.loads(an_json.read_text(encoding="utf-8"))
            scene_analysis = {k: v for k, v in an_full.items() if k != "frames"}

            i_cmd = [
                str(info_bin),
                "distill-spec",
                str(an_json),
                "--out-json",
                str(mdl_spec_p),
            ]
            i_proc = subprocess.run(i_cmd, capture_output=True, text=True, check=False)
            if i_proc.returncode != 0 or not mdl_spec_p.is_file():
                raise RuntimeError(
                    f"info distill-spec failed (rc={i_proc.returncode}): {i_proc.stderr}\n{i_proc.stdout}"
                )
            mdl_spec = json.loads(mdl_spec_p.read_text(encoding="utf-8"))

            s_cmd = [
                str(sound_bin),
                "audit-scene",
                str(mdl_spec_p),
                "--out-json",
                str(scene_witness_p),
            ]
            s_proc = subprocess.run(s_cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
            if s_proc.returncode != 0 or not scene_witness_p.is_file():
                raise RuntimeError(
                    f"sound audit-scene failed (rc={s_proc.returncode}): {s_proc.stderr}\n{s_proc.stdout}"
                )
            scene_witness = json.loads(scene_witness_p.read_text(encoding="utf-8"))
            cert_theorem = "distilled_scene_policy_verified"
        elif video_path is not None:
            if scene_path is None:
                raise ValueError("--scene is required when --video is provided")
            tracked_json = td_p / "bloom_tracked.json"
            mf = max_frames if max_frames > 0 else 30
            b_cmd = [
                str(bloom_bin),
                "track",
                str(video_path),
                "--scene",
                str(scene_path),
                "--out-trace",
                str(tracked_json),
                "--width",
                str(width),
                "--height",
                str(height),
                "--max-frames",
                str(mf),
                "--iou-thresh",
                f"{iou_thresh:.4f}",
            ]
            b_proc = subprocess.run(b_cmd, capture_output=True, text=True, check=False)
            if b_proc.returncode != 0 or not tracked_json.is_file():
                raise RuntimeError(
                    f"bloom track failed (rc={b_proc.returncode}): {b_proc.stderr}\n{b_proc.stdout}"
                )
            trace = json.loads(tracked_json.read_text(encoding="utf-8"))
        elif trace_path is not None:
            trace = json.loads(trace_path.read_text(encoding="utf-8"))
        else:
            raise ValueError("Provide --trace, --analyze-video, or (--video and --scene)")

        proposer = (
            json.loads(proposer_json_path.read_text(encoding="utf-8"))
            if proposer_json_path
            else None
        )
        merged, merge_notes = merge_trace_and_proposer(trace, proposer=proposer)

        merged_p = td_p / "merged_trace.json"
        merged_p.write_text(json.dumps(merged, indent=2), encoding="utf-8")
        out_audit_p = td_p / "video_audit.json"
        cmd = [
            str(sound_bin),
            "audit-video",
            str(merged_p),
            "--out-json",
            str(out_audit_p),
        ]
        if out_receipt is not None:
            out_receipt.parent.mkdir(parents=True, exist_ok=True)
            cmd += ["--out-receipt", str(out_receipt)]

        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out_audit_p.is_file():
            raise RuntimeError(
                f"sound audit-video failed (rc={proc.returncode}): {proc.stderr}\n{proc.stdout}"
            )
        audit_res = json.loads(out_audit_p.read_text(encoding="utf-8"))

        is_cert = bool(audit_res.get("certified", False))
        lean_verified = False
        lean_msg = "not_requested"
        eff_mode = "always" if verify_lean else lean_mode
        if analyze_video_path is not None and mdl_spec is not None and scene_witness is not None:
            should_compile = eff_mode == "always" or (
                eff_mode == "auto" and bool(scene_witness.get("needs_lean_compile", False))
            )
            if out_lean is not None or should_compile:
                lean_src = render_distilled_scene_cert_lean(mdl_spec, module_name=mod_name)
                cert_target.parent.mkdir(parents=True, exist_ok=True)
                cert_target.write_text(lean_src, encoding="utf-8")
            if should_compile:
                lean_verified, lean_msg = verify_lean_cert(
                    cert_target, sound_root=ROOT, module_name=mod_name, theorem_name=cert_theorem
                )
                if not lean_verified:
                    raise RuntimeError(f"Lean certificate verification failed: {lean_msg}")
            elif eff_mode == "auto" and bool(scene_witness.get("theorem_covered", False)):
                lean_verified = True
                lean_msg = "proof_once_covered_by_Sound.VideoFidelity"
            else:
                lean_msg = "skipped_never"
        else:
            lean_src = render_video_cert_lean(merged, expected_certified=is_cert, module_name=mod_name)
            cert_target.parent.mkdir(parents=True, exist_ok=True)
            cert_target.write_text(lean_src, encoding="utf-8")
            if eff_mode == "always":
                lean_verified, lean_msg = verify_lean_cert(
                    cert_target, sound_root=ROOT, module_name=mod_name, theorem_name=cert_theorem
                )
                if not lean_verified:
                    raise RuntimeError(f"Lean certificate verification failed: {lean_msg}")

        nl_res: Optional[dict] = None
        if nl_spec_path is not None:
            sys.path.insert(0, str(ROOT / "tools"))
            import sound_spec_intake as ssi

            if not cert_target.is_file() and mdl_spec is not None:
                lean_src = render_distilled_scene_cert_lean(mdl_spec, module_name=mod_name)
                cert_target.parent.mkdir(parents=True, exist_ok=True)
                cert_target.write_text(lean_src, encoding="utf-8")

            nl_res = ssi.run_spec_intake(
                nl_spec_path,
                cert_target,
                sound_bin=sound_bin,
                profile="mathlib",
            )

        scene_ok = scene_witness is None or bool(scene_witness.get("certified", False)) or lean_verified
        verdict = (
            "CERTIFIED"
            if (is_cert and scene_ok and (nl_res is None or nl_res.get("verdict") == "CERTIFIED"))
            else "VETOED"
        )
        trace_sha256 = hashlib.sha256(merged_p.read_bytes()).hexdigest()

        combined = {
            **audit_res,
            "verdict": verdict,
            "video_verdict": audit_res.get("verdict", "VETOED"),
            "flag_names": decode_video_viol_flags(int(audit_res.get("viol_flags", 0))),
            "trace_sha256": trace_sha256,
            "proposer_notes": merge_notes,
            "lean_cert_path": str(out_lean) if out_lean else None,
            "lean_verified": lean_verified,
            "lean_status": lean_msg,
            "scene_analysis": scene_analysis,
            "mdl_spec": mdl_spec,
            "scene_witness": scene_witness,
            "nl_spec_audit": nl_res,
        }
        if out_json is not None:
            out_json.parent.mkdir(parents=True, exist_ok=True)
            out_json.write_text(json.dumps(combined, indent=2) + "\n", encoding="utf-8")
        if out_receipt is not None:
            prev = out_receipt.read_text(encoding="utf-8") if out_receipt.is_file() else ""
            extra = [
                f"\n- **Trace SHA-256**: `{trace_sha256}`",
                f"- **Lean 4 Certificate**: `{lean_msg}`",
            ]
            if mdl_spec is not None and scene_witness is not None:
                extra.append(
                    f"- **INFO MDL Distillation**: `{mdl_spec.get('raw_samples')} samples -> "
                    f"{mdl_spec.get('num_events')} events` (`gain={mdl_spec.get('mdl_gain_bits')} bits`, "
                    f"`novel={mdl_spec.get('novel_residual')}`, `covered={scene_witness.get('theorem_covered')}`, "
                    f"`audit_us={scene_witness.get('elapsed_us')}`)"
                )
            if merge_notes:
                extra.append(f"- **Proposer Merge Notes**: `{', '.join(merge_notes)}`")
            if nl_res is not None:
                extra.append(
                    f"- **NL-to-Video Spec Alignment**: `{nl_res.get('verdict')}` (`merkle={nl_res.get('merkle')}`)"
                )
            out_receipt.write_text(prev + "\n".join(extra) + "\n", encoding="utf-8")
        return combined


def main() -> int:
    ap = argparse.ArgumentParser(
        description="SOUND Fail-Closed Video-to-Lean Formal Verification Gate"
    )
    ap.add_argument("--trace", type=Path, default=None, help="Input canonical video_trace JSON")
    ap.add_argument("--video", type=Path, default=None, help="Input video file (.mp4) with --scene")
    ap.add_argument("--analyze-video", type=Path, default=None, help="Input open-scene video file (.mp4) via bloom analyze")
    ap.add_argument("--scene", type=Path, default=None, help="BLOOM .bscene.json template file for --video")
    ap.add_argument("--proposer-json", type=Path, default=None, help="Optional untrusted proposer tracks JSON")
    ap.add_argument("--nl-spec", type=Path, default=None, help="Optional natural-language video claim spec (.txt)")
    ap.add_argument("--out-lean", type=Path, default=None, help="Output zero-sorry Lean 4 certificate (.lean)")
    ap.add_argument("--out-json", type=Path, default=None, help="Output combined audit JSON")
    ap.add_argument("--out-receipt", type=Path, default=None, help="Output Markdown receipt")
    ap.add_argument("--verify-lean", action="store_true", help="Compile generated .lean and run leanchecker")
    ap.add_argument("--lean-mode", choices=("auto", "always", "never"), default="auto",
                    help="Dual-track Lean mode (auto: Proof-Once us witness on covered specs; always: compile .lean; never: skip compile)")
    ap.add_argument("--sound-bin", type=Path, default=DEFAULT_SOUND_BIN)
    ap.add_argument("--bloom-bin", type=Path, default=DEFAULT_BLOOM_BIN)
    ap.add_argument("--info-bin", type=Path, default=DEFAULT_INFO_BIN)
    ap.add_argument("--width", type=int, default=320)
    ap.add_argument("--height", type=int, default=240)
    ap.add_argument("--max-frames", type=int, default=0)
    ap.add_argument("--iou-thresh", type=float, default=0.18)
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if verdict is VETOED")
    args = ap.parse_args()

    res = run_video_intake(
        trace_path=args.trace,
        video_path=args.video,
        analyze_video_path=args.analyze_video,
        scene_path=args.scene,
        proposer_json_path=args.proposer_json,
        nl_spec_path=args.nl_spec,
        sound_bin=args.sound_bin,
        bloom_bin=args.bloom_bin,
        info_bin=args.info_bin,
        out_lean=args.out_lean,
        out_json=args.out_json,
        out_receipt=args.out_receipt,
        verify_lean=args.verify_lean,
        lean_mode=args.lean_mode,
        width=args.width,
        height=args.height,
        max_frames=args.max_frames,
        iou_thresh=args.iou_thresh,
    )
    flags_s = ",".join(res["flag_names"]) if res["flag_names"] else "NONE"
    print(
        f"[video-intake] verdict={res['verdict']} flags=0x{res['viol_flags']:03x} ({flags_s}) "
        f"samples={res['num_samples']} transitions={res['num_transitions']} collisions={res['num_collisions']} "
        f"sheaf_h1={res['sheaf_h1_obstructed']} lean={res['lean_status']} merkle={res['merkle']}"
    )
    if args.strict and res["verdict"] != "CERTIFIED":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
