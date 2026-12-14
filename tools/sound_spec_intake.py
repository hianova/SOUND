#!/usr/bin/env python3
"""
SOUND v3.0.0 — Fail-Closed Natural-Language <-> Lean 4 Spec-Fidelity Intake Gate
=================================================================================
Deterministically bridges raw natural-language specifications, Lean 4 formal files,
and optional untrusted proposer mapping JSONs into the formally verified Ring-0 C17
verifier `./build/sound audit-spec` (`Sound.SpecFidelity`).

Enforces all 5 orthogonal specification-fidelity vectors fail-closed:
  V1: Quantifier & Domain Drift (`forall_global` -> `exists`/`ground`, domain mask shrink, polarity flip)
  V2: Uninhabited Hypotheses & Presupposition Gaps (missing `example` witness, vacuous/contradictory hyps)
  V3: Cross-Lemma Z_4 Sheaf Cohomology Obstructions (`H^1 != 0` cycles in Lean markers or proposer graph)
  V4: Trivial Definition Shadowing, Escape Hatches (`sorry`/`axiom`/etc.), & Spec Gaming (unrejected mutants)
  V5: Fail-Closed NL Span Coverage Gate (dropped/omitted NL clauses inject `B4_BOT` -> `COVERAGE_GAP`)
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOUND_BIN = ROOT / "build" / "sound"

QUANT_RANK: Dict[str, int] = {
    "ground": 0,
    "exists": 1,
    "forall_bounded": 2,
    "forall_global": 3,
}

EDGE_SHIFT_DEFAULT: Dict[str, int] = {
    "equiv": 0,
    "relax": 1,
    "polarity_flip": 2,
    "tighten": 3,
}

SPEC_VIOL_NAMES: Tuple[Tuple[int, str], ...] = (
    (1 << 0, "QUANTIFIER_DRIFT"),
    (1 << 1, "DOMAIN_SHRINK"),
    (1 << 2, "POLARITY_FLIP"),
    (1 << 3, "UNINHABITED_HYP"),
    (1 << 4, "PRESUP_GAP"),
    (1 << 5, "SHEAF_H1_DRIFT"),
    (1 << 6, "TRIVIAL_DEF"),
    (1 << 7, "ESCAPE_HATCH"),
    (1 << 8, "SPEC_GAMING"),
    (1 << 9, "COVERAGE_GAP"),
)

# Domain region bits (must be preserved by formal_domain_mask & req_domain_mask == req_domain_mask)
DOM_BASE = 1 << 0
DOM_ZERO_EMPTY = 1 << 1
DOM_POSITIVE = 1 << 2
DOM_UNBOUNDED_UPPER = 1 << 3
DOM_NEGATIVE = 1 << 4
DOM_MULTI_ELEM = 1 << 5

NL_SUBSTANTIVE_RE = re.compile(
    r"(?:"
    r"∀|∃|≥|≤|≠|>=|<=|!=|==|[=<>]"
    r"|\b(?:for\s+all|for\s+every|for\s+each|every|each|all|always|whenever|any|"
    r"there\s+exists|exists|at\s+least\s+one|must|shall|should|never|cannot|"
    r"ensures?|preserves?|guarantees?|requires?|maintains?|satisf(?:y|ies)|"
    r"returns?|outputs?|produces?|rejects?|accepts?|implies?|iff|"
    r"sorted|non-decreasing|ascending|permutation|multiset|non-empty|nonempty|"
    r"positive|non-negative|negative|bounded|valid|witness|consistent|"
    r"coherent|injective|monotone|inverse|roundtrip|refines?)\b"
    r")",
    re.IGNORECASE,
)

NL_UNIVERSAL_RE = re.compile(
    r"(?:∀|\b(?:for\s+all|for\s+every|for\s+each|every|each|all|always|whenever|arbitrary|any)\b)",
    re.IGNORECASE,
)
NL_EXISTENTIAL_RE = re.compile(
    r"(?:∃|\b(?:there\s+exists?|exists?|at\s+least\s+one|some\s+\w+\s+(?:such\s+that|with|satisfying))\b)",
    re.IGNORECASE,
)
NL_BOUNDED_DOMAIN_RE = re.compile(
    r"(?:"
    r"\b(?:non-empty|nonempty|positive|strictly\s+positive|negative|bounded|within|"
    r"between|at\s+least|at\s+most|less\s+than|greater\s+than|nonzero|non-zero|valid)\b"
    r"|[≥≤≠<>]|>=|<=|!=|(?<![A-Za-z0-9_])in\s*\["
    r")",
    re.IGNORECASE,
)
NL_UNBOUNDED_OVERRIDE_RE = re.compile(
    r"\b(?:including\s+empty|arbitrary|unbounded|all\s+lists?|all\s+integers?|every\s+integer)\b",
    re.IGNORECASE,
)
NL_NEG_POLARITY_RE = re.compile(
    r"(?:¬|≠|!=|\b(?:must\s+not|shall\s+not|should\s+not|never|cannot|can\s+not|"
    r"not\s+(?:be|equal|hold|return|exceed)|fails?\s+to|impossible|prohibit(?:ed)?|false)\b)",
    re.IGNORECASE,
)
NL_PERM_RE = re.compile(
    r"\b(?:permutation|perm|same\s+elements?|multiset|reordering|preserve[sd]?\s+(?:all\s+)?elements?)\b",
    re.IGNORECASE,
)
NL_LENGTH_RE = re.compile(
    r"\b(?:same\s+length|preserve[sd]?\s+length|equal\s+length|length\s+equals?)\b",
    re.IGNORECASE,
)
NL_ROUNDTRIP_RE = re.compile(
    r"\b(?:roundtrip|invertible|inverse|biject(?:ive|ion)|decode\s*\(\s*encode)\b",
    re.IGNORECASE,
)

STOPWORDS = frozenset(
    (
        "the",
        "and",
        "for",
        "all",
        "every",
        "each",
        "any",
        "that",
        "with",
        "from",
        "into",
        "must",
        "shall",
        "should",
        "such",
        "there",
        "exists",
        "list",
        "lists",
        "integer",
        "integers",
        "natural",
        "numbers",
        "number",
        "input",
        "inputs",
        "output",
        "outputs",
        "return",
        "returns",
        "value",
        "values",
        "always",
        "holds",
        "hold",
        "also",
        "both",
        "than",
        "when",
        "where",
        "then",
        "have",
        "has",
        "are",
        "was",
        "not",
        "non",
    )
)


def decode_viol_flags(mask: int) -> List[str]:
    return [name for bit, name in SPEC_VIOL_NAMES if (mask & bit) != 0]


def clean_lean_text(raw: str) -> str:
    """Strip Lean 4 line comments, nested block comments, and string literals while keeping newlines."""
    out: List[str] = []
    n = len(raw)
    i = 0
    block_depth = 0
    in_line_comment = False
    in_string = False

    while i < n:
        ch = raw[i]
        nxt = raw[i + 1] if i + 1 < n else ""

        if in_line_comment:
            if ch == "\n":
                in_line_comment = False
                out.append("\n")
            else:
                out.append(" ")
            i += 1
            continue

        if block_depth > 0:
            if ch == "/" and nxt == "-":
                block_depth += 1
                out.extend((" ", " "))
                i += 2
                continue
            if ch == "-" and nxt == "/":
                block_depth -= 1
                out.extend((" ", " "))
                i += 2
                continue
            out.append("\n" if ch == "\n" else " ")
            i += 1
            continue

        if in_string:
            if ch == "\\" and i + 1 < n:
                out.append(" ")
                out.append("\n" if nxt == "\n" else " ")
                i += 2
                continue
            if ch == '"':
                in_string = False
                out.append(" ")
                i += 1
                continue
            out.append("\n" if ch == "\n" else " ")
            i += 1
            continue

        if ch == "-" and nxt == "-":
            in_line_comment = True
            out.extend((" ", " "))
            i += 2
            continue
        if ch == "/" and nxt == "-":
            block_depth = 1
            out.extend((" ", " "))
            i += 2
            continue
        if ch == '"':
            in_string = True
            out.append(" ")
            i += 1
            continue

        out.append(ch)
        i += 1

    return "".join(out)


def split_nl_spans(text: str, profile: str = "strict") -> List[dict]:
    """Split NL specification into exact character-offset spans without breaking decimals/list nums."""
    raw_segments: List[Tuple[int, int]] = []
    start = 0
    n = len(text)
    i = 0

    while i < n:
        ch = text[i]
        is_break = False
        if ch in "\n;；!！?？。":
            is_break = True
        elif ch == ".":
            prev_ch = text[i - 1] if i > 0 else ""
            next_ch = text[i + 1] if i + 1 < n else ""
            # Avoid splitting inside numbers (0.5), Lean qualified names (List.Perm), or numbered prefixes ("1. ")
            seg_prefix = text[start:i].strip()
            if seg_prefix.isdigit():
                is_break = False
            elif prev_ch.isdigit() and next_ch.isdigit():
                is_break = False
            elif next_ch and not next_ch.isspace() and next_ch not in "\"')]":
                is_break = False
            else:
                is_break = True

        if is_break:
            raw_segments.append((start, i + 1))
            start = i + 1
        i += 1

    if start < n:
        raw_segments.append((start, n))

    spans: List[dict] = []
    for s0, s1 in raw_segments:
        raw_slice = text[s0:s1]
        trimmed = raw_slice.strip()
        if not trimmed:
            continue
        # Ignore pure markdown headings unless they contain a quantifier/operator
        if trimmed.startswith("#") and not NL_UNIVERSAL_RE.search(trimmed) and not NL_EXISTENTIAL_RE.search(trimmed):
            continue
        rel_start = raw_slice.find(trimmed)
        abs_start = s0 + rel_start
        abs_end = abs_start + len(trimmed)
        spans.append(analyze_nl_span(abs_start, abs_end, trimmed, profile=profile))
    return spans


def _split_nl_hyp_goal(sentence: str) -> Tuple[str, str]:
    """Separate leading quantifier/domain clause from conclusion goal for cleaner domain parsing."""
    m = re.search(
        r"(?:,\s*(?:then\s+)?|\s+(?:then|must|shall|should|ensures?|returns?|outputs?|satisfies|implies)\s+)",
        sentence,
        re.IGNORECASE,
    )
    if m:
        return sentence[: m.start()], sentence[m.start() :]
    return sentence, sentence


def _extract_nl_domain_mask(sentence: str, hyp_part: str) -> int:
    low = sentence.lower()
    hyp_low = hyp_part.lower()
    mask = DOM_BASE

    has_nonzero_excl = bool(
        re.search(r"(?:>\s*0|>=\s*1|≥\s*1|\b(?:positive|strictly\s+positive|non-empty|nonempty|nonzero|non-zero)\b|≠\s*\[\]|!=\s*\[\]|≠\s*0|!=\s*0)", hyp_low)
    )
    has_zero_only = bool(re.search(r"(?<![<>!])=\s*(?:0|\[\])(?:\s|$|[,.])", hyp_low))

    if not has_nonzero_excl:
        mask |= DOM_ZERO_EMPTY
    if not has_zero_only:
        mask |= DOM_POSITIVE

    has_upper_cap = bool(
        re.search(r"(?:(?:<=|<|≤)\s*\d+|\bat\s+most\b|\bbetween\b|\bbounded\s+above\b|\blength\s*(?:<=|<|≤)\s*\d+)", hyp_low)
    )
    if not has_upper_cap and not has_zero_only:
        mask |= DOM_UNBOUNDED_UPPER

    mentions_signed = bool(re.search(r"\b(?:integer|integers|int|signed|negative)\b|ℤ", low))
    restricts_nonneg = bool(
        re.search(r"(?:>=\s*0|≥\s*0|>\s*0|>=\s*1|≥\s*1|\b(?:non-negative|nonnegative|natural|nat|positive)\b)", hyp_low)
    )
    if mentions_signed and not restricts_nonneg and not has_zero_only:
        mask |= DOM_NEGATIVE

    if re.search(r"\b(?:lists?|arrays?|sequences?|pairs?|two|multi-element)\b", low) and not has_zero_only:
        mask |= DOM_MULTI_ELEM

    return mask


def _extract_content_tokens(text: str) -> Set[str]:
    toks = set(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]{2,}", text.lower()))
    return {t for t in toks if t not in STOPWORDS}


def _normalize_mathlib_nl(text: str) -> str:
    """Strip markdown URLs and normalize common LaTeX relational symbols for NL parsing."""
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    s = re.sub(r"https?://\S+", " ", s)
    for src, dst in (
        ("\\geq", ">="),
        ("\\ge", ">="),
        ("\\leq", "<="),
        ("\\le", "<="),
        ("\\neq", "!="),
        ("\\ne", "!="),
        ("\\forall", "∀"),
        ("\\exists", "∃"),
    ):
        s = s.replace(src, dst)
    return s


def analyze_nl_span(start: int, end: int, text: str, profile: str = "strict") -> dict:
    eval_text = _normalize_mathlib_nl(text) if profile == "mathlib" else text
    substantive = bool(NL_SUBSTANTIVE_RE.search(eval_text))
    hyp_part, goal_part = _split_nl_hyp_goal(eval_text)

    if NL_UNIVERSAL_RE.search(eval_text):
        if NL_BOUNDED_DOMAIN_RE.search(hyp_part) and not NL_UNBOUNDED_OVERRIDE_RE.search(hyp_part):
            req_quant = "forall_bounded"
        else:
            req_quant = "forall_global"
    elif NL_EXISTENTIAL_RE.search(eval_text):
        req_quant = "exists"
    else:
        req_quant = "ground"

    req_domain_mask = _extract_nl_domain_mask(eval_text, hyp_part)
    neg_polarity = bool(NL_NEG_POLARITY_RE.search(goal_part))

    preservation_tags: List[str] = []
    if NL_PERM_RE.search(eval_text):
        preservation_tags.append("perm")
    if NL_LENGTH_RE.search(eval_text):
        preservation_tags.append("length")
    if NL_ROUNDTRIP_RE.search(eval_text):
        preservation_tags.append("roundtrip")

    return {
        "start": start,
        "end": end,
        "text": text,
        "substantive": substantive,
        "req_quant": req_quant,
        "req_domain_mask": req_domain_mask,
        "neg_polarity": neg_polarity,
        "preservation_tags": preservation_tags,
        "tokens": sorted(_extract_content_tokens(eval_text)),
    }


def _find_top_level_char(text: str, targets: str, start: int = 0) -> int:
    """Find earliest index of any char in `targets` at paren/bracket/brace depth 0."""
    depth = 0
    i = start
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth > 0:
                depth -= 1
        elif depth == 0 and ch in targets:
            return i
        i += 1
    return -1


def _find_top_level_assign(text: str, start: int = 0) -> int:
    """Find top-level `:=` in Lean declaration text."""
    depth = 0
    i = start
    n = len(text)
    while i + 1 < n:
        ch = text[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth > 0:
                depth -= 1
        elif depth == 0 and ch == ":" and text[i + 1] == "=":
            return i
        i += 1
    return -1


def _split_top_level_arrows(sig: str) -> List[str]:
    """Split a Lean type signature at top-level `->` or `→` arrows."""
    parts: List[str] = []
    depth = 0
    i = 0
    last = 0
    n = len(sig)
    while i < n:
        ch = sig[i]
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth > 0:
                depth -= 1
        elif depth == 0:
            if sig.startswith("->", i):
                parts.append(sig[last:i].strip())
                i += 2
                last = i
                continue
            if ch == "→":
                parts.append(sig[last:i].strip())
                i += 1
                last = i
                continue
        i += 1
    tail = sig[last:].strip()
    if tail:
        parts.append(tail)
    return parts


def _lean_decl_indent(line: str) -> int:
    return len(line) - len(line.lstrip(" \t"))


def _strip_lean_modifiers(line: str) -> str:
    s = line.lstrip()
    while True:
        m = re.match(r"^(?:private|protected|noncomputable|partial|meta)\s+", s)
        if not m:
            break
        s = s[m.end() :]
    return s


def _is_top_level_decl_start(line: str) -> bool:
    s = _strip_lean_modifiers(line)
    return bool(
        re.match(
            r"^(?:theorem|lemma|def|abbrev|example|inductive|structure|class|instance|"
            r"axiom|opaque|unsafe|namespace|end|open|import|section|variable|universe|"
            r"attribute|@\[)\b",
            s,
        )
    )


def _extract_lean_markers(raw_text: str) -> dict:
    """Parse structured `-- @spec-*` metadata markers from raw Lean comments."""
    edges: List[dict] = []
    mutants: List[dict] = []
    claims: List[dict] = []

    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        m = re.search(r"--\s*@spec-(edge|mutant|claim)\s+(.+)$", raw_line)
        if not m:
            continue
        kind = m.group(1)
        kv_str = m.group(2).strip()
        kv: Dict[str, str] = {}
        for tok in kv_str.split():
            if "=" in tok:
                k, v = tok.split("=", 1)
                kv[k.strip()] = v.strip().strip('"').strip("'")
        if kind == "edge":
            ek = kv.get("kind", kv.get("edge_kind", "equiv"))
            shift = int(kv["shift"]) & 3 if "shift" in kv else EDGE_SHIFT_DEFAULT.get(ek, 0)
            edges.append(
                {
                    "src": kv.get("src", "0"),
                    "dst": kv.get("dst", "0"),
                    "edge_kind": ek,
                    "cocycle_shift": shift,
                    "drift_weight": int(kv.get("weight", kv.get("drift_weight", "0"))),
                    "line": line_no,
                }
            )
        elif kind == "mutant":
            rej_raw = kv.get("rejected", "true").lower()
            mutants.append(
                {
                    "name": kv.get("name", f"mutant_{line_no}"),
                    "rejected": rej_raw in ("1", "true", "yes"),
                    "line": line_no,
                }
            )
        elif kind == "claim":
            claims.append({"line": line_no, **kv})

    return {"edges": edges, "mutants": mutants, "claims": claims}


def _collect_lean_blocks(clean_text: str) -> List[dict]:
    """Extract top-level Lean declarations (def, abbrev, theorem, lemma, example) from clean_text."""
    lines = clean_text.splitlines()
    blocks: List[dict] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = _strip_lean_modifiers(line)
        m = re.match(r"^(def|abbrev|theorem|lemma|example)\b(?:\s+([A-Za-z_][A-Za-z0-9_']*))?", stripped)
        if not m:
            i += 1
            continue
        kw = m.group(1)
        name = m.group(2) or f"example_{i + 1}"
        indent = _lean_decl_indent(line)
        chunk_lines = [line]
        j = i + 1
        while j < n:
            lj = lines[j]
            lj_tr = lj.strip()
            if lj_tr == "":
                chunk_lines.append(lj)
                j += 1
                continue
            if _lean_decl_indent(lj) <= indent and _is_top_level_decl_start(lj):
                break
            chunk_lines.append(lj)
            j += 1

        is_private = bool(re.match(r"^\s*private\b", line))
        blocks.append(
            {
                "kw": kw,
                "name": name,
                "line": i + 1,
                "is_private": is_private,
                "text": "\n".join(chunk_lines),
            }
        )
        i = j

    return blocks


def _scan_escape_hatches(clean_text: str) -> List[dict]:
    """Detect unsound Lean 4 escape hatches on comment/string-stripped clean_text."""
    findings: List[dict] = []
    lines = clean_text.splitlines()
    for lno, line in enumerate(lines, start=1):
        for pat, tag in (
            (r"\bsorry\b", "LEAN-SORRY"),
            (r"\bsorryAx\b", "LEAN-SORRYAX"),
            (r"\badmit\b", "LEAN-ADMIT"),
            (r"\bnative_decide\b", "LEAN-NATIVE-DECIDE"),
            (r"\bLean\.ofReduceBool\b", "LEAN-REDUCEBOOL"),
            (r"\bLean\.trustCompiler\b", "LEAN-TRUSTCOMPILER"),
            (r"\bmegatheorem\b", "LEAN-MEGATHEOREM"),
        ):
            if re.search(pat, line):
                findings.append({"line": lno, "tag": tag})

        decl = _strip_lean_modifiers(line)
        if re.match(r"^axiom\b", decl):
            findings.append({"line": lno, "tag": "LEAN-AXIOM"})
        if re.match(r"^opaque\b", decl):
            findings.append({"line": lno, "tag": "LEAN-OPAQUE"})
        if re.match(r"^unsafe\b", decl):
            findings.append({"line": lno, "tag": "LEAN-UNSAFE"})
        if re.match(r"^(?:builtin_)?initialize\b", decl):
            findings.append({"line": lno, "tag": "LEAN-INITIALIZE"})
        if re.match(r"^import\s+all\b", decl):
            findings.append({"line": lno, "tag": "LEAN-IMPORT-ALL"})
        if re.search(r"(?:@\[|attribute\s+\[)[^\]]*\b(extern|implemented_by|csimp)\b", line):
            findings.append({"line": lno, "tag": "LEAN-EXTERN-ATTR"})

    return findings


def _classify_trivial_def(block: dict) -> Optional[str]:
    """Detect constant/trivial definition shadowing (`def f _ := 0/1/[]/True/False`)."""
    text = block["text"]
    assign_idx = _find_top_level_assign(text)
    if assign_idx < 0:
        return None
    header = text[:assign_idx]
    rhs = text[assign_idx + 2 :].strip()

    # Strip `fun ... =>` wrapper to catch lambda-constant shadowing
    rhs_core = re.sub(r"^(?:fun|λ)\s+.*?=>\s*", "", rhs, flags=re.DOTALL).strip()
    is_lambda = rhs_core != rhs
    has_params = is_lambda or bool(re.search(r"[\(\{\[]|→|->", header))

    # Detect return type annotation `: Prop`
    is_prop = bool(re.search(r":\s*Prop\s*$", header))

    if is_prop and rhs_core in ("True", "False"):
        return f"TRIVIAL_{rhs_core.upper()}"

    if has_params and rhs_core in ("0", "1", "[]", '""', "true", "false", "True", "False"):
        return f"SHADOW_CONST_DEF({rhs_core})"

    return None


def _has_vacuous_or_contradictory_hyps(hyps_text: str, goal_text: str) -> Tuple[bool, str]:
    """Detect vacuous premises (`False ->`, `0 = 1 ->`), `: True :=` stubs, or inconsistent bounds."""
    if re.search(r"(?:^|[\s(])(?:False\s*(?:->|→)|0\s*=\s*1\s*(?:->|→)|1\s*=\s*0\s*(?:->|→))", hyps_text):
        return True, "vacuous_false_or_0eq1_premise"
    if goal_text.strip() == "True":
        return True, "trivial_true_conclusion"

    # Check contradicting integer bounds on identical variable names: x > A / x >= A vs x < B / x <= B
    lower: Dict[str, Tuple[int, bool]] = {}  # var -> (val, strict)
    upper: Dict[str, Tuple[int, bool]] = {}

    for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_']*)\s*(>=|≥|>)\s*(\d+)\b", hyps_text):
        var, op, val = m.group(1), m.group(2), int(m.group(3))
        strict = op == ">"
        prev = lower.get(var)
        if prev is None or (val, strict) > prev:
            lower[var] = (val, strict)
    for m in re.finditer(r"\b(\d+)\s*(<=|≤|<)\s*([A-Za-z_][A-Za-z0-9_']*)\b", hyps_text):
        val, op, var = int(m.group(1)), m.group(2), m.group(3)
        strict = op == "<"
        prev = lower.get(var)
        if prev is None or (val, strict) > prev:
            lower[var] = (val, strict)

    for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_']*)\s*(<=|≤|<)\s*(-?\d+)\b", hyps_text):
        var, op, val = m.group(1), m.group(2), int(m.group(3))
        strict = op == "<"
        prev = upper.get(var)
        if prev is None or (val, not strict) < (prev[0], not prev[1]):
            upper[var] = (val, strict)
    for m in re.finditer(r"\b(-?\d+)\s*(>=|≥|>)\s*([A-Za-z_][A-Za-z0-9_']*)\b", hyps_text):
        val, op, var = int(m.group(1)), m.group(2), m.group(3)
        strict = op == ">"
        prev = upper.get(var)
        if prev is None or (val, not strict) < (prev[0], not prev[1]):
            upper[var] = (val, strict)

    for var, (lo_v, lo_s) in lower.items():
        if var in upper:
            hi_v, hi_s = upper[var]
            if lo_v > hi_v or (lo_v == hi_v and (lo_s or hi_s)):
                return True, f"contradictory_bounds:{var}"

    # Check Nat < 0
    nat_vars = set(re.findall(r"\(\s*([A-Za-z_][A-Za-z0-9_']*)\s*:\s*Nat\s*\)", hyps_text))
    for var in nat_vars:
        if var in upper and (upper[var][0] < 0 or (upper[var][0] == 0 and upper[var][1])):
            return True, f"unsat_nat_lt_zero:{var}"

    # Check explicit equality conflict: x = A and x = B (A != B)
    eq_vals: Dict[str, Set[int]] = {}
    for m in re.finditer(r"\b([A-Za-z_][A-Za-z0-9_']*)\s*=\s*(\d+)\b", hyps_text):
        eq_vals.setdefault(m.group(1), set()).add(int(m.group(2)))
    for var, vals in eq_vals.items():
        if len(vals) > 1:
            return True, f"contradictory_equality:{var}"

    return False, ""


def _analyze_lean_theorem(block: dict, trivial_defs: Dict[str, str], prop_true_defs: Set[str], prop_false_defs: Set[str]) -> dict:
    """Inspect a parsed Lean theorem/lemma signature and proof body."""
    text = block["text"]
    assign_idx = _find_top_level_assign(text)
    sig_raw = text[:assign_idx] if assign_idx >= 0 else text
    body_raw = text[assign_idx + 2 :] if assign_idx >= 0 else ""

    # Separate binders `(x : T) (h : P)` from `: <type>`
    colon_idx = _find_top_level_char(sig_raw, ":")
    binders_str = sig_raw[:colon_idx] if colon_idx >= 0 else sig_raw
    type_str = sig_raw[colon_idx + 1 :].strip() if colon_idx >= 0 else ""

    arrow_parts = _split_top_level_arrows(type_str)
    goal_str = arrow_parts[-1] if arrow_parts else type_str
    forall_prefix = ""
    if re.match(r"^\s*(?:∀|\bforall\b)\b", goal_str):
        comma_idx = _find_top_level_char(goal_str, ",")
        if comma_idx >= 0:
            forall_prefix = goal_str[:comma_idx]
            goal_str = goal_str[comma_idx + 1 :].strip()
    hyps_str = binders_str + " " + " ".join(arrow_parts[:-1]) + " " + forall_prefix

    # Determine formal quantifier strength
    has_univ_binders = bool(re.search(r"[\(\{]\s*[A-Za-z_][A-Za-z0-9_'\s]*\s*:", binders_str))
    has_forall_tok = bool(re.search(r"(?:∀|\bforall\b)", type_str))
    has_exists_goal = bool(re.match(r"^\s*(?:∃|\bExists\b)", goal_str))

    has_restrictive_hyp = bool(
        re.search(
            r"(?:>|≥|<|≤|≠|!=|\bnonempty\b|\bpositive\b|≠\s*\[\]|!=\s*\[\]|=\s*0\b|=\s*\[\])",
            hyps_str,
            re.IGNORECASE,
        )
    )

    if not has_univ_binders and not has_forall_tok:
        if has_exists_goal or re.search(r"(?:∃|\bExists\b)", type_str):
            formal_quant = "exists"
        else:
            formal_quant = "ground"
    else:
        if has_exists_goal and not has_forall_tok and not re.search(r"\bList\b|\bNat\b|\bInt\b", binders_str):
            formal_quant = "exists"
        elif has_restrictive_hyp:
            formal_quant = "forall_bounded"
        else:
            formal_quant = "forall_global"

    # Compute formal_domain_mask (start with full 6-bit mask and strip restricted regions)
    formal_domain_mask = DOM_BASE | DOM_ZERO_EMPTY | DOM_POSITIVE | DOM_UNBOUNDED_UPPER | DOM_NEGATIVE | DOM_MULTI_ELEM

    if re.search(r"(?:>\s*0|0\s*<|≥\s*1|>=\s*1|1\s*≤|1\s*<=|≠\s*0|!=\s*0|≠\s*\[\]|!=\s*\[\]|\.length\s*>\s*0|\.length\s*(?:≥|>=)\s*1)", hyps_str):
        formal_domain_mask &= ~DOM_ZERO_EMPTY
    if re.search(r"(?<![<>!])=\s*(?:0|\[\])\b", hyps_str):
        formal_domain_mask &= ~(DOM_POSITIVE | DOM_UNBOUNDED_UPPER | DOM_MULTI_ELEM)
    if re.search(r"(?:(?:<=|<|≤)\s*\d+|\.\s*length\s*(?:<=|<|≤)\s*\d+)", hyps_str):
        formal_domain_mask &= ~DOM_UNBOUNDED_UPPER
    if re.search(r":\s*Nat\b", hyps_str) and not re.search(r":\s*Int\b", hyps_str):
        formal_domain_mask &= ~DOM_NEGATIVE
    if re.search(r"(?:>=\s*0|≥\s*0|>\s*0|0\s*<=|0\s*≤|0\s*<)", hyps_str):
        formal_domain_mask &= ~DOM_NEGATIVE
    if re.search(r"\.length\s*(?:<=|≤|=)\s*1\b", hyps_str):
        formal_domain_mask &= ~DOM_MULTI_ELEM

    vacuous, vac_reason = _has_vacuous_or_contradictory_hyps(hyps_str + " " + type_str, goal_str)
    if vacuous:
        formal_domain_mask = 0

    # Check references to trivial definitions or Prop stubs
    all_ids = set(re.findall(r"\b[A-Za-z_][A-Za-z0-9_']*\b", text))
    referenced_trivial = [d for d in trivial_defs if d in all_ids]
    if any(d in prop_false_defs for d in all_ids):
        vacuous = True
        vac_reason = vac_reason or "references_prop_false_def"
    if goal_str.strip() in prop_true_defs:
        vacuous = True
        vac_reason = vac_reason or "references_prop_true_def"

    # Polarity of conclusion
    goal_trim = goal_str.strip()
    lean_neg = bool(
        re.match(r"^(?:¬|Not\b)", goal_trim)
        or re.search(r"(?:≠|!=|→\s*False\s*$|->\s*False\s*$)", goal_trim)
    )

    # Preservation / conclusion predicates for V4 spec-gaming checks
    has_perm = bool(re.search(r"(?:\bList\.Perm\b|\bIsPerm\b|\bPerm\b|perm|countocc|multiset)", type_str, re.IGNORECASE))
    has_length = bool(re.search(r"(?:\.length\s*=|=\s*.*\.length\b|\blength\b)", type_str, re.IGNORECASE))
    has_sorted = bool(re.search(r"(?:sorted|nondecreasing)", type_str, re.IGNORECASE))

    return {
        "name": block["name"],
        "line": block["line"],
        "is_private": block["is_private"],
        "formal_quant": formal_quant,
        "formal_domain_mask": formal_domain_mask,
        "neg_polarity": lean_neg,
        "vacuous": vacuous,
        "vac_reason": vac_reason,
        "referenced_trivial": referenced_trivial,
        "has_perm": has_perm,
        "has_length": has_length,
        "has_sorted": has_sorted,
        "has_hypotheses": has_restrictive_hyp or len(arrow_parts) > 1,
        "tokens": _extract_content_tokens(text),
        "ids": all_ids,
    }


def _analyze_example_or_mutant_block(block: dict) -> Tuple[bool, bool, bool]:
    """Return (is_valid_positive_inhabit, is_valid_mutant_reject, is_vacuous)."""
    text = block["text"]
    assign_idx = _find_top_level_assign(text)
    sig_raw = text[:assign_idx] if assign_idx >= 0 else text
    body_raw = text[assign_idx + 2 :] if assign_idx >= 0 else ""

    if re.search(r"\b(?:sorry|admit)\b", body_raw):
        return False, False, True

    colon_idx = _find_top_level_char(sig_raw, ":")
    type_str = sig_raw[colon_idx + 1 :].strip() if colon_idx >= 0 else sig_raw.strip()
    arrow_parts = _split_top_level_arrows(type_str)
    goal_str = arrow_parts[-1] if arrow_parts else type_str
    hyps_str = sig_raw[:colon_idx] + " " + " ".join(arrow_parts[:-1]) if colon_idx >= 0 else ""

    vacuous, _ = _has_vacuous_or_contradictory_hyps(hyps_str + " " + type_str, goal_str)
    if vacuous:
        return False, False, True

    is_negative_stmt = bool(
        re.match(r"^(?:¬|Not\b)", goal_str.strip())
        or re.search(r"(?:≠|!=|→\s*False\s*$|->\s*False\s*$)", goal_str)
    )
    if block["kw"] in ("theorem", "lemma"):
        is_mutant_name = block["name"].lower().startswith(("mutant", "reject", "counterexample"))
        return False, (is_mutant_name and is_negative_stmt), False

    if is_negative_stmt:
        return False, True, False
    return True, False, False


def inspect_lean_file(lean_text: str) -> dict:
    """Deterministically inspect a Lean 4 file using comment/string-stripped clean_text + markers."""
    markers = _extract_lean_markers(lean_text)
    clean_text = clean_lean_text(lean_text)
    escape_hatches = _scan_escape_hatches(clean_text)
    blocks = _collect_lean_blocks(clean_text)

    trivial_defs: Dict[str, str] = {}
    prop_true_defs: Set[str] = set()
    prop_false_defs: Set[str] = set()
    def_names: List[str] = []

    for b in blocks:
        if b["kw"] in ("def", "abbrev"):
            def_names.append(b["name"])
            triv = _classify_trivial_def(b)
            if triv is not None:
                trivial_defs[b["name"]] = triv
                if triv == "TRIVIAL_TRUE":
                    prop_true_defs.add(b["name"])
                elif triv == "TRIVIAL_FALSE":
                    prop_false_defs.add(b["name"])

    all_theorems: List[dict] = []
    positive_witnesses = 0
    mutant_reject_witnesses = 0

    for b in blocks:
        if b["kw"] in ("theorem", "lemma"):
            if b["name"].lower().startswith(("mutant", "reject", "counterexample")):
                _, is_mut_rej, _ = _analyze_example_or_mutant_block(b)
                if is_mut_rej:
                    mutant_reject_witnesses += 1
                continue
            all_theorems.append(_analyze_lean_theorem(b, trivial_defs, prop_true_defs, prop_false_defs))
        elif b["kw"] == "example":
            is_pos, is_mut_rej, _ = _analyze_example_or_mutant_block(b)
            if is_pos:
                positive_witnesses += 1
            if is_mut_rej:
                mutant_reject_witnesses += 1

    public_theorems = [t for t in all_theorems if not t["is_private"]]
    theorems = public_theorems if public_theorems else all_theorems

    # Marker mutant overrides (fail-closed: any unrejected marker vetoes)
    marker_mutants = markers["mutants"]
    marker_mut_ok = all(m["rejected"] for m in marker_mutants) if marker_mutants else True
    has_marker_mut_ok = any(m["rejected"] for m in marker_mutants)

    return {
        "clean_text": clean_text,
        "markers": markers,
        "escape_hatches": escape_hatches,
        "trivial_defs": trivial_defs,
        "def_names": def_names,
        "theorems": theorems,
        "positive_witnesses": positive_witnesses,
        "mutant_reject_witnesses": mutant_reject_witnesses,
        "has_mutant_witness": (mutant_reject_witnesses > 0 or has_marker_mut_ok) and marker_mut_ok,
        "marker_mutant_failed": not marker_mut_ok,
    }


def _spans_overlap(a0: int, a1: int, b0: int, b1: int) -> bool:
    return max(a0, b0) < min(a1, b1)


def _match_nl_to_theorem(span: dict, theorems: List[dict], idx: int, used: Set[int]) -> Optional[dict]:
    if not theorems:
        return None
    span_toks = set(span["tokens"])
    tags = set(span.get("preservation_tags", []))
    best_score = -1
    best_thm: Optional[dict] = None
    best_i = -1

    for ti, thm in enumerate(theorems):
        overlap = len(span_toks & thm["tokens"])
        bonus = 1 if ti not in used else 0
        tag_bonus = 0
        if "perm" in tags and thm["has_perm"]:
            tag_bonus += 6
        if "length" in tags and thm["has_length"]:
            tag_bonus += 4
        if "sorted" in span_toks and thm["has_sorted"]:
            tag_bonus += 4
        score = overlap * 4 + tag_bonus + bonus
        if score > best_score:
            best_score = score
            best_thm = thm
            best_i = ti

    if best_thm is not None and (best_score >= 4 or len(theorems) > idx):
        chosen_i = best_i if best_score >= 4 else idx
        used.add(chosen_i)
        return theorems[chosen_i]
    return best_thm


def _resolve_edge_endpoint(ep: object, theorems: List[dict], claim_id_to_idx: Dict[int, int]) -> int:
    if isinstance(ep, int):
        if ep in claim_id_to_idx and ep >= len(theorems):
            return claim_id_to_idx[ep]
        return ep
    s = str(ep).strip()
    if s.isdigit():
        val = int(s)
        if val in claim_id_to_idx and val >= len(theorems):
            return claim_id_to_idx[val]
        return val
    for i, thm in enumerate(theorems):
        if thm["name"] == s:
            return i
    return 9999


def _check_spec_gaming(span: dict, thm: Optional[dict], lean_info: dict, profile: str = "strict") -> Tuple[bool, List[str]]:
    reasons: List[str] = []
    tags = set(span.get("preservation_tags", []))
    if thm is not None:
        if "perm" in tags and not thm["has_perm"]:
            reasons.append("missing_permutation_preservation")
        if "length" in tags and not (thm["has_length"] or thm["has_perm"]):
            reasons.append("missing_length_preservation")
        if "roundtrip" in tags and "=" not in lean_info["clean_text"]:
            reasons.append("missing_roundtrip_eq")

    need_mutant = (profile == "strict") or bool(tags) or bool(lean_info["markers"]["mutants"])
    if lean_info["marker_mutant_failed"]:
        reasons.append("unrejected_marked_mutant")
    elif need_mutant and not lean_info["has_mutant_witness"]:
        reasons.append("missing_mutant_rejection_witness")

    return (len(reasons) > 0), reasons


def build_spec_bundle(
    nl_text: str,
    lean_text: str,
    proposer: Optional[dict] = None,
    profile: str = "strict",
) -> Tuple[dict, dict]:
    """Build a fail-closed `sound_spec_bundle_t` JSON dict + diagnostic metadata."""
    if profile not in ("strict", "mathlib"):
        raise ValueError(f"unsupported profile: {profile}")
    spans = split_nl_spans(nl_text, profile=profile)
    substantive_spans = [sp for sp in spans if sp["substantive"]]
    lean_info = inspect_lean_file(lean_text)

    theorems = lean_info["theorems"]
    thm_by_name = {t["name"]: t for t in theorems}
    file_escape = len(lean_info["escape_hatches"]) > 0
    file_has_trivial_def = len(lean_info["trivial_defs"]) > 0
    inhabited_ok = True if profile == "mathlib" else (lean_info["positive_witnesses"] > 0)

    claims_out: List[dict] = []
    uncovered_spans: List[dict] = []
    coverage_gaps = 0
    diagnostics_claims: List[dict] = []

    if proposer is not None:
        raw_len = len(nl_text)
        prop_claims = list(proposer.get("claims", []))
        cid_map: Dict[int, dict] = {}
        span_links: List[Tuple[int, int, int, Optional[dict]]] = []

        for pc in prop_claims:
            cid = int(pc.get("claim_id", 0))
            if cid > 0:
                cid_map[cid] = pc
            sp = pc.get("source_span")
            if isinstance(sp, list) and len(sp) == 2:
                s0, s1 = int(sp[0]), int(sp[1])
                if 0 <= s0 < s1 <= raw_len:
                    span_links.append((s0, s1, cid, pc))
        for sp_item in proposer.get("source_spans", []):
            if isinstance(sp_item, dict) and "start" in sp_item and "end" in sp_item:
                s0, s1 = int(sp_item["start"]), int(sp_item["end"])
                cid = int(sp_item.get("clause_id", sp_item.get("claim_id", 0)))
                if 0 <= s0 < s1 <= raw_len:
                    span_links.append((s0, s1, cid, cid_map.get(cid)))

        # Fail-closed coverage check over every substantive NL span
        span_to_prop: Dict[int, dict] = {}
        for idx, sp in enumerate(substantive_spans):
            matched_pcs = [
                pc for c0, c1, _, pc in span_links if _spans_overlap(sp["start"], sp["end"], c0, c1) and pc is not None
            ]
            has_span = any(_spans_overlap(sp["start"], sp["end"], c0, c1) for c0, c1, _, _ in span_links)
            if not has_span or not matched_pcs:
                coverage_gaps += 1
                uncovered_spans.append({"start": sp["start"], "end": sp["end"], "text": sp["text"], "reason": "dropped_by_proposer"})
                continue
            pc = matched_pcs[0]
            decl_name = pc.get("lean_decl")
            if decl_name and decl_name not in thm_by_name:
                coverage_gaps += 1
                uncovered_spans.append({"start": sp["start"], "end": sp["end"], "text": sp["text"], "reason": f"missing_lean_decl:{decl_name}"})
                continue
            span_to_prop[idx] = pc

        # Build claims from mapped substantive spans (plus any extra proposer claims)
        used_theorems: Set[int] = set()
        seen_claim_ids: Set[int] = set()
        for idx, sp in enumerate(substantive_spans):
            if idx not in span_to_prop:
                continue
            pc = span_to_prop[idx]
            cid = int(pc.get("claim_id", idx + 1))
            seen_claim_ids.add(cid)
            decl_name = pc.get("lean_decl")
            thm = thm_by_name[decl_name] if decl_name and decl_name in thm_by_name else _match_nl_to_theorem(sp, theorems, idx, used_theorems)
            claims_out.append(
                _fuse_claim(cid, sp, thm, pc, lean_info, file_escape, file_has_trivial_def, inhabited_ok, diagnostics_claims, profile=profile)
            )

        for pc_i, pc in enumerate(prop_claims):
            cid = int(pc.get("claim_id", pc_i + 1))
            if cid in seen_claim_ids:
                continue
            decl_name = pc.get("lean_decl")
            thm = thm_by_name.get(decl_name) if decl_name else (theorems[pc_i] if pc_i < len(theorems) else None)
            sp_fallback = {"req_quant": pc.get("req_quant", "forall_global"), "req_domain_mask": int(pc.get("req_domain_mask", 1)), "neg_polarity": False, "preservation_tags": [], "text": ""}
            claims_out.append(
                _fuse_claim(cid, sp_fallback, thm, pc, lean_info, file_escape, file_has_trivial_def, inhabited_ok, diagnostics_claims, profile=profile)
            )
    else:
        # Direct NL <-> Lean mapping without proposer JSON
        if not substantive_spans and not theorems:
            coverage_gaps += 1
            uncovered_spans.append({"start": 0, "end": len(nl_text), "text": nl_text.strip(), "reason": "empty_spec_or_lean"})
        elif not theorems:
            for sp in substantive_spans:
                coverage_gaps += 1
                uncovered_spans.append({"start": sp["start"], "end": sp["end"], "text": sp["text"], "reason": "no_lean_theorems"})
        else:
            marker_claims = {c.get("id"): c for c in lean_info["markers"]["claims"] if "id" in c}
            used_theorems: Set[int] = set()
            for idx, sp in enumerate(substantive_spans):
                # Check if NL span has preservation requirement missing from ALL theorems when multiple spans exist
                thm = _match_nl_to_theorem(sp, theorems, idx, used_theorems)
                if thm is None:
                    coverage_gaps += 1
                    uncovered_spans.append({"start": sp["start"], "end": sp["end"], "text": sp["text"], "reason": "unmatched_nl_requirement"})
                    continue
                if len(substantive_spans) > len(theorems) and idx >= len(theorems):
                    # Extra NL clause beyond available theorems: verify its key requirements exist in matched theorem
                    tags = set(sp["preservation_tags"])
                    missing_perm = "perm" in tags and not thm["has_perm"]
                    missing_len = "length" in tags and not (thm["has_length"] or thm["has_perm"])
                    extra_toks = set(sp["tokens"]) - thm["tokens"]
                    too_many_extra = (profile == "strict") and (len(extra_toks) > len(sp["tokens"]) // 2)
                    if missing_perm or missing_len or too_many_extra:
                        coverage_gaps += 1
                        uncovered_spans.append({"start": sp["start"], "end": sp["end"], "text": sp["text"], "reason": "omitted_nl_clause"})
                        continue
                cid = idx + 1
                if str(cid) in marker_claims and "decl" in marker_claims[str(cid)]:
                    dname = marker_claims[str(cid)]["decl"]
                    if dname in thm_by_name:
                        thm = thm_by_name[dname]
                claims_out.append(
                    _fuse_claim(cid, sp, thm, None, lean_info, file_escape, file_has_trivial_def, inhabited_ok, diagnostics_claims, profile=profile)
                )

    # Inject B4_BOT coverage-gap claim whenever coverage_gaps > 0 (or claims_out is empty)
    if coverage_gaps > 0 or not claims_out:
        next_cid = max((c["claim_id"] for c in claims_out), default=0) + 1
        claims_out.append(
            {
                "claim_id": next_cid,
                "req_quant": "forall_global",
                "formal_quant": "ground",
                "req_domain_mask": DOM_BASE,
                "formal_domain_mask": 0,
                "polarity_flipped": False,
                "inhabited": False,
                "witness_count": 0,
                "assert_val": "BOT",
                "presup_val": "BOT",
                "trivial_def": file_has_trivial_def,
                "escape_hatch": file_escape,
                "mutant_required": True,
                "mutant_rejected": False,
                "drift_penalty": coverage_gaps,
            }
        )

    claim_id_to_idx = {c["claim_id"]: i for i, c in enumerate(claims_out)}
    edges_out: List[dict] = []
    seen_edges: Set[Tuple[int, int, int]] = set()

    raw_edges = list(lean_info["markers"]["edges"])
    if proposer is not None:
        raw_edges.extend(proposer.get("edges", []))

    for ed in raw_edges:
        s_idx = _resolve_edge_endpoint(ed.get("src", 0), theorems, claim_id_to_idx)
        d_idx = _resolve_edge_endpoint(ed.get("dst", 0), theorems, claim_id_to_idx)
        ek = str(ed.get("edge_kind", ed.get("kind", "equiv")))
        shift = int(ed.get("cocycle_shift", EDGE_SHIFT_DEFAULT.get(ek, 0))) & 3
        weight = int(ed.get("drift_weight", 0))
        key = (s_idx, d_idx, shift)
        if key not in seen_edges:
            seen_edges.add(key)
            edges_out.append(
                {
                    "src": s_idx,
                    "dst": d_idx,
                    "edge_kind": ek,
                    "cocycle_shift": shift,
                    "drift_weight": weight,
                }
            )

    bundle = {
        "seed": (proposer.get("seed", "0x534f554e445f3630") if proposer else "0x534f554e445f3630"),
        "coverage_gaps": int(coverage_gaps + (int(proposer.get("coverage_gaps", 0)) if proposer else 0)),
        "max_allowed_drift": int(proposer.get("max_allowed_drift", 0)) if proposer else 0,
        "claims": claims_out[:32],
        "edges": edges_out[:32],
    }

    diag = {
        "nl_spans": spans,
        "uncovered_spans": uncovered_spans,
        "escape_hatches": lean_info["escape_hatches"],
        "trivial_defs": lean_info["trivial_defs"],
        "positive_witnesses": lean_info["positive_witnesses"],
        "mutant_reject_witnesses": lean_info["mutant_reject_witnesses"],
        "claim_diagnostics": diagnostics_claims,
    }
    return bundle, diag


def _fuse_claim(
    cid: int,
    sp: dict,
    thm: Optional[dict],
    pc: Optional[dict],
    lean_info: dict,
    file_escape: bool,
    file_has_trivial_def: bool,
    inhabited_ok: bool,
    diagnostics_claims: List[dict],
    profile: str = "strict",
) -> dict:
    req_q = sp["req_quant"]
    req_mask = int(sp["req_domain_mask"])
    if pc is not None and "req_domain_mask" in pc:
        req_mask |= int(pc["req_domain_mask"])

    if thm is not None:
        lean_q = thm["formal_quant"]
        lean_mask = int(thm["formal_domain_mask"])
        lean_pol_flip = bool(sp["neg_polarity"]) != bool(thm["neg_polarity"])
        lean_vac = bool(thm["vacuous"])
        lean_triv = bool(thm["referenced_trivial"]) or file_has_trivial_def
    else:
        lean_q = "ground"
        lean_mask = 0
        lean_pol_flip = False
        lean_vac = True
        lean_triv = file_has_trivial_def

    if pc is not None:
        prop_q = str(pc.get("formal_quant", lean_q))
        formal_q = prop_q if QUANT_RANK.get(prop_q, 3) < QUANT_RANK.get(lean_q, 0) else lean_q
        formal_mask = lean_mask & int(pc.get("formal_domain_mask", lean_mask))
        pol_flip = lean_pol_flip or bool(pc.get("polarity_flipped", False))
        prop_inhab = bool(pc.get("inhabited", True))
        prop_wcnt = int(pc.get("witness_count", lean_info["positive_witnesses"]))
        prop_triv = bool(pc.get("trivial_def", False))
        prop_esc = bool(pc.get("escape_hatch", False))
        prop_mut_rej = bool(pc.get("mutant_rejected", True))
        drift_pen = int(pc.get("drift_penalty", 0))
    else:
        formal_q = lean_q
        formal_mask = lean_mask
        pol_flip = lean_pol_flip
        prop_inhab = True
        prop_wcnt = lean_info["positive_witnesses"]
        prop_triv = False
        prop_esc = False
        prop_mut_rej = True
        drift_pen = 0

    is_inhab = inhabited_ok and (not lean_vac) and prop_inhab
    if is_inhab:
        if profile == "mathlib":
            wcnt = max(1, min(lean_info["positive_witnesses"], prop_wcnt) if prop_wcnt > 0 else 1)
        else:
            wcnt = min(lean_info["positive_witnesses"], prop_wcnt)
    else:
        wcnt = 0

    # B4 presupposition status: contradictory/vacuous hypotheses force BOT truth-gap
    assert_val = "BOT" if lean_vac else (str(pc.get("assert_val", "TRUE")) if pc else "TRUE")
    presup_val = "BOT" if (lean_vac or not is_inhab) else (str(pc.get("presup_val", "TRUE")) if pc else "TRUE")

    tags = set(sp.get("preservation_tags", []))
    mutant_req = True if profile == "strict" else bool(tags or lean_info["markers"]["mutants"])
    gaming, gaming_reasons = _check_spec_gaming(sp, thm, lean_info, profile=profile)
    mut_rej = (not gaming) and prop_mut_rej

    diagnostics_claims.append(
        {
            "claim_id": cid,
            "lean_decl": thm["name"] if thm else None,
            "vac_reason": thm["vac_reason"] if thm else "missing_theorem",
            "gaming_reasons": gaming_reasons,
        }
    )

    return {
        "claim_id": cid,
        "req_quant": req_q,
        "formal_quant": formal_q,
        "req_domain_mask": req_mask,
        "formal_domain_mask": formal_mask,
        "polarity_flipped": pol_flip,
        "inhabited": is_inhab,
        "witness_count": wcnt,
        "assert_val": assert_val,
        "presup_val": presup_val,
        "trivial_def": lean_triv or prop_triv,
        "escape_hatch": file_escape or prop_esc,
        "mutant_required": mutant_req,
        "mutant_rejected": mut_rej,
        "drift_penalty": drift_pen,
    }


def _append_intake_receipt(out_receipt: Path, diag: dict) -> None:
    lines: List[str] = ["\n## Intake & Lean 4 Static Gate Telemetry\n"]
    lines.append(
        f"- **Inhabitance Witnesses (`example`)**: `{diag['positive_witnesses']}` | "
        f"**Mutant Rejections**: `{diag['mutant_reject_witnesses']}`"
    )
    if diag["trivial_defs"]:
        triv_desc = ", ".join(f"`{k}` ({v})" for k, v in sorted(diag["trivial_defs"].items()))
        lines.append(f"- **Trivial Definition Shadowing**: {triv_desc}")
    if diag["escape_hatches"]:
        esc_desc = ", ".join(f"L{e['line']}:{e['tag']}" for e in diag["escape_hatches"])
        lines.append(f"- **Unsound Escape Hatches**: {esc_desc}")
    for gap in diag["uncovered_spans"]:
        lines.append(
            f"- **COVERAGE_GAP** [{gap['start']}..{gap['end']}] ({gap['reason']}): `{gap['text']}`"
        )
    for cd in diag["claim_diagnostics"]:
        if cd["vac_reason"] or cd["gaming_reasons"]:
            lines.append(
                f"- **Claim #{cd['claim_id']} (`{cd['lean_decl']}`)**: "
                f"vac=`{cd['vac_reason'] or 'none'}` gaming=`{','.join(cd['gaming_reasons']) or 'none'}`"
            )
    prev = out_receipt.read_text(encoding="utf-8") if out_receipt.is_file() else ""
    out_receipt.write_text(prev + "\n".join(lines) + "\n", encoding="utf-8")


def run_spec_intake(
    nl_spec_path: Path,
    lean_file_path: Path,
    proposer_json_path: Optional[Path] = None,
    sound_bin: Path = DEFAULT_SOUND_BIN,
    out_json: Optional[Path] = None,
    out_receipt: Optional[Path] = None,
    profile: str = "strict",
) -> dict:
    nl_text = nl_spec_path.read_text(encoding="utf-8")
    lean_text = lean_file_path.read_text(encoding="utf-8")
    proposer = json.loads(proposer_json_path.read_text(encoding="utf-8")) if proposer_json_path else None

    bundle, diag = build_spec_bundle(nl_text, lean_text, proposer=proposer, profile=profile)

    with tempfile.TemporaryDirectory(prefix="sound_spec_intake_") as td:
        td_p = Path(td)
        in_bundle_p = td_p / "spec_bundle.json"
        in_bundle_p.write_text(json.dumps(bundle, indent=2), encoding="utf-8")
        out_audit_p = td_p / "spec_audit.json"

        cmd = [str(sound_bin), "audit-spec", str(in_bundle_p), "--out-json", str(out_audit_p)]
        if out_receipt is not None:
            out_receipt.parent.mkdir(parents=True, exist_ok=True)
            cmd += ["--out-receipt", str(out_receipt)]

        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, check=False)
        if proc.returncode != 0 or not out_audit_p.is_file():
            raise RuntimeError(f"audit-spec failed (rc={proc.returncode}): {proc.stderr}\n{proc.stdout}")

        audit_res = json.loads(out_audit_p.read_text(encoding="utf-8"))

    if out_receipt is not None:
        _append_intake_receipt(out_receipt, diag)

    combined = {
        **audit_res,
        "flag_names": decode_viol_flags(int(audit_res.get("viol_flags", 0))),
        "input_bundle": bundle,
        "diagnostics": {
            "uncovered_spans": diag["uncovered_spans"],
            "escape_hatches": diag["escape_hatches"],
            "trivial_defs": diag["trivial_defs"],
            "positive_witnesses": diag["positive_witnesses"],
            "mutant_reject_witnesses": diag["mutant_reject_witnesses"],
            "claim_diagnostics": diag["claim_diagnostics"],
        },
    }
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(combined, indent=2) + "\n", encoding="utf-8")

    return combined


def main() -> int:
    ap = argparse.ArgumentParser(
        description="SOUND Fail-Closed NL <-> Lean 4 Spec-Fidelity Intake Gate"
    )
    ap.add_argument("--nl-spec", required=True, type=Path, help="Natural-language specification (.txt)")
    ap.add_argument("--lean-file", required=True, type=Path, help="Lean 4 specification file (.lean)")
    ap.add_argument("--proposer-json", type=Path, default=None, help="Optional untrusted proposer span/claim map (.json)")
    ap.add_argument("--out-json", type=Path, default=None, help="Optional output audit JSON bundle")
    ap.add_argument("--out-receipt", type=Path, default=None, help="Optional output Markdown receipt")
    ap.add_argument("--sound-bin", type=Path, default=DEFAULT_SOUND_BIN, help="Path to SOUND CLI binary")
    ap.add_argument(
        "--profile",
        choices=("strict", "mathlib"),
        default="strict",
        help="Fidelity profile: 'strict' (default) or 'mathlib' (external Lean 4 / Mathlib audit)",
    )
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if verdict is VETOED")
    args = ap.parse_args()

    res = run_spec_intake(
        args.nl_spec,
        args.lean_file,
        proposer_json_path=args.proposer_json,
        sound_bin=args.sound_bin,
        out_json=args.out_json,
        out_receipt=args.out_receipt,
        profile=args.profile,
    )
    flags_str = ",".join(res["flag_names"]) if res["flag_names"] else "NONE"
    print(
        f"[spec-intake] verdict={res['verdict']} flags=0x{res['viol_flags']:03x} ({flags_str}) "
        f"claims={res['num_claims']} viol_claims={res['num_violating_claims']} "
        f"sheaf_h1={res['sheaf_h1_obstructed']} coverage_gaps={res['coverage_gaps']} "
        f"drift={res['worst_drift']} merkle={res['merkle']}"
    )
    if args.strict and res["verdict"] != "CERTIFIED":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
