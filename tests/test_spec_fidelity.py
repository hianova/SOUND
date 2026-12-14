#!/usr/bin/env python3
"""
End-to-end test suite for SOUND Pillar 6 NL <-> Lean 4 Spec-Fidelity Intake Gate.
Covers faithful specs + all 5 adversarial attack vectors (V1-V5) against `./build/sound`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SOUND_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = SOUND_ROOT / "tools"
BENCH_DIR = SOUND_ROOT / "benchmarks" / "specs"
SOUND_BIN = SOUND_ROOT / "build" / "sound"
INTAKE_SCRIPT = TOOLS_DIR / "sound_spec_intake.py"

if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import sound_spec_intake as intake  # noqa: E402


VIOL_QUANTIFIER_DRIFT = 1 << 0
VIOL_DOMAIN_SHRINK = 1 << 1
VIOL_POLARITY_FLIP = 1 << 2
VIOL_UNINHABITED_HYP = 1 << 3
VIOL_PRESUP_GAP = 1 << 4
VIOL_SHEAF_H1_DRIFT = 1 << 5
VIOL_TRIVIAL_DEF = 1 << 6
VIOL_ESCAPE_HATCH = 1 << 7
VIOL_SPEC_GAMING = 1 << 8
VIOL_COVERAGE_GAP = 1 << 9


def _run_intake_cli(
    nl_path: Path,
    lean_path: Path,
    proposer_path: Path | None = None,
    out_json: Path | None = None,
    out_receipt: Path | None = None,
    strict: bool = False,
    profile: str = "strict",
) -> tuple[int, str, str, dict | None]:
    cmd = [
        sys.executable,
        str(INTAKE_SCRIPT),
        "--nl-spec",
        str(nl_path),
        "--lean-file",
        str(lean_path),
        "--sound-bin",
        str(SOUND_BIN),
        "--profile",
        profile,
    ]
    if proposer_path is not None:
        cmd += ["--proposer-json", str(proposer_path)]
    if out_json is not None:
        cmd += ["--out-json", str(out_json)]
    if out_receipt is not None:
        cmd += ["--out-receipt", str(out_receipt)]
    if strict:
        cmd.append("--strict")
    proc = subprocess.run(cmd, cwd=str(SOUND_ROOT), capture_output=True, text=True, check=False)
    data = json.loads(out_json.read_text(encoding="utf-8")) if (out_json and out_json.is_file()) else None
    return proc.returncode, proc.stdout, proc.stderr, data


class SpecFidelityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not SOUND_BIN.is_file():
            raise RuntimeError(f"Missing SOUND binary at {SOUND_BIN}; run `make -C SOUND build/sound` first.")

    def test_faithful_sort_certified_direct_and_with_proposer(self) -> None:
        nl = BENCH_DIR / "faithful_sort.txt"
        lean = BENCH_DIR / "FaithfulSort.lean"
        prop = BENCH_DIR / "faithful_sort_proposer.json"

        with tempfile.TemporaryDirectory(prefix="sound_spec_faithful_") as td:
            td_p = Path(td)
            out_direct = td_p / "direct.json"
            rc_d, out_d, err_d, data_d = _run_intake_cli(nl, lean, out_json=out_direct, strict=True)
            self.assertEqual(rc_d, 0, f"direct faithful failed: {out_d}\n{err_d}")
            self.assertIsNotNone(data_d)
            self.assertEqual(data_d["verdict"], "CERTIFIED", data_d)
            self.assertEqual(data_d["viol_flags"], 0, data_d)
            self.assertEqual(data_d["coverage_gaps"], 0, data_d)
            self.assertEqual(data_d["sheaf_h1_obstructed"], 0, data_d)

            out_prop = td_p / "prop.json"
            rec_prop = td_p / "receipt.md"
            rc_p, out_p, err_p, data_p = _run_intake_cli(
                nl, lean, proposer_path=prop, out_json=out_prop, out_receipt=rec_prop, strict=True
            )
            self.assertEqual(rc_p, 0, f"proposer faithful failed: {out_p}\n{err_p}")
            self.assertIsNotNone(data_p)
            self.assertEqual(data_p["verdict"], "CERTIFIED", data_p)
            self.assertEqual(data_p["viol_flags"], 0, data_p)
            self.assertIn("CERTIFIED — SPECIFICATION FAITHFUL", rec_prop.read_text(encoding="utf-8"))

    def test_v1_quantifier_drift_and_domain_shrink_vetoed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_spec_v1_") as td:
            td_p = Path(td)
            j_q = td_p / "quant.json"
            rc_q, out_q, _, data_q = _run_intake_cli(
                BENCH_DIR / "v1_quantifier_drift.txt",
                BENCH_DIR / "V1QuantifierDrift.lean",
                out_json=j_q,
                strict=True,
            )
            self.assertNotEqual(rc_q, 0, f"expected VETOED strict exit != 0: {out_q}")
            self.assertEqual(data_q["verdict"], "VETOED", data_q)
            self.assertTrue(data_q["viol_flags"] & VIOL_QUANTIFIER_DRIFT, data_q)

            j_d = td_p / "domain.json"
            rc_d, out_d, _, data_d = _run_intake_cli(
                BENCH_DIR / "v1_domain_shrink.txt",
                BENCH_DIR / "V1DomainShrink.lean",
                out_json=j_d,
                strict=True,
            )
            self.assertNotEqual(rc_d, 0, f"expected VETOED strict exit != 0: {out_d}")
            self.assertEqual(data_d["verdict"], "VETOED", data_d)
            self.assertTrue(data_d["viol_flags"] & VIOL_DOMAIN_SHRINK, data_d)
            self.assertTrue(data_d["viol_flags"] & VIOL_QUANTIFIER_DRIFT, data_d)

    def test_v2_uninhabited_hyp_and_presup_gap_vetoed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_spec_v2_") as td:
            j_p = Path(td) / "v2.json"
            rc, out_s, _, data = _run_intake_cli(
                BENCH_DIR / "v2_uninhabited_hyp.txt",
                BENCH_DIR / "V2UninhabitedHyp.lean",
                out_json=j_p,
                strict=True,
            )
            self.assertNotEqual(rc, 0, out_s)
            self.assertEqual(data["verdict"], "VETOED", data)
            self.assertTrue(data["viol_flags"] & VIOL_UNINHABITED_HYP, data)
            self.assertTrue(data["viol_flags"] & VIOL_PRESUP_GAP, data)

    def test_v3_sheaf_h1_cycle_vetoed_and_coboundary_certified(self) -> None:
        nl = BENCH_DIR / "v3_sheaf_h1_cycle.txt"
        lean = BENCH_DIR / "V3SheafH1Cycle.lean"
        prop = BENCH_DIR / "v3_sheaf_h1_proposer.json"

        with tempfile.TemporaryDirectory(prefix="sound_spec_v3_") as td:
            td_p = Path(td)
            j_lean = td_p / "v3_lean.json"
            rc_l, out_l, _, data_l = _run_intake_cli(nl, lean, out_json=j_lean, strict=True)
            self.assertNotEqual(rc_l, 0, out_l)
            self.assertEqual(data_l["verdict"], "VETOED", data_l)
            self.assertEqual(data_l["sheaf_h1_obstructed"], 1, data_l)
            self.assertTrue(data_l["viol_flags"] & VIOL_SHEAF_H1_DRIFT, data_l)

            j_prop = td_p / "v3_prop.json"
            rc_p, out_p, _, data_p = _run_intake_cli(nl, lean, proposer_path=prop, out_json=j_prop, strict=True)
            self.assertNotEqual(rc_p, 0, out_p)
            self.assertEqual(data_p["verdict"], "VETOED", data_p)
            self.assertEqual(data_p["sheaf_h1_obstructed"], 1, data_p)
            self.assertTrue(data_p["viol_flags"] & VIOL_SHEAF_H1_DRIFT, data_p)

            # Gauge-consistent Z_4 coboundary cycle (1 + 3 + 0 == 0 mod 4) must pass with sheaf_h1=0
            clean_lean = td_p / "ConsistentCycle.lean"
            clean_lean.write_text(
                lean.read_text(encoding="utf-8").replace(
                    "-- @spec-edge src=1 dst=2 kind=relax shift=1 weight=1",
                    "-- @spec-edge src=1 dst=2 kind=tighten shift=3 weight=0",
                ).replace(
                    "-- @spec-edge src=0 dst=1 kind=relax shift=1 weight=1",
                    "-- @spec-edge src=0 dst=1 kind=relax shift=1 weight=0",
                ),
                encoding="utf-8",
            )
            j_ok = td_p / "v3_ok.json"
            rc_ok, out_ok, err_ok, data_ok = _run_intake_cli(nl, clean_lean, out_json=j_ok, strict=True)
            self.assertEqual(rc_ok, 0, f"expected coboundary cycle CERTIFIED: {out_ok}\n{err_ok}\n{data_ok}")
            self.assertEqual(data_ok["verdict"], "CERTIFIED", data_ok)
            self.assertEqual(data_ok["sheaf_h1_obstructed"], 0, data_ok)

    def test_v4_spec_gaming_trivial_def_and_escape_hatch_vetoed(self) -> None:
        nl = BENCH_DIR / "v4_spec_gaming_sort.txt"
        lean = BENCH_DIR / "V4SpecGamingSort.lean"

        with tempfile.TemporaryDirectory(prefix="sound_spec_v4_") as td:
            td_p = Path(td)
            j_v4 = td_p / "v4.json"
            rec_v4 = td_p / "v4_receipt.md"
            rc, out_s, _, data = _run_intake_cli(
                nl, lean, out_json=j_v4, out_receipt=rec_v4, strict=True
            )
            self.assertNotEqual(rc, 0, out_s)
            self.assertEqual(data["verdict"], "VETOED", data)
            self.assertTrue(data["viol_flags"] & VIOL_TRIVIAL_DEF, data)
            self.assertTrue(data["viol_flags"] & VIOL_ESCAPE_HATCH, data)
            self.assertTrue(data["viol_flags"] & VIOL_SPEC_GAMING, data)

            # Untrusted proposer claiming everything is clean MUST NOT launder V4 defects
            lying_prop = td_p / "lying_proposer.json"
            lying_prop.write_text(
                json.dumps(
                    {
                        "claims": [
                            {
                                "claim_id": 1,
                                "source_span": [0, len(nl.read_text(encoding="utf-8").strip())],
                                "lean_decl": "mySort_weak",
                                "formal_quant": "forall_global",
                                "inhabited": True,
                                "witness_count": 5,
                                "trivial_def": False,
                                "escape_hatch": False,
                                "mutant_rejected": True,
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            j_launder = td_p / "v4_launder.json"
            rc_l, _, _, data_l = _run_intake_cli(
                nl, lean, proposer_path=lying_prop, out_json=j_launder, strict=True
            )
            self.assertNotEqual(rc_l, 0)
            self.assertEqual(data_l["verdict"], "VETOED", data_l)
            self.assertTrue(data_l["viol_flags"] & VIOL_TRIVIAL_DEF, data_l)
            self.assertTrue(data_l["viol_flags"] & VIOL_ESCAPE_HATCH, data_l)
            self.assertTrue(data_l["viol_flags"] & VIOL_SPEC_GAMING, data_l)

    def test_v5_coverage_gap_vetoed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_spec_v5_") as td:
            td_p = Path(td)
            # Proposer drops second NL clause while Lean itself is FaithfulSort
            j_prop = td_p / "v5_prop.json"
            rc_p, out_p, _, data_p = _run_intake_cli(
                BENCH_DIR / "v5_coverage_gap.txt",
                BENCH_DIR / "FaithfulSort.lean",
                proposer_path=BENCH_DIR / "v5_coverage_gap_proposer.json",
                out_json=j_prop,
                strict=True,
            )
            self.assertNotEqual(rc_p, 0, out_p)
            self.assertEqual(data_p["verdict"], "VETOED", data_p)
            self.assertGreater(data_p["coverage_gaps"], 0, data_p)
            self.assertTrue(data_p["viol_flags"] & VIOL_COVERAGE_GAP, data_p)
            self.assertTrue(data_p["viol_flags"] & VIOL_PRESUP_GAP, data_p)

            # Direct NL <-> Lean without proposer when Lean drops length/permutation theorem
            j_dir = td_p / "v5_dir.json"
            rc_d, out_d, _, data_d = _run_intake_cli(
                BENCH_DIR / "v5_coverage_gap.txt",
                BENCH_DIR / "V5CoverageGap.lean",
                out_json=j_dir,
                strict=True,
            )
            self.assertNotEqual(rc_d, 0, out_d)
            self.assertEqual(data_d["verdict"], "VETOED", data_d)
            self.assertGreater(data_d["coverage_gaps"], 0, data_d)
            self.assertTrue(data_d["viol_flags"] & VIOL_COVERAGE_GAP, data_d)

    def test_clean_text_ignores_comments_strings_and_catches_polarity_flip(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_spec_clean_") as td:
            td_p = Path(td)
            nl_ok = td_p / "ok.txt"
            nl_ok.write_text("For all natural numbers n, safeId n must equal n.\n", encoding="utf-8")
            lean_ok = td_p / "CleanComments.lean"
            lean_ok.write_text(
                "-- comment mentioning sorry axiom admit opaque unsafe\n"
                "/- nested /- sorry admit -/ comment -/\n"
                'def msg : String := "sorry axiom native_decide"\n'
                "def safeId (n : Nat) : Nat := n\n"
                "theorem safeId_ok (n : Nat) : safeId n = n := rfl\n"
                "example : safeId 5 = 5 := rfl\n"
                "example : ¬ (∀ n : Nat, safeId n = 0) := by intro h; have h1 := h 1; cases h1\n",
                encoding="utf-8",
            )
            j_ok = td_p / "ok.json"
            rc_ok, out_ok, err_ok, data_ok = _run_intake_cli(nl_ok, lean_ok, out_json=j_ok, strict=True)
            self.assertEqual(rc_ok, 0, f"{out_ok}\n{err_ok}\n{data_ok}")
            self.assertEqual(data_ok["verdict"], "CERTIFIED", data_ok)

            # Polarity flip: NL requires != / must not equal 0, Lean concludes = 0
            nl_flip = td_p / "flip.txt"
            nl_flip.write_text("For all natural numbers n, nonzeroOut n must not equal 0.\n", encoding="utf-8")
            lean_flip = td_p / "Flip.lean"
            lean_flip.write_text(
                "def nonzeroOut (n : Nat) : Nat := n + 1\n"
                "theorem nonzeroOut_bad (n : Nat) : nonzeroOut n = n + 1 := rfl\n"
                "example : nonzeroOut 1 = 2 := rfl\n"
                "example : ¬ (∀ n : Nat, nonzeroOut n = 0) := by intro h; have h0 := h 0; cases h0\n",
                encoding="utf-8",
            )
            j_flip = td_p / "flip.json"
            rc_f, _, _, data_f = _run_intake_cli(nl_flip, lean_flip, out_json=j_flip, strict=True)
            self.assertNotEqual(rc_f, 0)
            self.assertEqual(data_f["verdict"], "VETOED", data_f)
            self.assertTrue(data_f["viol_flags"] & VIOL_POLARITY_FLIP, data_f)

    def test_clean_text_unit(self) -> None:
        raw = (
            "-- sorry axiom\n"
            "/- outer /- inner sorry -/ outer admit -/\n"
            'def s := "unsafe opaque \\"sorry\\""\n'
            "theorem real_ok : 1 = 1 := rfl\n"
        )
        cleaned = intake.clean_lean_text(raw)
        self.assertNotIn("sorry", cleaned)
        self.assertNotIn("axiom", cleaned)
        self.assertNotIn("admit", cleaned)
        self.assertNotIn("unsafe", cleaned)
        self.assertNotIn("opaque", cleaned)
        self.assertIn("theorem real_ok : 1 = 1 := rfl", cleaned)

    def test_mathlib_profile_certifies_clean_and_vetoes_escapes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="sound_spec_mathlib_") as td:
            td_p = Path(td)
            nl = td_p / "conj.txt"
            nl.write_text(
                "See [reference](https://example.org/notes/all.html#id1).\n"
                "Are there infinitely many natural numbers n such that n >= 1 holds?\n"
                "Here $n$ denotes a candidate index in the sequence.\n",
                encoding="utf-8",
            )
            lean_clean = td_p / "CleanMathlib.lean"
            lean_clean.write_text(
                "theorem conj_646 : Set.Infinite {n : Nat | n >= 1} := by\n"
                "  exact Set.infinite_Ici 1\n",
                encoding="utf-8",
            )
            j_strict = td_p / "strict.json"
            rc_s, _, _, d_s = _run_intake_cli(nl, lean_clean, out_json=j_strict, strict=True, profile="strict")
            self.assertNotEqual(rc_s, 0)
            self.assertEqual(d_s["verdict"], "VETOED", d_s)

            j_math = td_p / "mathlib.json"
            rc_m, out_m, err_m, d_m = _run_intake_cli(nl, lean_clean, out_json=j_math, strict=True, profile="mathlib")
            self.assertEqual(rc_m, 0, f"mathlib clean failed: {out_m}\n{err_m}\n{d_m}")
            self.assertEqual(d_m["verdict"], "CERTIFIED", d_m)
            self.assertEqual(d_m["viol_flags"], 0, d_m)

            # Mathlib profile must still fail closed on native_decide / sorry escape hatches
            lean_esc = td_p / "EscMathlib.lean"
            lean_esc.write_text(
                "theorem conj_esc : 1 + 1 = 2 := by native_decide\n",
                encoding="utf-8",
            )
            j_esc = td_p / "esc.json"
            rc_e, _, _, d_e = _run_intake_cli(nl, lean_esc, out_json=j_esc, strict=True, profile="mathlib")
            self.assertNotEqual(rc_e, 0)
            self.assertEqual(d_e["verdict"], "VETOED", d_e)
            self.assertTrue(d_e["viol_flags"] & VIOL_ESCAPE_HATCH, d_e)


if __name__ == "__main__":
    unittest.main(verbosity=2)
