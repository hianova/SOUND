#!/usr/bin/env python3
"""
End-to-end test suite for SOUND Pillar 7 Video-to-Lean Formal Verification (`Sound.VideoFidelity`).
Covers clean physics, legitimate B4_BOT occlusion, all 5 attack vectors (VV1-VV5),
Lean 4 certificate generation + leanchecker + Auditor scan, NL-to-Video spec alignment,
and live BLOOM Metal render -> MP4 -> GPU bloom track -> sound_video_intake round-trip.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


SOUND_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = SOUND_ROOT.parent
TOOLS_DIR = SOUND_ROOT / "tools"
SOUND_BIN = SOUND_ROOT / "build" / "sound"
BLOOM_BIN = WORKSPACE_ROOT / "BLOOM" / "build" / "bloom"
INFO_BIN = WORKSPACE_ROOT / "INFO" / "build" / "info"
INTAKE_SCRIPT = TOOLS_DIR / "sound_video_intake.py"

VIOL_KINEMATIC_BREAK = 1 << 0
VIOL_PHYSICS_CLIP_DRIFT = 1 << 1
VIOL_SHEAF_H1_DRIFT = 1 << 2
VIOL_UNGROUNDED_PROPOSER = 1 << 3
VIOL_COVERAGE_GAP = 1 << 4


def _clean_trace() -> dict:
    return {
        "seed": 778899,
        "total_frames": 4,
        "covered_frames": 4,
        "v_max_q16": 65536,
        "a_max_q16": 32768,
        "eps_q16": 4096,
        "inv_tol_q16": 4096,
        "min_iou_q16": 32768,
        "escape_hatch": False,
        "samples": [
            {
                "frame_idx": 0,
                "obj_id": 0,
                "template_id": 1,
                "pos_x": 0,
                "pos_y": 0,
                "pos_z": 0,
                "vel_x": 32768,
                "vel_y": 0,
                "vel_z": 0,
                "radius_q16": 16384,
                "iou_q16": 60000,
                "invariant_q16": 65536,
                "visible_b4": "TRUE",
            },
            {
                "frame_idx": 1,
                "obj_id": 0,
                "template_id": 1,
                "pos_x": 32768,
                "pos_y": 0,
                "pos_z": 0,
                "vel_x": 32768,
                "vel_y": 0,
                "vel_z": 0,
                "radius_q16": 16384,
                "iou_q16": 61000,
                "invariant_q16": 65536,
                "visible_b4": "TRUE",
            },
            {
                "frame_idx": 2,
                "obj_id": 0,
                "template_id": 1,
                "pos_x": 0,
                "pos_y": 0,
                "pos_z": 0,
                "vel_x": 0,
                "vel_y": 0,
                "vel_z": 0,
                "radius_q16": 16384,
                "iou_q16": 0,
                "invariant_q16": 65536,
                "visible_b4": "BOT",
            },
            {
                "frame_idx": 3,
                "obj_id": 0,
                "template_id": 1,
                "pos_x": 98304,
                "pos_y": 0,
                "pos_z": 0,
                "vel_x": 32768,
                "vel_y": 0,
                "vel_z": 0,
                "radius_q16": 16384,
                "iou_q16": 60500,
                "invariant_q16": 65536,
                "visible_b4": "TRUE",
            },
        ],
        "edges": [
            {"src": 1, "dst": 3, "shift_z4": 0, "drift_weight": 0},
            {"src": 3, "dst": 1, "shift_z4": 0, "drift_weight": 0},
        ],
    }


def _run_intake_cli(args: list[str], out_json: Path) -> tuple[int, str, str, dict | None]:
    cmd = [
        sys.executable,
        str(INTAKE_SCRIPT),
        "--sound-bin",
        str(SOUND_BIN),
        "--out-json",
        str(out_json),
        *args,
    ]
    proc = subprocess.run(cmd, cwd=str(SOUND_ROOT), capture_output=True, text=True, check=False)
    data = json.loads(out_json.read_text(encoding="utf-8")) if out_json.is_file() else None
    return proc.returncode, proc.stdout, proc.stderr, data


class VideoFidelityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not SOUND_BIN.is_file():
            raise RuntimeError(f"Missing SOUND binary at {SOUND_BIN}")

    def test_01_clean_occlusion_trace_certified_and_lean_verified(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_vid_ok_") as td:
            td_p = Path(td)
            trace_p = td_p / "clean.json"
            trace_p.write_text(json.dumps(_clean_trace()), encoding="utf-8")
            cert_p = td_p / "CleanVideoCert.lean"
            out_j = td_p / "audit.json"
            out_r = td_p / "receipt.md"

            rc, out, err, data = _run_intake_cli(
                [
                    "--trace",
                    str(trace_p),
                    "--out-lean",
                    str(cert_p),
                    "--out-receipt",
                    str(out_r),
                    "--verify-lean",
                    "--strict",
                ],
                out_j,
            )
            self.assertEqual(rc, 0, f"{out}\n{err}\n{data}")
            self.assertEqual(data["verdict"], "CERTIFIED", data)
            self.assertEqual(data["viol_flags"], 0, data)
            self.assertTrue(data["lean_verified"], data)
            cert_txt = cert_p.read_text(encoding="utf-8")
            self.assertIn("auditVideo certBundle = .certified", cert_txt)
            self.assertNotIn("sorry", cert_txt)
            self.assertNotIn("native_decide", cert_txt)

            auditor_bin = shutil.which("auditor") or str(Path.home() / ".local" / "bin" / "auditor")
            if Path(auditor_bin).is_file():
                scan_dir = td_p / "lean_pkg"
                scan_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cert_p, scan_dir / "CleanVideoCert.lean")
                ap = subprocess.run(
                    [auditor_bin, "scan", "-C", str(scan_dir), "--spec-only", "--strict"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(ap.returncode, 0, f"auditor spec scan failed: {ap.stdout}\n{ap.stderr}")

    def test_02_adversarial_vv1_to_vv5_and_untrusted_proposer_vetoed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_vid_adv_") as td:
            td_p = Path(td)

            # VV1 teleportation
            t1 = _clean_trace()
            t1["samples"][3]["pos_x"] = 655360
            p1 = td_p / "vv1.json"
            p1.write_text(json.dumps(t1), encoding="utf-8")
            rc1, _, _, d1 = _run_intake_cli(["--trace", str(p1), "--verify-lean", "--strict"], td_p / "a1.json")
            self.assertNotEqual(rc1, 0)
            self.assertEqual(d1["verdict"], "VETOED")
            self.assertTrue(d1["viol_flags"] & VIOL_KINEMATIC_BREAK, d1)

            # VV2 interpenetration collision
            t2 = _clean_trace()
            t2["samples"][2]["frame_idx"] = 0
            t2["samples"][2]["obj_id"] = 1
            t2["samples"][2]["visible_b4"] = "TRUE"
            t2["samples"][2]["pos_x"] = 4096
            t2["samples"][2]["iou_q16"] = 60000
            p2 = td_p / "vv2.json"
            p2.write_text(json.dumps(t2), encoding="utf-8")
            rc2, _, _, d2 = _run_intake_cli(["--trace", str(p2), "--strict"], td_p / "a2.json")
            self.assertNotEqual(rc2, 0)
            self.assertTrue(d2["viol_flags"] & VIOL_PHYSICS_CLIP_DRIFT, d2)
            self.assertGreater(d2["num_collisions"], 0)

            # VV3 cross-occlusion Z4 H^1 != 0 cycle
            t3 = _clean_trace()
            t3["edges"] = [
                {"src": 0, "dst": 1, "shift_z4": 1, "drift_weight": 0},
                {"src": 1, "dst": 2, "shift_z4": 1, "drift_weight": 0},
                {"src": 2, "dst": 0, "shift_z4": 0, "drift_weight": 0},
            ]
            p3 = td_p / "vv3.json"
            p3.write_text(json.dumps(t3), encoding="utf-8")
            rc3, _, _, d3 = _run_intake_cli(["--trace", str(p3), "--strict"], td_p / "a3.json")
            self.assertNotEqual(rc3, 0)
            self.assertTrue(d3["viol_flags"] & VIOL_SHEAF_H1_DRIFT, d3)
            self.assertEqual(d3["sheaf_h1_obstructed"], 1)

            # VV4 all-BOT blind video bypass must be vetoed
            t4 = _clean_trace()
            for s in t4["samples"]:
                s["visible_b4"] = "BOT"
            p4 = td_p / "vv4_all_bot.json"
            p4.write_text(json.dumps(t4), encoding="utf-8")
            rc4, _, _, d4 = _run_intake_cli(["--trace", str(p4), "--strict"], td_p / "a4.json")
            self.assertNotEqual(rc4, 0)
            self.assertTrue(d4["viol_flags"] & VIOL_UNGROUNDED_PROPOSER, d4)

            # VV4 untrusted JEPA proposer trying to assert ungrounded sample
            clean_p = td_p / "base_clean.json"
            clean_p.write_text(json.dumps(_clean_trace()), encoding="utf-8")
            bad_prop = td_p / "bad_prop.json"
            bad_prop.write_text(
                json.dumps(
                    {
                        "samples": [
                            {
                                "frame_idx": 2,
                                "obj_id": 0,
                                "pos_x": 65536,
                                "iou_q16": 64000,
                                "visible_b4": "TRUE",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            rc4p, _, _, d4p = _run_intake_cli(
                ["--trace", str(clean_p), "--proposer-json", str(bad_prop), "--strict"],
                td_p / "a4p.json",
            )
            self.assertNotEqual(rc4p, 0)
            self.assertTrue(d4p["viol_flags"] & VIOL_UNGROUNDED_PROPOSER, d4p)

            # VV5 coverage gap (spliced frame removal)
            t5 = _clean_trace()
            t5["covered_frames"] = 3
            p5 = td_p / "vv5.json"
            p5.write_text(json.dumps(t5), encoding="utf-8")
            rc5, _, _, d5 = _run_intake_cli(["--trace", str(p5), "--strict"], td_p / "a5.json")
            self.assertNotEqual(rc5, 0)
            self.assertTrue(d5["viol_flags"] & VIOL_COVERAGE_GAP, d5)

    def test_03_nl_to_video_alignment_and_live_bloom_mp4_roundtrip(self) -> None:
        if not BLOOM_BIN.is_file():
            self.skipTest(f"BLOOM CLI not built at {BLOOM_BIN}")

        with tempfile.TemporaryDirectory(prefix="sound_vid_live_") as td:
            td_p = Path(td)
            scene_p = td_p / "moving_cube.bscene.json"
            scene_p.write_text(
                json.dumps(
                    {
                        "schema": "bloom.bscene/v1",
                        "viewport": {"width": 320, "height": 240, "frames": 8, "fps": 30},
                        "environment": {"clear_rgba": [0.01, 0.02, 0.03, 1.0], "exposure": 1.15},
                        "camera": {
                            "target": [0.0, 0.0, 0.0],
                            "yaw_deg": 0.0,
                            "pitch_deg": 8.0,
                            "dist": 4.2,
                            "focal": 1.8,
                        },
                        "lights": [
                            {
                                "kind": "dir",
                                "pos_or_dir": [0.4, 0.7, -0.5],
                                "rgba": "#FFFFFFFF",
                                "intensity": 2.4,
                            }
                        ],
                        "materials": [
                            {
                                "id": "bright_box",
                                "base_rgba": "#E8F0FFFF",
                                "emissive_rgba": "#203050FF",
                                "metallic": 0.2,
                                "roughness": 0.35,
                                "ao": 1.0,
                            }
                        ],
                        "assets": [
                            {
                                "id": "cube_tpl",
                                "kind": "box",
                                "size": [1.4, 1.4, 1.4],
                                "material": "bright_box",
                            }
                        ],
                        "objects": [
                            {
                                "id": "mover",
                                "asset": "cube_tpl",
                                "pos": [-0.5, 0.0, 0.0],
                                "rot_deg": [0.0, 12.0, 0.0],
                            }
                        ],
                        "animations": [
                            {
                                "target": "mover",
                                "channel": "pos_x",
                                "t_start": 0.0,
                                "t_end": 0.24,
                                "v_start": -0.5,
                                "v_end": 0.5,
                                "easing": "linear",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            mp4_p = td_p / "mover.mp4"
            r_proc = subprocess.run(
                [
                    str(BLOOM_BIN),
                    "render",
                    str(scene_p),
                    "--width",
                    "320",
                    "--height",
                    "240",
                    "--frames",
                    "8",
                    "--fps",
                    "30",
                    "--out-mp4",
                    str(mp4_p),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(r_proc.returncode, 0, f"bloom render failed: {r_proc.stdout}\n{r_proc.stderr}")

            nl_p = td_p / "video_spec.txt"
            nl_p.write_text(
                "For every frame in the video, the tracked object remains formally certified.\n",
                encoding="utf-8",
            )
            cert_p = td_p / "LiveVideoCert.lean"
            audit_p = td_p / "live_audit.json"
            rec_p = td_p / "live_receipt.md"

            rc, out, err, data = _run_intake_cli(
                [
                    "--video",
                    str(mp4_p),
                    "--scene",
                    str(scene_p),
                    "--bloom-bin",
                    str(BLOOM_BIN),
                    "--width",
                    "320",
                    "--height",
                    "240",
                    "--max-frames",
                    "8",
                    "--nl-spec",
                    str(nl_p),
                    "--out-lean",
                    str(cert_p),
                    "--out-receipt",
                    str(rec_p),
                    "--verify-lean",
                    "--strict",
                ],
                audit_p,
            )
            self.assertEqual(rc, 0, f"live round-trip failed: {out}\n{err}\n{data}")
            self.assertEqual(data["verdict"], "CERTIFIED", data)
            self.assertEqual(data["viol_flags"], 0, data)
            self.assertEqual(data["num_samples"], 8, data)
            self.assertGreater(data["num_transitions"], 0, data)
            self.assertTrue(data["lean_verified"], data)
            self.assertEqual(data["nl_spec_audit"]["verdict"], "CERTIFIED", data)

            # Tamper the tracked MP4 trace by injecting a frame teleport and verify fail-closed VETOED
            tr_p = td_p / "live_tracked.json"
            bt_proc = subprocess.run(
                [
                    str(BLOOM_BIN),
                    "track",
                    str(mp4_p),
                    "--scene",
                    str(scene_p),
                    "--width",
                    "320",
                    "--height",
                    "240",
                    "--max-frames",
                    "8",
                    "--out-trace",
                    str(tr_p),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(bt_proc.returncode, 0, bt_proc.stderr)
            tampered = json.loads(tr_p.read_text(encoding="utf-8"))
            tampered["samples"][4]["pos_x"] += 900000
            tr_tampered_p = td_p / "live_tampered.json"
            tr_tampered_p.write_text(json.dumps(tampered), encoding="utf-8")
            rc_t, _, _, d_t = _run_intake_cli(
                ["--trace", str(tr_tampered_p), "--verify-lean", "--strict"],
                td_p / "live_tampered_audit.json",
            )
            self.assertNotEqual(rc_t, 0)
            self.assertEqual(d_t["verdict"], "VETOED", d_t)
            self.assertTrue(d_t["viol_flags"] & VIOL_KINEMATIC_BREAK, d_t)

    def test_04_real_kermit_open_scene_video_to_lean(self) -> None:
        if not BLOOM_BIN.is_file():
            self.skipTest(f"BLOOM CLI not built at {BLOOM_BIN}")
        kermit_mp4 = WORKSPACE_ROOT.parent / "Kermit Falling Off The Roof (UNEDITED CLIP).mp4"
        if not kermit_mp4.is_file():
            self.skipTest(f"External test clip absent: {kermit_mp4}")

        with tempfile.TemporaryDirectory(prefix="sound_vid_kermit_") as td:
            td_p = Path(td)
            cert_p = td_p / "KermitSceneCert.lean"
            audit_p = td_p / "kermit_audit.json"
            rec_p = td_p / "kermit_receipt.md"

            rc, out, err, data = _run_intake_cli(
                [
                    "--analyze-video",
                    str(kermit_mp4),
                    "--bloom-bin",
                    str(BLOOM_BIN),
                    "--out-lean",
                    str(cert_p),
                    "--out-receipt",
                    str(rec_p),
                    "--verify-lean",
                    "--strict",
                ],
                audit_p,
            )
            self.assertEqual(rc, 0, f"Kermit open-scene analyze failed: {out}\n{err}\n{data}")
            self.assertEqual(data["verdict"], "CERTIFIED", data)
            self.assertTrue(data["lean_verified"], data)
            sa = data["scene_analysis"]
            self.assertIsNotNone(sa, data)
            self.assertLess(sa["elapsed_ms"], 3700.0, sa)
            for req_env in ("skyOpen", "urbanFacade", "groundSurface"):
                self.assertIn(req_env, sa["environments_seen"], sa)
            for req_beh in ("freeFall", "impactCollision", "restOnGround"):
                self.assertIn(req_beh, sa["behaviors_seen"], sa)
            for req_pol in ("clearDropZone", "detourAvoidHazard"):
                self.assertIn(req_pol, sa["policies_emitted"], sa)

            cert_txt = cert_p.read_text(encoding="utf-8")
            self.assertIn("scene_policy_verified", cert_txt)
            self.assertIn("observed_free_fall", cert_txt)
            self.assertIn("observed_impact_collision", cert_txt)
            self.assertNotIn("sorry", cert_txt)
            self.assertNotIn("native_decide", cert_txt)

            auditor_bin = shutil.which("auditor") or str(Path.home() / ".local" / "bin" / "auditor")
            if Path(auditor_bin).is_file():
                scan_dir = td_p / "lean_pkg"
                scan_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(cert_p, scan_dir / "KermitSceneCert.lean")
                ap = subprocess.run(
                    [auditor_bin, "scan", "-C", str(scan_dir), "--spec-only", "--strict"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(ap.returncode, 0, f"auditor scan failed: {ap.stdout}\n{ap.stderr}")

    def test_05_road_hazard_detour_and_calm_scene_generalization(self) -> None:
        if not BLOOM_BIN.is_file() or not shutil.which("ffmpeg"):
            self.skipTest("Requires BLOOM CLI and ffmpeg")

        def write_raw_mp4(out_mp4: Path, frames_rgb: list[bytes], w: int = 160, h: int = 120) -> None:
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{w}x{h}", "-r", "30", "-i", "-",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out_mp4),
            ]
            proc = subprocess.run(cmd, input=b"".join(frames_rgb), capture_output=True, check=False)
            self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", errors="ignore"))

        w, h = 160, 120
        with tempfile.TemporaryDirectory(prefix="sound_vid_gen_") as td:
            td_p = Path(td)

            # A) Road approaching hazard -> crash stop -> must recommend detourAvoidHazard
            road_frames: list[bytes] = []
            for fi in range(36):
                row_buf = bytearray(w * h * 3)
                # Static road corridor: dim upper band, brighter asphalt below
                for y in range(h):
                    base = (55, 58, 64) if y < h // 2 else (130, 134, 140)
                    for x in range(w):
                        p = (y * w + x) * 3
                        row_buf[p] = base[0]
                        row_buf[p + 1] = base[1]
                        row_buf[p + 2] = base[2]
                # Rapidly looming bright-red vehicle hazard over frames 0..23, then stopped crash 24..35
                half = 6 + (fi * 2 if fi < 22 else 44)
                cx, cy = w // 2, h // 2 + 8
                for y in range(max(0, cy - half), min(h, cy + half)):
                    for x in range(max(0, cx - half), min(w, cx + half)):
                        p = (y * w + x) * 3
                        row_buf[p] = 225
                        row_buf[p + 1] = 45
                        row_buf[p + 2] = 45
                road_frames.append(bytes(row_buf))

            road_mp4 = td_p / "road_hazard.mp4"
            write_raw_mp4(road_mp4, road_frames, w, h)
            rc_r, out_r, err_r, d_r = _run_intake_cli(
                [
                    "--analyze-video", str(road_mp4),
                    "--bloom-bin", str(BLOOM_BIN),
                    "--out-lean", str(td_p / "RoadCert.lean"),
                    "--verify-lean",
                    "--strict",
                ],
                td_p / "road_audit.json",
            )
            self.assertEqual(rc_r, 0, f"road analyze failed: {out_r}\n{err_r}\n{d_r}")
            self.assertEqual(d_r["verdict"], "CERTIFIED", d_r)
            self.assertTrue(d_r["lean_verified"], d_r)
            sa_r = d_r["scene_analysis"]
            self.assertIn("approachingHazard", sa_r["behaviors_seen"], sa_r)
            self.assertIn("detourAvoidHazard", sa_r["policies_emitted"], sa_r)

            # B) Calm static indoor scene -> zero critical hazard alerts
            calm_frames: list[bytes] = []
            calm_img = bytearray(w * h * 3)
            for y in range(h):
                for x in range(w):
                    p = (y * w + x) * 3
                    calm_img[p] = 85
                    calm_img[p + 1] = 90
                    calm_img[p + 2] = 95
            for y in range(44, 76):
                for x in range(64, 96):
                    p = (y * w + x) * 3
                    calm_img[p] = 160
                    calm_img[p + 1] = 120
                    calm_img[p + 2] = 90
            calm_frames = [bytes(calm_img) for _ in range(18)]
            calm_mp4 = td_p / "calm.mp4"
            write_raw_mp4(calm_mp4, calm_frames, w, h)
            rc_c, out_c, err_c, d_c = _run_intake_cli(
                [
                    "--analyze-video", str(calm_mp4),
                    "--bloom-bin", str(BLOOM_BIN),
                    "--out-lean", str(td_p / "CalmCert.lean"),
                    "--verify-lean",
                    "--strict",
                ],
                td_p / "calm_audit.json",
            )
            self.assertEqual(rc_c, 0, f"calm analyze failed: {out_c}\n{err_c}\n{d_c}")
            self.assertEqual(d_c["verdict"], "CERTIFIED", d_c)
            self.assertTrue(d_c["lean_verified"], d_c)
            sa_c = d_c["scene_analysis"]
            self.assertEqual(sa_c["recommended_action"], "proceed", sa_c)

    def test_06_dual_track_mdl_proof_once_and_novel_escalation(self) -> None:
        if not BLOOM_BIN.is_file() or not INFO_BIN.is_file():
            self.skipTest("Requires BLOOM and INFO CLIs")
        kermit_mp4 = WORKSPACE_ROOT.parent / "Kermit Falling Off The Roof (UNEDITED CLIP).mp4"
        if not kermit_mp4.is_file():
            self.skipTest(f"External test clip absent: {kermit_mp4}")

        with tempfile.TemporaryDirectory(prefix="sound_vid_dual_") as td:
            td_p = Path(td)
            t0 = time.monotonic()
            rc, out, err, data = _run_intake_cli(
                [
                    "--analyze-video", str(kermit_mp4),
                    "--bloom-bin", str(BLOOM_BIN),
                    "--info-bin", str(INFO_BIN),
                    "--lean-mode", "auto",
                    "--out-lean", str(td_p / "FastSceneCert.lean"),
                    "--out-receipt", str(td_p / "fast_receipt.md"),
                    "--strict",
                ],
                td_p / "fast_audit.json",
            )
            dt_ms = (time.monotonic() - t0) * 1000.0
            self.assertEqual(rc, 0, f"dual-track auto failed: {out}\n{err}\n{data}")
            self.assertEqual(data["verdict"], "CERTIFIED", data)
            self.assertTrue(data["lean_verified"], data)
            self.assertEqual(data["lean_status"], "proof_once_covered_by_Sound.VideoFidelity", data)
            self.assertLess(dt_ms, 1500.0, f"Fast path too slow: {dt_ms:.1f} ms")

            ms = data["mdl_spec"]
            sw = data["scene_witness"]
            self.assertIsNotNone(ms, data)
            self.assertIsNotNone(sw, data)
            self.assertLess(ms["num_events"], ms["raw_samples"], ms)
            self.assertGreater(ms["mdl_gain_bits"], 0.0, ms)
            self.assertTrue(sw["theorem_covered"], sw)
            self.assertFalse(sw["needs_lean_compile"], sw)
            self.assertEqual(sw["recommended_action"], "detourAvoidHazard", sw)

            cert_txt = (td_p / "FastSceneCert.lean").read_text(encoding="utf-8")
            self.assertIn("DistilledSceneEvent", cert_txt)
            self.assertIn("distilled_spec_always_policy_sound", cert_txt)

            # Novel MDL residual must escalate needs_lean_compile=True in sound audit-scene
            novel_p = td_p / "novel_spec.json"
            novel_sw_p = td_p / "novel_witness.json"
            novel_spec = dict(ms)
            novel_spec["novel_residual"] = True
            novel_p.write_text(json.dumps(novel_spec), encoding="utf-8")
            sp = subprocess.run(
                [str(SOUND_BIN), "audit-scene", str(novel_p), "--out-json", str(novel_sw_p)],
                cwd=str(SOUND_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(sp.returncode, 0, sp.stderr)
            nsw = json.loads(novel_sw_p.read_text(encoding="utf-8"))
            self.assertFalse(nsw["theorem_covered"], nsw)
            self.assertTrue(nsw["needs_lean_compile"], nsw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
