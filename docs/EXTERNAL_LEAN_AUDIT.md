# External Lean 4 Field Audit (`formal-conjectures` & `equational_theories`)

Verification field audit evaluating pure-static `Auditor` (`scan --spec-only`) and `SOUND` (`tools/sound_spec_intake.py` + `build/sound audit-spec`) against two large public Lean 4 / Mathlib repositories.

---

## 1. Audited Targets & Snapshots

| Repository | Upstream URL | Audited Commit SHA | Files in Checkout | Notes |
| --- | --- | --- | ---: | --- |
| `formal-conjectures` | `https://github.com/google-deepmind/formal-conjectures` | `4e127f6ac19a4dab364af1e8d6cb43a23d47067a` | `2420` `.lean` (`2117` under `FormalConjectures/`) | `29` sorry-free files (`14` theorem-bearing, `15` stub/index files) |
| `equational_theories` | `https://github.com/teorth/equational_theories` | `6f6814bdea928079dafad061ee84ca65c7746791` | `1286` `.lean` (`1285` scanned) | Sparse checkout (`Generated/`, `EquationalLaws/`, core files) |

---

## 2. Reproducible Commands

```bash
mkdir -p /tmp/ext_lean_audit
git clone --depth 1 https://github.com/google-deepmind/formal-conjectures /tmp/ext_lean_audit/formal-conjectures
git clone --depth 1 --filter=blob:none --sparse https://github.com/teorth/equational_theories /tmp/ext_lean_audit/equational_theories
git -C /tmp/ext_lean_audit/equational_theories sparse-checkout set equational_theories/Generated equational_theories/EquationalLaws

auditor scan -C /tmp/ext_lean_audit/formal-conjectures --spec-only --out /tmp/ext_lean_audit/fc_auditor.json
auditor scan -C /tmp/ext_lean_audit/equational_theories --spec-only --out /tmp/ext_lean_audit/eq_auditor.json

python3 SOUND/tools/sound_spec_intake.py \
  --nl-spec <docstring.txt> \
  --lean-file /tmp/ext_lean_audit/formal-conjectures/FormalConjectures/ErdosProblems/646.lean \
  --profile mathlib --strict
```

---

## 3. Whole-Repo `auditor scan --spec-only` Results

### 3.1 `google-deepmind/formal-conjectures` (`Before` vs `After` Fix)

| Pillar ID | Baseline (`Before`) | Post-Fix (`After`) | Root Cause & Disposition |
| --- | --- | --- | --- |
| `SPEC-LEAN-VACUITY` | `VIOLATION` (`12`) | `PROVED` (`0` across `11349` theorems) | **1 parser bug fixed + 11 test fixtures skipped.** `SeymourSecondNeighborhoodConjecture.lean:108` had `(γ : ℝ) (hγ : 2 * γ ^ 3 + γ ^ 2 - 1 = 0)`; `tokenize_lean_expr` silently dropped UTF-8 `γ` and `^`, collapsing the equation to `2 * 3 + 2 - 1 = 0` (`UNSAT`). Remaining `11` hits were negative `:= True` attribute tests in `FormalConjecturesTest/Util/Attributes/Basic.lean:267..365`. |
| `SPEC-DEF-TRIVIALITY` | `VIOLATION` (`1`) | `PROVED` (`0` across `11349` theorems) | `FormalConjecturesTest/Util/Attributes/Basic.lean:73` (`not_a_theorem` `TRIVIAL_TRUE`) is a framework attribute test inside `FormalConjecturesTest/`. |
| `SPEC-LEAN-ESCAPE-HATCH` | `VIOLATION` (`16` across `2417` files) | `VIOLATION` (`16` across `2406` files) | **True positives** (list capped at `16`): open conjectures containing `sorry` proof holes and computational proofs using `native_decide` (e.g., `Arxiv/2507.17780/4.lean`, `WrittenOnTheWallII/GraphConjecture36.lean`). |
| `SPEC-SOUND-FIDELITY` | `VIOLATION` (`16`, `viol_flags=0xd8`) | `VIOLATION` (`16`, `viol_flags=0x80`) | Post-fix violations isolate strictly to `ESCAPE_HATCH` (`0x80`, Merkle `0x07e82e2d5c89e424`), confirming `TRIVIAL_DEF` / `PRESUP_GAP` false alarms were eliminated. |
| Summary | `proved=0 violated=4 na=3` | `proved=2 violated=2 na=3` | Clean separation between research proof holes (`sorry`/`native_decide`) and spec soundness. |

### 3.2 `teorth/equational_theories` (Post-Fix Scan Across `1285` Files / `12092` Theorems)

| Pillar ID | Status | Findings | Scope & Triage |
| --- | --- | ---: | --- |
| `SPEC-LEAN-VACUITY` | `PROVED` | `0` (`3` explicit SAT witnesses) | All `12092` Lean theorems non-vacuous. |
| `SPEC-DEF-TRIVIALITY` | `PROVED` | `0` | Zero trivial constant definitions or uninhabited inductives. |
| `SPEC-LEAN-ESCAPE-HATCH` | `VIOLATION` | `9` | All `9` hits sit in 5 metaprogramming / runtime optimization files: `EquationalResult.lean` (`initialize` L53/L79 + `axiom conjectureAx`), `MemoFinOp.lean` (`unsafe` L37, `@[implemented_by]` L46, `opaque` L47), `FreeMagma.lean` (`@[csimp]` L198), `RArray.lean` (`@[csimp]` L33), `SmallMagmas.lean` (`unsafe` L151). Zero findings in `Generated/` or `EquationalLaws/`. |
| `SPEC-SOUND-FIDELITY` | `VIOLATION` | `5` | `viol_flags=0x80` (`ESCAPE_HATCH` only, Merkle `0x80e435fa7fbaff07`) across the exact 5 infrastructure files above. |

---

## 4. Engineering Hardening Shipped

1. **`Auditor/csrc/aud_spec_skill.c` (`tokenize_lean_expr`)**: Preserves unrecognized ASCII operators (such as `^`) and multi-byte UTF-8 runes (such as Greek identifier `γ`) as opaque tokens instead of silently dropping bytes. Prevents arithmetic constant collapse inside Z3 vacuity checks.
2. **`Auditor/csrc/aud_datalog.c` (`aud_is_test_or_tool_path`)**: Recognizes directory components ending in `test` / `tests` (such as `FormalConjecturesTest/`) alongside exact `test` / `tests` segments.
3. **`SOUND/tools/sound_spec_intake.py` (`--profile {strict,mathlib}`)**: Preserves fail-closed `--profile strict` behavior (`example :` positive witnesses + negative mutant witnesses required) while adding `--profile mathlib` for external theorem repositories:
   - Strips markdown link URLs and normalizes common LaTeX relational macros (`\ge`, `\le`, `\ne`, `\forall`, `\exists`) prior to NL quantifier/domain analysis.
   - Treats non-vacuous theorems as inhabited (`witness_count >= 1`) without requiring standalone `example :` blocks.
   - Enforces mutant rejection only when `@spec-mutant` markers or preservation tags (`perm`, `length`, `roundtrip`) are present, while retaining fail-closed vetoes on `ESCAPE_HATCH`, `TRIVIAL_DEF`, `vacuous` hypotheses, and `POLARITY_FLIP`.
   - Avoids flagging multi-sentence mathematical docstring commentary as `COVERAGE_GAP` (`omitted_nl_clause`) when explicit preservation tags are satisfied.

---

## 5. `sound_spec_intake.py` Benchmark on `formal-conjectures`

Evaluated across all `29` sorry-free files under `FormalConjectures/` by concatenating each file's `/-- ... -/` docstrings as raw NL input:

| Configuration | `CERTIFIED` | `VETOED` | Observations |
| --- | ---: | ---: | --- |
| `--profile strict` (`29` sorry-free files) | `0` | `29` | Blocked universally by missing `example :` blocks (`UNINHABITED_HYP` / `PRESUP_GAP`), missing `@spec-mutant` (`SPEC_GAMING`), and multi-sentence docstring `COVERAGE_GAP`. |
| `--profile mathlib` (`29` sorry-free files total) | `5` | `24` | `15` of the `29` files are index/redirect stubs (`0` theorems). Among the `14` theorem-bearing files: `5` `CERTIFIED` (`ErdosProblems/293.lean`, `ErdosProblems/646.lean`, `OEIS/105033.lean`, `OEIS/89026.lean`, `WrittenOnTheWallII/GraphConjecture141.lean`); `2` rightly `VETOED` for `native_decide` (`ESCAPE_HATCH`: `Arxiv/2507.17780/4.lean`, `WrittenOnTheWallII/GraphConjecture36.lean`); `7` remaining `VETOED` due to concatenated multi-helper/commentary docstring spans misaligning with individual helper lemmas. |

Targeted escape-hatch regression checks under `--profile mathlib`:
- Clean solved conjecture (`ErdosProblems/646.lean`): `CERTIFIED` (`flags=NONE`).
- `native_decide` proof (`Arxiv/2507.17780/4.lean`): `VETOED` (`ESCAPE_HATCH`, `POLARITY_FLIP`, `2` escape hatches).
- `sorry` conjecture (`Wikipedia/SeymourSecondNeighborhoodConjecture.lean`): `VETOED` (`ESCAPE_HATCH`, `4` escape hatches).
- Raw `axiom` stub (`equational_theories/EquationalResult.lean`): `VETOED` (`ESCAPE_HATCH`, `3` escape hatches).

Regression tests covering these behaviors live in `Auditor/tests/test_spec_drift.py` (`test_unicode_pow_vacuity_and_test_suffix_skipping`) and `SOUND/tests/test_spec_fidelity.py` (`test_mathlib_profile_certifies_clean_and_vetoes_escapes`).
